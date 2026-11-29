from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging

from src.core.config import get_settings
from src.core.database import engine
from src.models import Base
from src.api.routes import main_router
from src.schedular import delete_old_weather_data, fetch_current_weather_for_users
from src.models import Base

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    scheduler.add_job(fetch_current_weather_for_users, "interval", minutes=30)
    scheduler.add_job(
        delete_old_weather_data,
        "cron", hour=3, minute=0,     
        id="weather_cleanup",
    )
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)
settings = get_settings()

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.jwt.secret_key.get_secret_value(),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", settings.domain.url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(main_router)