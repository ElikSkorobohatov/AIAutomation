import time
import httpx
from app.models import Lead, SiteAudit, EnrichedLead
from app.enrichment.html_parses import *

MAX_CHARS = 300_000  


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


async def audit_site(lead: Lead, client: httpx.AsyncClient) -> EnrichedLead:
    if not lead.website:
        return EnrichedLead(**lead.model_dump(), audit=None, have_site=False)

    url = normalize_url(lead.website)
    start = time.perf_counter()
    try:
        r = await client.get(url)
        elapsed = time.perf_counter() - start
        email, viewport, form = parse_html(r.text[:MAX_CHARS])
        audit = SiteAudit(
            site_are_opened=r.status_code < 400,
            https_answer=str(r.url).startswith("https://"),
            time_of_answer=round(elapsed, 2),
            email=email,
            have_form=form,
            have_viewport=viewport,
            error_text=f"HTTP {r.status_code}" if r.status_code >= 400 else None,
        )
    except httpx.HTTPError as e:
        if str(e) is None:
            audit = type(e).__name__
        else: 
            audit = SiteAudit(site_are_opened=False, error_text=str(e))
    

    return EnrichedLead(**lead.model_dump(), audit=audit, have_site=True)