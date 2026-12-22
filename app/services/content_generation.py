from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from app.providers.base import ContentProvider
from app.providers.llm_gate import ProviderResponseError
from app.services.prompt_loader import load_content_prompt
from app.services.artifact_store import ArtifactStore

ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class ContentGenerationService:
    def __init__(self, provider: ContentProvider, store: ArtifactStore | None = None) -> None:
        self.provider = provider
        self.store = store or ArtifactStore()

    async def generate(
        self,
        content_type: str,
        request: BaseModel,
        response_model: type[ResponseModel],
    ) -> ResponseModel:
        prompt = load_content_prompt(content_type)
        result = await self.provider.generate_json(content_type, prompt, request)
        result["provider"] = self.provider.name
        content_id = str(uuid4())
        result["content_id"] = content_id
        try:
            validated = response_model.model_validate(result)
        except (ValidationError, TypeError, ValueError) as error:
            raise ProviderResponseError(
                f"Generated {content_type} content did not match its response schema"
            ) from error

        expected_slots = getattr(request, "template_slots", [])
        if expected_slots and content_type == "brochure":
            returned_slots = [section.slot for section in validated.sections]
            if returned_slots != expected_slots:
                raise ProviderResponseError(
                    "Generated brochure sections did not match requested template slots"
                )
        if expected_slots and content_type == "leaflet":
            returned_slots = [validated.front.slot, validated.back.slot]
            if returned_slots != expected_slots:
                raise ProviderResponseError(
                    "Generated leaflet panels did not match requested template slots"
                )

        prohibited_terms = [
            term.casefold().strip()
            for term in getattr(request, "prohibited_terms", [])
            if term.strip()
        ]
        if prohibited_terms:
            content_values = validated.model_dump(exclude={"warnings", "provider"})
            serialized_content = str(content_values).casefold()
            if any(term in serialized_content for term in prohibited_terms):
                validated.warnings.append(
                    "Bản nháp có thể chứa từ/cụm từ bị cấm; cần kiểm tra trước khi dùng."
                )
        self.store.save_content(content_id, content_type, validated.model_dump())
        return validated
