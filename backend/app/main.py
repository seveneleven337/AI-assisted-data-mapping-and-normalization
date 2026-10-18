from fastapi import FastAPI

from app.api.response import register_exception_handlers
from app.api.routes.analyze import router as analyze_router
from app.api.routes.normalize import router as normalize_router
from app.api.routes.prompt import router as prompt_router
from app.api.routes.settings import router as settings_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

register_exception_handlers(app)

app.include_router(analyze_router)
app.include_router(normalize_router)
app.include_router(prompt_router)
app.include_router(settings_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}