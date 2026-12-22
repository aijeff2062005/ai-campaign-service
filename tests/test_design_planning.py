import unittest

from app.schemas.design import DesignPlan
from app.services.design_generation import DesignGenerationService
from app.services.design_renderer import render_design
from app.services.image_search import UnsplashImageSearch
from app.services.prompt_loader import load_design_prompt, load_visual_review_prompt


PALETTE = {
    "primary": "#18304A",
    "secondary": "#2E7779",
    "accent": "#F4B73F",
    "background": "#F4F6F8",
    "surface": "#FFFFFF",
    "text": "#19232D",
    "muted_text": "#4C5A66",
    "on_primary": "#FFFFFF",
    "on_accent": "#19232D",
    "border": "#D4DCE3",
}


class DesignPlanningTests(unittest.TestCase):
    def test_format_prompts_load_distinct_knowledge(self):
        email = load_design_prompt("email")
        brochure = load_design_prompt("brochure")
        leaflet = load_design_prompt("leaflet")
        self.assertIn("Email Marketing Design Knowledge", email)
        self.assertIn("Brochure Design Knowledge", brochure)
        self.assertIn("Leaflet Design Knowledge", leaflet)

    def test_missing_image_query_is_derived_from_its_own_slot(self):
        result = {
            "layout_variant": "editorial",
            "theme_variant": "test campaign",
            "visual_motif": "learning",
            "design_summary": "Two sides with distinct roles.",
            "slot_order": ["front", "back"],
            "palette": {"tokens": PALETTE},
            "slot_designs": [
                {
                    "slot": "front",
                    "composition": "hero",
                    "block_order": ["brand", "heading", "image", "body", "cta"],
                    "image_placement": "top",
                    "image_ratio": "landscape",
                },
                {
                    "slot": "back",
                    "composition": "timeline",
                    "block_order": ["heading", "image", "body", "key_points"],
                    "image_placement": "side",
                    "image_ratio": "portrait",
                },
            ],
            "image_queries": [
                {
                    "slot": "front",
                    "query": "university students computer science lab",
                    "orientation": "landscape",
                    "aspect_ratio": "landscape",
                }
            ],
        }
        content = {
            "front": {"heading": "Open Day ngành công nghệ", "body": "Trải nghiệm học tập."},
            "back": {"heading": "Giao lưu giảng viên", "body": "Tìm hiểu ngành học."},
        }
        normalized, _ = DesignGenerationService._normalize_plan(
            result, ["front", "back"], "leaflet", content
        )
        plan = DesignPlan.model_validate(normalized)
        back_query = next(item for item in plan.image_queries if item.slot == "back")
        self.assertIn("Giao lưu giảng viên", back_query.query)
        self.assertEqual(back_query.aspect_ratio, "portrait")

    def test_technical_slot_names_are_not_visible_print_labels(self):
        result = {
            "layout_variant": "editorial",
            "theme_variant": "test campaign",
            "visual_motif": "learning",
            "design_summary": "Two sides with distinct roles.",
            "slot_order": ["front", "back"],
            "palette": {"tokens": PALETTE},
            "slot_designs": [
                {"slot": "front", "composition": "hero", "block_order": ["heading", "body"]},
                {"slot": "back", "composition": "editorial", "block_order": ["heading", "body"]},
            ],
        }
        normalized, _ = DesignGenerationService._normalize_plan(
            result,
            ["front", "back"],
            "leaflet",
            {
                "front": {"heading": "Lời mời", "body": "Cùng tham gia."},
                "back": {"heading": "Thông tin", "body": "Thời gian và địa điểm."},
            },
        )
        plan = DesignPlan.model_validate(normalized)
        html = render_design("leaflet", {
            "front": {"heading": "Lời mời", "body": "Cùng tham gia."},
            "back": {"heading": "Thông tin", "body": "Thời gian và địa điểm."},
        }, plan, design_id="test-design", preview_token="test-token-which-is-long-enough")
        self.assertNotIn(">FRONT<", html)
        self.assertNotIn(">BACK<", html)
        self.assertIn("Lời mời", html)
        body = html[html.rfind("</style>") + len("</style>"):]
        self.assertLess(body.index("design-block-brand"), body.index("design-block-heading"))

    def test_vietnamese_image_queries_become_compact_english_search_terms(self):
        query = UnsplashImageSearch._normalize_query(
            "Open Day Ngành Công Nghệ Thông Tin Cơ hội dành cho học sinh lớp 12"
        )
        self.assertIn("computer science", query)
        self.assertIn("high school students", query)
        self.assertLessEqual(len(query.split()), 8)

    def test_visual_review_checks_unbalanced_page_whitespace(self):
        prompt = load_visual_review_prompt()
        self.assertIn("each physical panel/page independently", prompt)
        self.assertIn("Do not treat whitespace as intentional solely", prompt)

    def test_eyebrow_strips_internal_slot_names_and_wires_information_style(self):
        result = {
            "layout_variant": "editorial",
            "theme_variant": "test campaign",
            "visual_motif": "learning",
            "design_summary": "Two sides with structured information.",
            "slot_order": ["front", "back"],
            "palette": {"tokens": PALETTE},
            "slot_designs": [
                {
                    "slot": "front",
                    "composition": "hero",
                    "block_order": ["brand", "eyebrow", "heading", "body", "cta"],
                    "image_placement": "background",
                },
                {
                    "slot": "back",
                    "composition": "editorial",
                    "block_order": ["eyebrow", "heading", "body", "key_points"],
                    "information_style": "numbered",
                },
            ],
        }
        content = {
            "front": {"eyebrow": "FRONT", "heading": "Lời mời", "body": "Cùng tham gia."},
            "back": {
                "eyebrow": "inside_left",
                "heading": "Thông tin",
                "body": "Lịch trình cụ thể.",
                "key_points": ["08:00 Đón khách", "09:00 Tham quan"],
            },
            "cta_label": "Đăng ký",
        }
        normalized, _ = DesignGenerationService._normalize_plan(
            result, ["front", "back"], "leaflet", content
        )
        plan = DesignPlan.model_validate(normalized)
        html = render_design(
            "leaflet",
            content,
            plan,
            design_id="test-design",
            preview_token="test-token-which-is-long-enough",
        )
        self.assertNotIn(">FRONT<", html)
        self.assertNotIn(">inside_left<", html)
        self.assertIn("info-numbered", html)

    def test_new_vector_styles_hexagon_and_two_tier_icon_points_render(self):
        partial_palette = dict(PALETTE)
        partial_palette["primary"] = "#065F46"
        partial_palette["accent"] = "#F59E0B"
        del partial_palette["border"]  # trigger smart partial merge instead of wiping palette
        result = {
            "layout_variant": "editorial",
            "theme_variant": "fresh emerald",
            "visual_motif": "learning",
            "design_summary": "Diverse vector styles with hexagon and icon points.",
            "slot_order": ["front", "back"],
            "palette": {"tokens": partial_palette},
            "slot_designs": [
                {
                    "slot": "front",
                    "composition": "hero",
                    "block_order": ["brand", "heading", "image", "body", "cta"],
                    "image_placement": "center",
                    "image_shape": "hexagon",
                    "background_style": "diagonal_prism",
                },
                {
                    "slot": "back",
                    "composition": "editorial",
                    "block_order": ["heading", "body", "key_points"],
                    "background_style": "swiss_grid",
                    "information_style": "plain",
                },
            ],
        }
        content = {
            "front": {"heading": "Ngày hội", "body": "Khám phá ngành học."},
            "back": {
                "heading": "Thông tin",
                "body": "Chi tiết sự kiện.",
                "key_points": [
                    "Thời gian: 08:00 - 15:30",
                    "Học bổng: Miễn phí tham dự",
                ],
            },
            "cta_label": "Đăng ký",
        }
        normalized, _ = DesignGenerationService._normalize_plan(
            result, ["front", "back"], "leaflet", content
        )
        plan = DesignPlan.model_validate(normalized)
        # Smart palette preservation kept #065F46 instead of wiping to DEFAULT_PALETTE
        self.assertEqual(plan.palette.tokens["primary"], "#065F46")
        html = render_design(
            "leaflet",
            content,
            plan,
            design_id="test-design-2",
            preview_token="test-token-which-is-long-enough",
        )
        self.assertIn("bg-diagonal_prism", html)
        self.assertIn("bg-swiss_grid", html)
        self.assertIn("image-shape-hexagon", html)
        self.assertIn("kp-title", html)
        self.assertIn("kp-desc", html)


if __name__ == "__main__":
    unittest.main()
