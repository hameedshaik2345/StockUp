from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router as api_router
from backend.app.core.config import settings
from backend.app.database.seed import init_db_and_seed
from backend.app.database.session import SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("stockup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Initializing StockUp AI database & verifying synthetic seed...")
    with SessionLocal() as db:
        init_db_and_seed(db, force_reset=False)
    yield


app = FastAPI(
    title="StockUp AI API",
    description=(
        "AI-powered inventory intelligence, invoice OCR, ML demand forecasting, "
        "and stock-out prediction API for Indian kirana stores (synthetic hackathon prototype)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.APP_NAME,
        "docs": "/docs",
        "health": "/api/v1/health",
    }
