from typing import Any

from pydantic import BaseModel

from app.providers.base import ContentProvider


class MockProvider(ContentProvider):
    """Deterministic responses for Swagger contract checks; this is not an AI."""

    name = "mock"

    async def generate_json(
        self,
        content_type: str,
        prompt: str,
        request: BaseModel,
    ) -> dict[str, Any]:
        data = request.model_dump()
        if content_type.endswith("-design"):
            return {
                "layout_variant": "hero",
                "theme_variant": "violet, teal and coral",
                "visual_motif": "learning",
                "design_summary": (
                    "Bố cục giáo dục có tiêu đề nổi bật, bảng màu nhất quán và nhiều vùng ảnh."
                ),
                "slot_order": data["required_slots"],
                "palette": {
                    "tokens": {
                        "primary": "#49318D",
                        "secondary": "#16A89A",
                        "accent": "#F27868",
                        "background": "#F6F2FB",
                        "surface": "#FFFFFF",
                        "text": "#241A3A",
                        "muted_text": "#514668",
                        "on_primary": "#FFFFFF",
                        "on_accent": "#241A3A",
                        "border": "#D9D1E8",
                        "sunlight": "#F8C84A",
                    }
                },
                "image_queries": [
                    {
                        "slot": slot,
                        "query": "university students collaborating in a bright modern classroom",
                    }
                    for slot in data["required_slots"][: min(3, len(data["required_slots"]))]
                ],
                "slot_designs": [
                    {
                        "slot": slot,
                        "composition": "hero" if slot in {"cover", "front", "email_header"} else "cards",
                        "block_order": ["brand", "image", "eyebrow", "preheader", "heading", "body", "key_points", "cta", "closing"],
                        "density": "balanced",
                        "image_placement": "top" if slot in data["required_slots"][: min(3, len(data["required_slots"]))] else "none",
                        "emphasis": "primary" if slot in {"cover", "front", "email_header"} else "supporting",
                        "background_token": "primary" if slot in {"cover", "front", "email_header"} else "surface",
                        "text_token": "on_primary" if slot in {"cover", "front", "email_header"} else "text",
                        "accent_token": "sunlight" if slot in {"cover", "front", "email_header"} else "accent",
                    }
                    for slot in data["required_slots"]
                ],
                "warnings": ["Mock response: layout plan này chưa được AI tạo."],
            }
        facts = [f"{label}: {value}" for label, value in data["facts"].items()]
        emphasis = data.get("emphasis") or data["purpose"]
        purpose = data["purpose"]
        audience = data["audience"]

        if content_type == "email":
            return {
                "subject_options": [
                    f"{audience} ơi, cùng khám phá {purpose}",
                    f"{purpose}: {emphasis}",
                ],
                "preheader": f"Thông tin dành cho {audience}",
                "heading": purpose,
                "body": (
                    f"Nhà trường trân trọng mời {audience} tham gia "
                    f"{purpose}. {emphasis}. {' '.join(facts)}"
                ).strip(),
                "key_points": facts,
                "cta_label": "Tìm hiểu thêm",
                "closing": "Nhà trường trân trọng kính mời.",
                "warnings": ["Mock response: nội dung này chưa được AI tạo."],
            }

        if content_type == "brochure":
            details = "\n".join(facts) or "Thông tin sự kiện sẽ được cập nhật."
            slots = data.get("template_slots") or [
                "cover",
                "inside_flap",
                "inside_left",
                "inside_center",
                "inside_right",
                "back",
            ]
            section_content = {
                "cover": (purpose, emphasis),
                "inside_flap": (
                    "Trải nghiệm tại sự kiện",
                    f"{audience} có thể {emphasis.lower()}.",
                ),
                "inside_left": ("Thông tin chính", details),
                "inside_center": ("Ngành học", data.get("industry") or purpose),
                "inside_right": ("Đăng ký tham gia", "Tìm hiểu thêm với Đại học Gia Định."),
                "back": ("Đại học Gia Định", details),
            }
            return {
                "sections": [
                    {
                        "slot": slot,
                        "heading": section_content.get(
                            slot, ("Thông tin Open Day", details)
                        )[0],
                        "body": section_content.get(
                            slot, ("Thông tin Open Day", details)
                        )[1],
                    }
                    for slot in slots
                ],
                "warnings": ["Mock response: nội dung này chưa được AI tạo."],
            }

        if content_type == "leaflet":
            details = "\n".join(facts) or "Thông tin sự kiện sẽ được cập nhật."
            slots = data.get("template_slots") or ["front", "back"]
            return {
                "front": {
                    "slot": slots[0] if len(slots) > 0 else "front",
                    "heading": purpose,
                    "body": emphasis,
                },
                "back": {
                    "slot": slots[1] if len(slots) > 1 else "back",
                    "heading": "Thông tin sự kiện",
                    "body": f"{details}\nNội dung: {emphasis}",
                },
                "warnings": ["Mock response: nội dung này chưa được AI tạo."],
            }

        raise ValueError(f"Unsupported content type: {content_type}")

    async def review_visual(
        self,
        prompt: str,
        request: BaseModel,
        screenshot: bytes,
    ) -> dict[str, Any]:
        return {
            "score": 8,
            "passed": True,
            "issues": [],
            "recommendations": [],
        }
