from typing import List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, select
from src.models.weather import Weather
from src.schemas.weather import CurrentWeatherSchema
from datetime import datetime

async def save_record(
    db: AsyncSession, 
    user_id: int, 
    data: CurrentWeatherSchema, 
    is_forecast: bool = False
)->Weather:
    record = Weather(user_id=user_id, is_forecast=is_forecast, **data.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record

async def delete_older_than(db: AsyncSession, cutoff: datetime) -> int:
    result = await db.execute(
        delete(Weather).where(Weather.fetched_at < cutoff)
    )
    await db.commit()
    return result.rowcount

async def get_latest(
    db: AsyncSession, user_id: int, is_forecast: bool = False
)->Weather | None:
    q = (
        select(Weather)
        .where(Weather.user_id == user_id, Weather.is_forecast == is_forecast)
        .order_by(Weather.fetched_at.desc())
        .limit(1)
    )
    return (await db.execute(q)).scalar_one_or_none()

async def get_history(
        db: AsyncSession, 
        user_id:int, 
        since: datetime
    )->List[Weather]:
    q = (
        select(Weather)
        .where(Weather.user_id == user_id, Weather.fetched_at >= since)
        .order_by(Weather.fetched_at)
    )
    return list((await db.execute(q)).scalars().all())