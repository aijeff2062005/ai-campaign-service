from fastapi import APIRouter

router = APIRouter()


@router.get("/health", summary="Check service availability")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-campaign-service"}

