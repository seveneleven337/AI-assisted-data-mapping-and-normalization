from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5000",
        "http://127.0.0.1:5000",
    ],
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Accept",
        "Content-Type",
        "Authorization",
    ],
)

register_exception_handlers(app)

app.include_router(analyze_router)
app.include_router(normalize_router)
app.include_router(prompt_router)
app.include_router(settings_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}