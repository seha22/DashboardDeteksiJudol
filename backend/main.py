import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import create_db_and_tables
from models.comment import CaseComment  # noqa: F401 – registers table with SQLModel.metadata
from models.keyword import CustomKeyword  # noqa: F401 – registers table with SQLModel.metadata
from routers.auth import router as auth_router
from routers.users import router as users_router
from routers.scan import router as scan_router
from routers.reports import router as reports_router
from routers.audit import router as audit_router
from routers.keywords import router as keywords_router
from routers.stats import router as stats_router

app = FastAPI(
    title="Dashboard Deteksi Judol & Hoaks",
    description="Prototipe ilustratif – hanya data sintetis. Bukan sistem produksi.",
    version="0.1.0",
)

# CORS – prototype: localhost only
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()


app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(scan_router, prefix="/scan", tags=["scan"])
app.include_router(reports_router, prefix="/reports", tags=["reports"])
app.include_router(audit_router, prefix="/audit", tags=["audit"])
app.include_router(keywords_router, prefix="/keywords", tags=["keywords"])
app.include_router(stats_router, prefix="/stats", tags=["stats"])


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok", "note": "prototype – synthetic data only"}
