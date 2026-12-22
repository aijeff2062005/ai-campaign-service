from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from app.api import router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description=(
        "Generate education campaign content and visual template drafts. "
        "This API does not approve or send email."
    ),
    version=settings.app_version,
    docs_url=None,
)
app.include_router(router)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).resolve().parent / "static"),
    name="static",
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

