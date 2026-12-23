from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.core.config import settings
from app.core.http_client import close_http_client
from app.services.artifact_store import ArtifactStore

_MAIN_PARENTS = Path(__file__).resolve().parents
UI_HTML_PATH = (
    _MAIN_PARENTS[3] / "smart-crm-campaign-gdu-v1.html"
    if len(_MAIN_PARENTS) > 3
    else Path("/nonexistent/smart-crm-campaign-gdu-v1.html")
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ArtifactStore()
    yield
    await close_http_client()


app = FastAPI(
    title=settings.app_name,
    description=(
        "Generate education campaign content, email/print visual template drafts, "
        "content audits, sentiment analysis, and comment reply suggestions. "
        "This API does not approve or send email."
    ),
    version=settings.app_version,
    docs_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).resolve().parent / "static"),
    name="static",
)


@app.get("/", include_in_schema=False)
async def serve_ui():
    if UI_HTML_PATH.is_file():
        return FileResponse(UI_HTML_PATH, media_type="text/html; charset=utf-8")
    return HTMLResponse(
        '<h1>GDU AI Campaign Service</h1><p>Mở <a href="/docs">/docs</a> để xem API.</p>'
    )


@app.get("/docs", include_in_schema=False)
async def swagger_docs() -> HTMLResponse:
    docs = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{settings.app_name} - Swagger UI",
    )
    page = docs.body.decode("utf-8").replace(
        "</body>", '<script src="/static/swagger-preview.js"></script></body>'
    )
    return HTMLResponse(page)
