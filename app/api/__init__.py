from fastapi import APIRouter

from app.api.routes.content import router as content_router
from app.api.routes.design import router as design_router
from app.api.routes.engagement import router as engagement_router
from app.api.routes.health import router as health_router

router = APIRouter()
router.include_router(health_router, tags=["Health"])
router.include_router(content_router, prefix="/v1", tags=["AI content"])
router.include_router(design_router, prefix="/v1", tags=["AI design"])
router.include_router(engagement_router, prefix="/v1", tags=["AI engagement"])
