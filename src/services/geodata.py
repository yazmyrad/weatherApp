import httpx
from fastapi import Depends, HTTPException
from pydantic import IPvAnyAddress
from src.core import Settings, get_settings
from src.crud.geo import get_location, save_location
from src.models.user import User
from src.schemas.geo import GeoDataOut
from sqlalchemy.ext.asyncio import AsyncSession

async def fetch_geo(db: AsyncSession, user: User):
    geo = await get_location(db, user.id)
    if geo is None:
        raise HTTPException(404, "No location set")
    return GeoDataOut.model_validate(geo)

async def upsert_location(
        db: AsyncSession, 
        user: User, 
        settings: Settings, 
        client_ip: str
) ->  GeoDataOut:
    params = {
        "ip": client_ip,
        "apiKey": settings.geo.api_key.get_secret_value(),
    }
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{settings.geo.base_url}/ipinfo?", params=params)

    if response.status_code != 200:
        return Exception("Non run")
    
    data = response.json()

    parsed = GeoDataOut(
        city=(data.get("city") or {}).get("name"),
        country=(data.get("country") or {}).get("name"),
        latitude=(data.get("location") or {}).get("latitude"),
        longitude=(data.get("location") or {}).get("longitude"),
    )

    geo = await save_location(db, user.id, parsed)
    return GeoDataOut.model_validate(geo)