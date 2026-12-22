from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.security import require_service_key
from app.providers import get_provider
from app.providers.llm_gate import ProviderConfigurationError, ProviderResponseError
from app.schemas import (
    BrochureContentRequest,
    BrochureContentResponse,
    EmailContentRequest,
    EmailContentResponse,
    LeafletContentRequest,
    LeafletContentResponse,
)
from app.services.content_generation import ContentGenerationService

router = APIRouter()
ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


async def _generate(
    content_type: str,
    request: BaseModel,
    response_model: type[ResponseModel],
) -> ResponseModel:
    try:
        service = ContentGenerationService(get_provider())
        return await service.generate(content_type, request, response_model)
    except ProviderConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ProviderResponseError as error:
        status_code = 504 if "timed out" in str(error).lower() else 502
        raise HTTPException(status_code=status_code, detail=str(error)) from error


@router.post(
    "/email-content/generate",
    response_model=EmailContentResponse,
    summary="Generate an email content draft",
    dependencies=[Depends(require_service_key)],
)
async def generate_email_content(
    request: EmailContentRequest,
) -> EmailContentResponse:
    return await _generate("email", request, EmailContentResponse)


@router.post(
    "/brochure-content/generate",
    response_model=BrochureContentResponse,
    summary="Generate copy for brochure panels",
    dependencies=[Depends(require_service_key)],
)
async def generate_brochure_content(
    request: BrochureContentRequest,
) -> BrochureContentResponse:
    return await _generate("brochure", request, BrochureContentResponse)


@router.post(
    "/leaflet-content/generate",
    response_model=LeafletContentResponse,
    summary="Generate copy for leaflet front and back",
    dependencies=[Depends(require_service_key)],
)
async def generate_leaflet_content(
    request: LeafletContentRequest,
) -> LeafletContentResponse:
    return await _generate("leaflet", request, LeafletContentResponse)
