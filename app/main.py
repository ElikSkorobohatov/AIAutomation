import asyncio
import os

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from app.collectors.osm import collect
from app.models import Lead, EnrichedLead, ScoredLead
from app.enrichment.site_audit import audit_site
from google import genai
from app.scoring.llm_score import score_lead

load_dotenv()

app = FastAPI(title="Lead Gen API")

MAX_PARALLEL = 10  
MAX_PARALLEL_SCORING = 3

class CollectRequest(BaseModel):
    city: str = "București"
    category: str = "restaurant"


@app.post("/collect")
async def collect_leads(req: CollectRequest):
    return await collect(req.city, req.category)


@app.post("/enrich")
async def enrich_leads(leads: list[Lead]) -> list[EnrichedLead]:
    sem = asyncio.Semaphore(MAX_PARALLEL)
    headers = {"User-Agent": os.getenv("header", "TechTask/0.1")}

    async with httpx.AsyncClient(
        timeout=8, follow_redirects=True, headers=headers
    ) as client:

        async def run(lead: Lead) -> EnrichedLead:
            async with sem:
                return await audit_site(lead, client)

        return await asyncio.gather(*[run(l) for l in leads])

@app.post("/score")
async def score_leads(leads: list[EnrichedLead]) -> list[ScoredLead]:
    sem = asyncio.Semaphore(MAX_PARALLEL_SCORING)
    client = genai.Client()

    async def run(lead: EnrichedLead) -> ScoredLead:
        async with sem:
            return ScoredLead(**lead.model_dump() , score = await score_lead(lead, client))
    return await asyncio.gather(*[run(l) for l in leads])