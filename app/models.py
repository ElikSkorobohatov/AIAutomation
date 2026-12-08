from pydantic import BaseModel

class Lead(BaseModel):
    osm_id: str
    name: str
    category: str
    address: str | None = None
    phone: str | None = None
    website: str | None = None
    email: str | None = None

class SiteAudit(BaseModel):
    site_are_opened: bool 
    https_answer: bool = False
    time_of_answer: float  | None = None
    email: str | None = None
    have_form: bool = False
    have_viewport: bool = False
    error_text: str | None = None

class EnrichedLead(Lead):
    audit: SiteAudit | None  = None
    have_site: bool = False

class LeadScore(BaseModel):
    score: int | None = None
    reason: str | None = None
    first_line: str | None = None
    error: str | None = None

class ScoredLead(EnrichedLead):
    score: LeadScore | None = None