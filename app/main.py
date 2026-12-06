import asyncio
import re
from pathlib import Path
from urllib.parse import quote_plus
import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .models import Request, Report, Evidence
from . import providers as p

app=FastAPI(title="JK Property Intelligence")

@app.get("/api/health")
def health():
    return {"status":"ok"}

@app.post("/api/research",response_model=Report)
async def research(req:Request):
    address=" ".join(req.address.split())
    report=Report(address=address)
    q=quote_plus(address)
    report.links={"Google Maps":"https://www.google.com/maps/search/?api=1&query="+q,"Google Earth":"https://earth.google.com/web/search/"+q,"LoopNet search (external)":"https://www.google.com/search?q="+quote_plus("site:loopnet.com "+address),"FEMA map":"https://msc.fema.gov/portal/home"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(12,connect=5),follow_redirects=False) as client:
        g=await p.safe(p.CENSUS,p.geocode(client,address))
        report.sources["geocode"]=g
        if not g.value:
            return report
        if len(g.value)>1 and req.match is None:
            g.status="ambiguous"
            report.warnings.append("Select an address match before researching.")
            return report
        index=req.match if req.match is not None else 0
        if index>=len(g.value):
            g.status="ambiguous"
            return report
        m=g.value[index]
        g.value=m
        x,y=m["coordinates"]["x"],m["coordinates"]["y"]
        report.warnings.append("Census coordinates are approximate; verify the parcel address. Flood results describe the point, not the entire parcel.")
        a,b,c=await asyncio.gather(p.safe(p.CT,p.parcels(client,x,y)),p.safe(p.FEMA,p.flood(client,x,y)),p.safe(p.IMAGE,p.imagery(client,x,y)))
        report.sources.update(parcel=a,flood=b,imagery=c)
        if b.status=="missing":
            b.warning="No returned flood polygon; not proof of no flood risk."
        if a.value:
            if req.parcel is None or req.parcel>=len(a.value):
                a.status="ambiguous"
                report.warnings.append("Confirm the candidate parcel against its assessor address before using its attributes.")
            else:
                selected=a.value[req.parcel]
                a.value=selected
                attrs=selected["properties"]
                report.sources["assessor"]=Evidence(source=p.CT,status="reported",value={k:Evidence(source=p.CT,status="missing" if v is None or v=="" else "reported",value=v).model_dump(mode="json") for k,v in attrs.items()})
                link=attrs.get("CAMA_Link")
                if isinstance(link,str) and link.startswith("https://"):
                    report.links["Assessor (provider link)"]=link
                town=attrs.get("Town_Name")
                if town:
                    report.links["Municipal assessor search"]="https://www.google.com/search?q="+quote_plus(str(town)+" Connecticut assessor "+address)
        return report

dist=Path(__file__).resolve().parents[1]/"frontend"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True),name="frontend")
