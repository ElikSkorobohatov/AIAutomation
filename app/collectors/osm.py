import os
import httpx 
from app.models import Lead
from dotenv import load_dotenv

load_dotenv()
OVERPASS_URL = os.getenv("OVERPASS_URL")

# Function for build the ruquest, this def take a name of city and catagory and return text of request
def build_query(city: str, amenity: str) -> str:
    return f"""
    [out:json][timeout:60];
    area["name"="{city}"]["boundary"="administrative"]->.a;
    nwr["amenity"="{amenity}"](area.a);
    out center tags;
    """

#This is async function of taking the data 
async def collect(city: str, amenity:str) ->list[Lead]:
    async with httpx.AsyncClient(timeout=90) as client:
        r = await client.post(OVERPASS_URL, data={"data": build_query(city, amenity)}, 
                              headers= {"User-Agent": os.getenv("header")})
        r.raise_for_status()
    leads=[]
    print(r.text)
    for el in r.json()["elements"]:
        t=el.get("tags", {})
        if "name" not in t:
            continue
        leads.append(Lead(
            osm_id=f'{el["type"]}/{el["id"]}',
            name=t["name"],
            category=amenity,
            address=" ".join(filter(None, [t.get("addr:street"), t.get("addr:housenumber")])) or None,
            phone=t.get("phone") or t.get("contact:phone"),
            website=t.get("website") or t.get("contact:website"),
            email=t.get("email") or t.get("contact:email"),
        ))
    return leads