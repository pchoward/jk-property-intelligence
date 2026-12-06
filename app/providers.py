import asyncio
from urllib.parse import urlencode
import httpx
from .models import Evidence

CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
CT = "https://services3.arcgis.com/3FL1kr7L4LvwA2Kb/ArcGIS/rest/services/Connecticut_CAMA_and_Parcel_Layer/FeatureServer/0"
FEMA = "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
IMAGE = "https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023/ImageServer"
FIELDS = "Parcel_ID,Town_Name,Location_1,Property_City,Property_Zip,CAMA_Link,Parcel_Collection_Year,Assessed_Total,Assessed_Land,Assessed_Building,Appraised_Land,Appraised_Building,Valuation_Year,Land_Acres,Zone,State_Use_Description"

async def get(client, url, params):
    for attempt in range(2):
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                raise ValueError("Provider returned an error")
            return data
        except (httpx.HTTPError, ValueError):
            if attempt:
                raise
            await asyncio.sleep(.3)

async def geocode(client, address):
    data = await get(client,CENSUS,{"address":address,"benchmark":"Public_AR_Current","format":"json"})
    return [m for m in data["result"]["addressMatches"] if m["addressComponents"]["state"] == "CT"]

async def parcels(client, x, y):
    data = await get(client, CT+"/query", {"f":"geojson","where":"1=1","geometry":f"{x},{y}","geometryType":"esriGeometryPoint","inSR":4326,"outSR":4326,"spatialRel":"esriSpatialRelIntersects","outFields":FIELDS,"returnGeometry":"true","resultRecordCount":50})
    if data.get("exceededTransferLimit"):
        raise ValueError("Parcel result truncated")
    return data["features"]

async def flood(client,x,y):
    data = await get(client,FEMA+"/query",{"f":"json","where":"1=1","geometry":f"{x},{y}","geometryType":"esriGeometryPoint","inSR":4326,"spatialRel":"esriSpatialRelIntersects","outFields":"FLD_ZONE,ZONE_SUBTY,SFHA_TF","returnGeometry":"false"})
    return [f["attributes"] for f in data["features"]]

async def imagery(client,x,y):
    params={"bbox":f"{x-.002},{y-.0015},{x+.002},{y+.0015}","bboxSR":4326,"imageSR":4326,"size":"900,675","format":"jpg","f":"json"}
    data=await get(client,IMAGE+"/exportImage",params)
    if not data.get("href"):
        raise ValueError("No image reference")
    # Request on demand, never persist image bytes.
    return {"url":IMAGE+"/exportImage?"+urlencode({**params,"f":"image"}),"vintage":"Spring 2023","attribution":"CT ECO / UConn / CT DEEP","scope":"Geocoded point vicinity"}

async def safe(source, operation):
    try:
        value=await operation
        return Evidence(source=source,status="reported" if value else "missing",value=value)
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        return Evidence(source=source,status="failed",warning="Provider request or response failed")
