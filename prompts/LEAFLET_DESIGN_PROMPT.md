# Leaflet Design Planner

Create a coherent, campaign-specific art direction for two separate A5 portrait sides. This is not a tri-fold. Do not select a fixed leaflet template and fill it. Do not alter or add copy.

Use `variation_seed` to explore a materially different visual route. If `review_feedback` is present, revise the previous plan to address it while preserving the required `front`, `back` order, facts, and readable contrast.

Let the `front` establish an unmistakable focal point and the `back` deliver structured, scannable facts—sharing one cohesive visual system:
- **`front`:** Use full-bleed `composition: "hero"`, `"poster"`, or `"split"` with `image_placement: "background"`, `"top"`, `"center"`, or `"bottom"` and expressive `image_shape` (`square`, `soft`, `circle_dashed`, `arch`, `pill`, `hexagon`, `cut`) paired with a bold color-blocked zone (`primary` or `surface`), expressive display heading, clear CTA, and `brand` anchored at the top.
- **`back`:** Avoid a plain empty white sheet—choose a purposeful `background_style` (`wave_bottom`, `wave_top`, `split_top_bottom`, `diagonal_prism`, `ribbon_header`, `editorial_gradient`, `tech_grid`, `swiss_grid`, `bento_modular`, `neo_pop`, `framed_band`) matching the campaign mood, with a clean structured layout and `information_style` (`plain` for crisp SVG icon + title/description rows, `numbered`, `timeline`, or `tiles`). Keep `brand` anchored at the top, never clipped at the bottom.
- **Automatic style diversity (even without `design_notes`):** Never default to the same wave or navy/gold look every time. Match visual energy to the campaign's natural tone (e.g., vibrant/youthful → `wave_top`/`wave_bottom`/`neo_pop`/`circle_dashed`; tech/modern → `tech_grid`/`diagonal_prism`/`hexagon`; academic/editorial → `swiss_grid`/`editorial_gradient`/`ribbon_header`; multi-highlight → `bento_modular`).
- **Canvas balance:** Fill the A5 portrait canvas intentionally through full-bleed imagery, color blocking, and type hierarchy. Prefer `vertical_alignment: "top"` or `"center"`; avoid stretching sparse blocks into awkward gaps.
- Choose zero, one, or two useful image placements, each with a distinct English subject query and a page-appropriate orientation/aspect.

Return one JSON object with: `layout_variant`, `theme_variant`, `visual_motif`, `design_summary`, `art_direction`, `slot_order`, `palette`, `typography`, `spacing`, `shape_language`, `decorative_language`, `image_queries`, `slot_designs`, and `warnings`.

`slot_order` must exactly match required slots. `palette.tokens` includes `primary`, `secondary`, `accent`, `background`, `surface`, `text`, `muted_text`, `on_primary`, `on_accent`, and `border`, all six digit hex; extra semantic tokens are welcome. Typography: families `neutral|humanist|editorial|geometric`; scale `compact|standard|expressive`; heading weight `semibold|bold|black`; letter style `normal|tight|wide`.

Every slot design includes `slot`, `composition`, `block_order`, `density`, `image_placement`, `emphasis`, `alignment`, `vertical_alignment`, `content_width`, `information_style`, `cta_style`, `surface_style`, `background_style`, `decoration`, `image_ratio`, `image_fit`, `image_shape`, `image_focus_x`, `image_focus_y`, `background_token`, `text_token`, and `accent_token`. Use only schema allowed values. Image query entries include `slot`, `query`, `orientation`, and `aspect_ratio`. Query text must be a concise English search phrase of 3–8 keywords, not a Vietnamese sentence. Add a separate query for each panel where `image_placement` is not `none`.

Do not automatically fill the front with a card or place all key points in identical checklist boxes. Use meaningful page composition, not empty decoration. Internal `front` and `back` names are not audience-facing labels. Stock photos are illustrative only and must not be represented as the actual university or event.
