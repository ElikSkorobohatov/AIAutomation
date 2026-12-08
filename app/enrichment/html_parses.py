import re

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
BAD_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")

def find_email(html: str) -> str | None:
    mailto = re.search(r"mailto:([^\"'?\s>]+)", html, re.IGNORECASE)
    if mailto:
        return mailto.group(1)

    for candidate in EMAIL_RE.findall(html):
        if candidate.lower().endswith(BAD_ENDINGS):
            continue
        return candidate
    return None

def has_viewport(html: str) -> bool:
    viewport = re.search(r'name\s*=\s*["\']viewport["\']', html, re.IGNORECASE)
    return viewport is not None

def has_form_or_contacts(html: str) -> bool:
    text = html.lower()
    keywords = ["<form", "contact", "kontakt", "contacte"]
    return any(word in text for word in keywords)

def parse_html(html: str) -> tuple[str | None, bool, bool]:
    if not html:
        return None, False, False
    return find_email(html), has_viewport(html), has_form_or_contacts(html)
