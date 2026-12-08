import asyncio
import json
import os
from pathlib import Path

from google import genai
from google.genai import errors, types

from app.models import EnrichedLead, LeadScore

MODEL = os.getenv("SCORING_MODEL", "gemini-3.5-flash")

PROMPT_PATH = Path(__file__).parent / "prompts" / "lead_scoring.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

RETRY_DELAYS = [3, 8, 15]


def yn(value: bool) -> str:
    return "yes" if value else "no"


def build_lead_text(lead: EnrichedLead) -> str:
    lines = [f"Name: {lead.name}", f"Category: {lead.category}"]
    if lead.audit is None:
        lines.append("Website: none (the business has no website)")
    else:
        a = lead.audit
        lines.append("Website: listed")
        lines.append(f"Website opens: {yn(a.site_are_opened)}")
        if a.site_are_opened is True:
            lines.append(f"HTTPS: {yn(a.https_answer)}")
            lines.append(f"Viewport: {yn(a.have_viewport)}")
            lines.append(f"Forms: {yn(a.have_form)}")
            if a.time_of_answer is not None:
                lines.append(f"Time of answer: {a.time_of_answer} s")
        if a.error_text:
            lines.append(f"Error: {a.error_text}")

    audit_email = lead.audit.email if lead.audit else None
    email = lead.email or audit_email
    if lead.phone:
        lines.append(f"Phone: {lead.phone}")
    if email:
        lines.append(f"Email: {email}")
    if not lead.phone and not email:
        lines.append("Contacts: none")
    return "\n".join(lines)


def parse_score(raw: str) -> LeadScore:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    data = json.loads(text)
    return LeadScore(**data)


def is_rate_limit(e: Exception) -> bool:
    if isinstance(e, errors.APIError) and e.code == 429:
        return True
    text = str(e)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


async def score_lead(lead: EnrichedLead, client: genai.Client) -> LeadScore:
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        temperature=0.2,
        max_output_tokens=1024,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )
    contents = build_lead_text(lead)

    last_error: Exception | None = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            resp = await client.aio.models.generate_content(
                model=MODEL,
                contents=contents,
                config=config,
            )
            if not resp.text:
                raise ValueError("empty response from model")
            return parse_score(resp.text)
        except Exception as e:
            last_error = e
            if is_rate_limit(e) and attempt < len(RETRY_DELAYS):
                await asyncio.sleep(RETRY_DELAYS[attempt])
                continue
            break

    return LeadScore(error=f"{type(last_error).__name__}: {last_error}")