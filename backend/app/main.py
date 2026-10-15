from fastapi import FastAPI

from app.api.routes.analyze import router as analyze_router
from app.api.routes.normalize import router as normalize_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

app.include_router(analyze_router)
app.include_router(normalize_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}