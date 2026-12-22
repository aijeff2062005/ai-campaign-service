import asyncio
import secrets
from uuid import uuid4

from pydantic import ValidationError

from app.core.config import settings
from app.providers.base import ContentProvider
from app.providers.llm_gate import ProviderResponseError
from app.schemas.design import (
    DesignPalette,
    DesignAgentInput,
    DesignImageQuery,
    DesignGenerationResponse,
    DesignPlan,
    DesignTypography,
    SlotDesign,
    VisualReviewResult,
    contrast_ratio,
)
from app.services.artifact_store import ArtifactStore
from app.services.design_renderer import render_design
from app.services.image_search import DesignImage, UnsplashImageSearch
from app.services.prompt_loader import load_design_prompt
from app.services.visual_quality import review_preview


LAYOUTS = ["editorial", "cards", "hero", "split", "timeline"]
COMPONENTS = [
    "brand", "image", "eyebrow", "preheader", "heading", "body",
    "key_points", "cta", "closing",
]
DEFAULT_PALETTE = {
    "primary": "#26364A",
    "secondary": "#58748B",
    "accent": "#C4833D",
    "background": "#F3F4F5",
    "surface": "#FFFFFF",
    "text": "#202A35",
    "muted_text": "#4B5968",
    "on_primary": "#FFFFFF",
    "on_accent": "#202A35",
    "border": "#D6D9DC",
}
SLOTS = {
    "email": ["email_header", "email_body", "key_points", "cta", "closing"],
    "brochure": [
        "back",
        "inside_flap",
        "cover",
        "inside_left",
        "inside_center",
        "inside_right",
    ],
    "leaflet": ["front", "back"],
}


class DesignGenerationService:
    def __init__(self, provider: ContentProvider, store: ArtifactStore) -> None:
        self.provider = provider
        self.store = store

    async def generate(
        self, format: str, content_id: str, design_notes: str | None
    ) -> DesignGenerationResponse:
        stored_format, content = self.store.get_content(content_id)
        if stored_format != format:
            raise ValueError(
                f"Content ID belongs to {stored_format}; requested design format is {format}"
            )

        required_slots = SLOTS[format]
        if format == "brochure":
            stored_slots = [
                section.get("slot") for section in content.get("sections", [])
            ]
            if len(stored_slots) != len(required_slots) or set(stored_slots) != set(
                required_slots
            ):
                raise ValueError(
                    "Brochure design preview requires the standard six tri-fold slots"
                )
        review_feedback: list[str] = []
        final_plan: DesignPlan | None = None
        final_html = ""
        final_images: dict[str, DesignImage] = {}
        for attempt in range(1, settings.design_review_attempts + 1):
            agent_input = DesignAgentInput(
                format=format,
                content=content,
                available_layouts=LAYOUTS,
                available_components=COMPONENTS,
                required_slots=required_slots,
                design_notes=design_notes,
                variation_seed=secrets.token_hex(6),
                review_feedback=review_feedback,
            )
            result = await self.provider.generate_json(
                f"{format}-design", load_design_prompt(format), agent_input
            )
            result, used_fallbacks = self._normalize_plan(
                result, required_slots, format, content
            )
            try:
                plan = DesignPlan.model_validate(result)
            except (ValidationError, TypeError, ValueError) as error:
                field_errors = []
                if isinstance(error, ValidationError):
                    field_errors = [
                        f"{'.'.join(str(part) for part in item['loc']) or 'plan'}: "
                        f"{item.get('msg', item['type'])[:180]}"
                        for item in error.errors(include_url=False, include_input=False)
                    ]
                detail = "; ".join(field_errors) or "invalid JSON fields"
                if attempt < settings.design_review_attempts:
                    review_feedback = [
                        "The previous design plan failed schema validation. "
                        "Keep the six-digit palette tokens but change any unsafe text/background combinations. "
                        + detail
                    ]
                    continue
                raise ProviderResponseError(
                    f"Generated design plan did not match its response schema ({detail})"
                ) from error
            if plan.slot_order != required_slots:
                raise ProviderResponseError(
                    "Generated design plan changed the required physical slot order"
                )
            if [section.slot for section in plan.slot_designs] != required_slots:
                raise ProviderResponseError(
                    "Generated design plan must describe each slot in physical order"
                )
            if used_fallbacks:
                plan.warnings.append(
                    "Một số trường thiết kế thiếu hoặc không hợp lệ đã được thay bằng lựa chọn an toàn."
                )

            images = await self._search_images(plan, format)
            if len(images) < len(plan.image_queries):
                plan.warnings.append(
                    "Một số truy vấn ảnh không có ảnh phù hợp; các vùng đó dùng minh họa đồ họa trừu tượng."
                )
                plan.design_summary = (
                    plan.design_summary[:360].rstrip()
                    + " Một số vùng dùng minh họa hình học do chưa có ảnh stock đủ liên quan."
                )

            design_id = str(uuid4())
            preview_token = secrets.token_urlsafe(24)
            html = render_design(
                format,
                content,
                plan,
                image=images,
                design_id=design_id,
                preview_token=preview_token,
            )
            final_plan, final_html, final_images = plan, html, images
            try:
                review = await review_preview(
                    self.provider,
                    format=format,
                    content=content,
                    design_summary=plan.design_summary,
                    design_notes=design_notes,
                    attempt=attempt,
                    html=html,
                )
            except Exception as error:
                plan.warnings.append(
                    "Không hoàn tất được kiểm tra trực quan tự động; cần xem preview trước khi dùng."
                )
                break
            if review.passed:
                break
            review_feedback = (review.recommendations or review.issues)[:8]
            if attempt == settings.design_review_attempts:
                plan.warnings.append(
                    "Kiểm tra trực quan chưa đạt hoàn toàn "
                    f"({review.score}/10): "
                    + "; ".join(review.issues[:3])
                )

        if final_plan is None:
            raise ProviderResponseError("Design generation produced no valid plan")
        plan = final_plan
        html = final_html
        images = final_images
        preview_token = self.store.save_design(
            design_id=design_id,
            content_id=content_id,
            format=format,
            plan=plan.model_dump(),
            html=html,
            provider=self.provider.name,
            preview_token=preview_token,
        )
        return DesignGenerationResponse(
            design_id=design_id,
            content_id=content_id,
            format=format,
            layout_variant=plan.layout_variant,
            theme_variant=plan.theme_variant,
            visual_motif=plan.visual_motif,
            design_summary=plan.design_summary,
            preview_url=(
                f"/v1/designs/{design_id}/preview?token={preview_token}"
            ),
            warnings=plan.warnings,
            provider=self.provider.name,
        )

    @staticmethod
    def _fallback_image_query(
        content: dict[str, object], format: str, slot: str
    ) -> str:
        slot_content: dict[str, object] = {}
        sections = content.get("sections")
        if isinstance(sections, list):
            slot_content = next(
                (
                    item for item in sections
                    if isinstance(item, dict) and item.get("slot") == slot
                ),
                {},
            )
        elif isinstance(content.get(slot), dict):
            slot_content = content[slot]  # type: ignore[assignment]
        elif format == "email":
            slot_content = content
        heading = str(slot_content.get("heading") or "")
        body = str(slot_content.get("body") or "")
        industry = str(content.get("industry") or "")
        purpose = str(content.get("purpose") or content.get("campaign_name") or "")
        specific_terms = " ".join((industry, purpose, heading, body[:100])).split()
        specific = " ".join(dict.fromkeys(specific_terms))
        return (specific or "education students learning")[:120]

    @staticmethod
    def _normalize_plan(
        result: dict[str, object],
        required_slots: list[str],
        format: str,
        content: dict[str, object],
    ) -> tuple[dict[str, object], bool]:
        """Normalize missing design choices without overriding valid agent plans."""
        normalized = dict(result)
        used_fallbacks = False

        if normalized.get("layout_variant") not in LAYOUTS:
            normalized["layout_variant"] = "editorial"
            used_fallbacks = True
        if normalized.get("visual_motif") not in {
            "campus", "learning", "technology", "community", "geometric"
        }:
            normalized["visual_motif"] = "learning"
            used_fallbacks = True
        summary = normalized.get("design_summary")
        if not isinstance(summary, str) or not 8 <= len(summary) <= 500:
            normalized["design_summary"] = "Bố cục giáo dục rõ ràng, dễ đọc và nhất quán theo chiến dịch."
            used_fallbacks = True
        theme_label = normalized.get("theme_variant")
        if not isinstance(theme_label, str) or not 2 <= len(theme_label) <= 80:
            normalized["theme_variant"] = "campaign palette"
            used_fallbacks = True

        try:
            palette = DesignPalette.model_validate(normalized.get("palette"))
        except (ValidationError, TypeError, ValueError):
            # Preserve every valid hex token the AI chose instead of wiping the whole palette.
            raw_palette = normalized.get("palette")
            raw_tokens = raw_palette.get("tokens") if isinstance(raw_palette, dict) else None
            merged_tokens = dict(DEFAULT_PALETTE)
            if isinstance(raw_tokens, dict):
                for key, val in raw_tokens.items():
                    if (
                        isinstance(key, str)
                        and isinstance(val, str)
                        and len(val.strip()) == 7
                        and val.strip().startswith("#")
                    ):
                        try:
                            int(val.strip()[1:], 16)
                            merged_tokens[key] = val.strip().upper()
                        except ValueError:
                            pass
            try:
                palette = DesignPalette(tokens=merged_tokens)
            except (ValidationError, TypeError, ValueError):
                palette = DesignPalette(tokens=DEFAULT_PALETTE)
            used_fallbacks = True
        palette, palette_adjusted = DesignGenerationService._ensure_palette_contrast(palette)
        used_fallbacks = used_fallbacks or palette_adjusted
        normalized["palette"] = palette.model_dump()
        if "theme_variant" not in normalized:
            normalized["theme_variant"] = "campaign palette"

        for field, default in (
            ("typography", DesignTypography().model_dump()),
            ("spacing", "balanced"),
            ("shape_language", "soft"),
            ("decorative_language", "none"),
            ("art_direction", ""),
        ):
            try:
                if field == "typography":
                    normalized[field] = DesignTypography.model_validate(
                        normalized.get(field, default)
                    ).model_dump()
                elif field == "spacing" and normalized.get(field) not in {
                    "compact", "balanced", "generous"
                }:
                    normalized[field] = default
                    used_fallbacks = True
                elif field == "shape_language" and normalized.get(field) not in {
                    "angular", "soft", "organic", "editorial", "minimal"
                }:
                    normalized[field] = default
                    used_fallbacks = True
                elif field == "decorative_language" and normalized.get(field) not in {
                    "none", "geometric", "organic", "linework", "editorial"
                }:
                    normalized[field] = default
                    used_fallbacks = True
                elif field == "art_direction":
                    value = normalized.get(field, default)
                    normalized[field] = value[:240] if isinstance(value, str) else default
                    used_fallbacks = used_fallbacks or not isinstance(value, str)
            except (ValidationError, TypeError, ValueError):
                normalized[field] = default
                used_fallbacks = True

        if not isinstance(normalized.get("slot_order"), list):
            normalized["slot_order"] = required_slots
            used_fallbacks = True
        elif normalized["slot_order"] != required_slots:
            normalized["slot_order"] = required_slots
            used_fallbacks = True

        if not isinstance(normalized.get("warnings"), list):
            normalized["warnings"] = []
            used_fallbacks = True
        else:
            raw_warnings = normalized["warnings"]
            clean_warnings = [str(item)[:300] for item in raw_warnings[:10] if str(item).strip()]
            if clean_warnings != raw_warnings:
                used_fallbacks = True
            normalized["warnings"] = clean_warnings

        raw_image_queries = normalized.get("image_queries")
        valid_image_queries: list[dict[str, object]] = []
        seen_image_slots: set[str] = set()
        if isinstance(raw_image_queries, list):
            for candidate in raw_image_queries[:4]:
                try:
                    parsed_query = DesignImageQuery.model_validate(candidate)
                except (ValidationError, TypeError, ValueError):
                    used_fallbacks = True
                    continue
                concise_query = " ".join(parsed_query.query.split()[:8])
                parsed_query = parsed_query.model_copy(update={"query": concise_query})
                if parsed_query.slot not in required_slots or parsed_query.slot in seen_image_slots:
                    used_fallbacks = True
                    continue
                valid_image_queries.append(parsed_query.model_dump())
                seen_image_slots.add(parsed_query.slot)
        if not valid_image_queries:
            requested_query = normalized.get("image_query")
            if not isinstance(requested_query, str) or len(requested_query.strip()) < 3:
                requested_query = DesignGenerationService._fallback_image_query(
                    content, format, "cover" if format == "brochure" else "front" if format == "leaflet" else "email_header"
                )
            candidate_designs = normalized.get("slot_designs")
            if not isinstance(candidate_designs, list):
                candidate_designs = []
            target_slot = next(
                (
                    item.get("slot")
                    for item in candidate_designs
                    if isinstance(item, dict)
                    and item.get("slot") in required_slots
                    and item.get("image_placement", "none") != "none"
                ),
                "cover" if format == "brochure" else "front" if format == "leaflet" else "email_header",
            )
            if target_slot not in required_slots:
                target_slot = required_slots[0]
            valid_image_queries = [
                {
                    "slot": target_slot,
                    "query": requested_query,
                }
            ]
            used_fallbacks = True
        normalized["image_queries"] = valid_image_queries
        requested_image_slots = {item["slot"] for item in valid_image_queries}

        raw_designs = normalized.get("slot_designs")
        if not isinstance(raw_designs, list):
            raw_designs = []
        by_slot = {
            item.get("slot"): item
            for item in raw_designs
            if isinstance(item, dict) and isinstance(item.get("slot"), str)
        }
        fallback_blocks = [
            "brand", "image", "eyebrow", "preheader", "heading", "body",
            "key_points", "cta", "closing",
        ]
        slot_designs = []
        for slot in required_slots:
            candidate = by_slot.get(slot)
            is_lead_slot = slot in {"cover", "front", "email_header"}
            defaults = SlotDesign(
                slot=slot,
                composition="hero" if is_lead_slot else "editorial",
                block_order=(
                    fallback_blocks
                    if is_lead_slot
                    else ["eyebrow", "heading", "body", "key_points", "closing"]
                ),
                density="balanced",
                image_placement="none",
                emphasis="primary" if is_lead_slot else "supporting",
            ).model_dump()
            clean_candidate = {**defaults, **candidate} if isinstance(candidate, dict) else defaults
            try:
                parsed = SlotDesign.model_validate(clean_candidate)
            except (ValidationError, TypeError, ValueError):
                # Keep every valid decision and repair only individual invalid fields.
                parsed_data = dict(defaults)
                if isinstance(candidate, dict):
                    for field_name, field_value in candidate.items():
                        if field_name == "slot":
                            continue
                        try:
                            parsed_data[field_name] = SlotDesign.model_validate(
                                {**defaults, field_name: field_value}
                            ).model_dump()[field_name]
                        except (ValidationError, TypeError, ValueError):
                            used_fallbacks = True
                parsed_data["slot"] = slot
                parsed = SlotDesign.model_validate(parsed_data)
                used_fallbacks = True
            if slot in requested_image_slots and parsed.image_placement == "none":
                parsed = parsed.model_copy(update={"image_placement": "top"})
                used_fallbacks = True
            background_token = parsed.background_token
            text_token = parsed.text_token
            accent_token = parsed.accent_token
            if background_token not in palette.tokens:
                background_token = "surface"
                used_fallbacks = True
            if accent_token not in palette.tokens:
                accent_token = "accent"
                used_fallbacks = True
            if (
                text_token not in palette.tokens
                or contrast_ratio(
                    palette.tokens[background_token],
                    palette.tokens.get(text_token, palette.tokens["text"]),
                ) < 4.5
            ):
                readable_tokens = [
                    name
                    for name, color in palette.tokens.items()
                    if contrast_ratio(palette.tokens[background_token], color) >= 4.5
                ]
                text_token = next(
                    (name for name in ("text", "on_primary", "on_accent") if name in readable_tokens),
                    readable_tokens[0] if readable_tokens else "text",
                )
                if not readable_tokens:
                    background_token = "surface"
                    text_token = "text"
                used_fallbacks = True
            parsed = parsed.model_copy(
                update={
                    "background_token": background_token,
                    "text_token": text_token,
                    "accent_token": accent_token,
                }
            )
            slot_designs.append(parsed.model_dump())
        normalized["slot_designs"] = slot_designs
        # A planned image placement must have its own query. Derive a narrow query
        # from that slot's approved copy when the planner omitted one.
        query_by_slot = {item["slot"]: item for item in valid_image_queries}
        for slot_design in slot_designs:
            slot_name = str(slot_design["slot"])
            if (
                slot_design["image_placement"] != "none"
                and slot_name not in query_by_slot
                and len(valid_image_queries) < 4
            ):
                query_by_slot[slot_name] = {
                    "slot": slot_name,
                    "query": DesignGenerationService._fallback_image_query(
                        content, format, slot_name
                    ),
                    "orientation": "portrait" if slot_design["image_ratio"] in {"portrait", "tall"} else "landscape",
                    "aspect_ratio": slot_design["image_ratio"] if slot_design["image_ratio"] != "auto" else "landscape",
                }
                used_fallbacks = True
        normalized["image_queries"] = list(query_by_slot.values())[:4]
        return normalized, used_fallbacks

    @staticmethod
    def _ensure_palette_contrast(
        palette: DesignPalette,
    ) -> tuple[DesignPalette, bool]:
        tokens = dict(palette.tokens)
        original_tokens = dict(palette.tokens)
        adjusted = False

        def choose_foreground(backgrounds: list[str], preferred: str) -> str:
            candidates = [preferred, "text", "on_primary", "on_accent"]
            candidates.extend(name for name in tokens if name not in candidates)
            for name in candidates:
                if name in tokens and all(
                    contrast_ratio(tokens[name], tokens[background]) >= 4.5
                    for background in backgrounds
                ):
                    return name
            black, white = "#161616", "#FFFFFF"
            chosen = max(
                (black, white),
                key=lambda color: min(
                    contrast_ratio(color, tokens[background]) for background in backgrounds
                ),
            )
            tokens[preferred] = chosen
            return preferred

        best_text = max(
            ("#161616", "#FFFFFF"),
            key=lambda color: min(
                contrast_ratio(color, tokens[background])
                for background in ("background", "surface")
            ),
        )
        if min(
            contrast_ratio(best_text, tokens[background])
            for background in ("background", "surface")
        ) < 4.5:
            tokens["surface"] = tokens["background"]
            adjusted = True
        text_token = choose_foreground(["background", "surface"], "text")
        muted_token = choose_foreground(["background"], "muted_text")
        if text_token != "text":
            tokens["text"] = tokens[text_token]
            adjusted = True
        if muted_token != "muted_text":
            tokens["muted_text"] = tokens[muted_token]
            adjusted = True
        for foreground, background in (("on_primary", "primary"), ("on_accent", "accent")):
            safe_foreground = choose_foreground([background], foreground)
            if safe_foreground != foreground:
                tokens[foreground] = tokens[safe_foreground]
                adjusted = True
        return DesignPalette(tokens=tokens), adjusted or tokens != original_tokens

    async def _search_images(self, plan: DesignPlan, format: str) -> dict[str, DesignImage]:
        query_specs = plan.image_queries
        if not query_specs:
            return {}
        search = UnsplashImageSearch()
        results = await asyncio.gather(
            *(
                search.search(
                    item.query,
                    orientation=item.orientation,
                    aspect_ratio=item.aspect_ratio,
                )
                for item in query_specs
            ),
            return_exceptions=True,
        )
        return {
            item.slot: result
            for item, result in zip(query_specs, results)
            if result is not None and not isinstance(result, BaseException)
        }
