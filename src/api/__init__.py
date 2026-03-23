"""HireFlow API application and route registration."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.core.database import Base, engine


@asynccontextmanager
async def lifespan(application: FastAPI):
    import src.models  # noqa: F401 — register all models with Base
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="HireFlow API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
from src.api.auth import router as auth_router  # noqa: E402
from src.api.jobs import router as jobs_router  # noqa: E402
from src.api.candidates import router as candidates_router  # noqa: E402
from src.api.interviews import router as interviews_router  # noqa: E402
from src.api.analytics import router as analytics_router  # noqa: E402
from src.api.dashboard import router as dashboard_router  # noqa: E402
from src.api.seed import router as seed_router  # noqa: E402

app.include_router(auth_router)
app.include_router(jobs_router)
app.include_router(candidates_router)
app.include_router(interviews_router)
app.include_router(analytics_router)
app.include_router(dashboard_router, prefix="/api")
app.include_router(seed_router, prefix="/api")


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "app": settings.APP_NAME}
