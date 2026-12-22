# Agent Instructions: Education Campaign Content and Design

These rules govern every code change, prompt edit, and design decision in this service. The service produces editable education campaign copy and print/email-ready visual drafts for **email**, **tri-fold brochure**, and **two-sided leaflet**. Treat user-provided screenshots as visual direction references, never as specifications that override campaign facts, physical print constraints, or reusable architecture.

## 1. Core Principles

- **Art-directed, not generic:** Every output must look intentionally designed for a real university campaign—clear focal point, deliberate hierarchy, balanced density, and print/email polish.
- **Data-driven, never hardcoded:** Visual variety must come from reusable layout primitives, typography pairings, color tokens, and structured design plans—never from topic-specific Python branches or one-off CSS.
- **Strict factual fidelity:** Never invent claims, dates, schedules, venues, scholarships, facilities, outcomes, contact details, or links absent from the approved campaign input.
- **No dead code or fake options:** Every field in the design schema must be wired and visually meaningful in the renderer. Never leave unused CSS blocks, unpassed parameters, or enum values that only tweak padding by a few pixels.

## 2. Keep the Three Formats Physically Distinct

- **Email:** Responsive single-column reading flow, useful preheader, clear hierarchy, scannable fact/highlight blocks, accessible CTA, and clean closing. Avoid print-only styling or stacked overlapping card shadows.
- **Brochure:** A4 landscape (`297mm × 210mm`), two-sided tri-fold with three equal panels per side. Always preserve physical panel order:
  - Outside spread: `back`, `inside_flap`, `cover`
  - Inside spread: `inside_left`, `inside_center`, `inside_right`
- **Leaflet:** A5 portrait (`148mm × 210mm`), two separate sides in `front`, `back` order. Never silently turn a leaflet into a tri-fold.

## 3. Zero Campaign-Specific Hardcoding

- Never branch on campaign names, event names, majors, industries, audience labels, or keywords (e.g., `Open Day`, `CNTT`, `technology`, `admissions`) to pick copy, colors, layouts, or images.
- Never embed campaign copy, sample dates, institutions, logos, image URLs, photographer names, or CTA text inside renderer code or CSS. Render only validated pipeline data.
- Never add one-off HTML/CSS for a single screenshot or campaign. Express visual patterns as reusable primitives controlled by validated design tokens.
- Fixed physical dimensions, bleed/fold constraints, safe typography stacks, and brand-level configuration are allowed; keep them cleanly separated from campaign data.
- Preserve valid agent design decisions. Apply fallbacks only for missing or invalid fields, and emit a clear warning whenever a visible fallback is used.

## 4. Content Generation Rules

- Write specific, engaging Vietnamese copy grounded strictly in supplied facts and approved emphasis.
- Give each section/slot a distinct communicative role; do not repeat the same sentence across heading, body, key points, and CTA.
- Structure supplied facts into scannable blocks (event details, concise highlights, numbered/grouped points) without fabricating extra activities or benefits.
- Keep copy structured and editable. Never output HTML, CSS, inline styles, scripts, or image URLs in content responses.
- **Never leak internal slot names:** Technical identifiers (`front`, `back`, `cover`, `inside_flap`, `inside_left`, `inside_center`, `inside_right`, `email_header`, etc.) must never appear as visible headings, eyebrows, or labels on the rendered piece.

## 5. Design Planning & Print-Grade Visual System

- **Separation of concerns:** The design agent acts as an Art Director (choosing visual system, palette, typography, slot compositions, and image queries); the renderer owns safe, deterministic HTML/CSS.
- **Real layout primitives, not 1-column slop:** Do not reduce all layouts to a single vertical flex stack inside a padded white box. Support genuinely distinct, reusable primitives:
  - Full-bleed hero/cover with readable contrast overlay
  - Color-blocked split bands (top/bottom or side-by-side)
  - Structured info grids, fact strips, numbered/timeline lists, and callout bands
  - Consistent brand header/footer anchors that never get clipped at page edges
- **Cross-slot visual cohesion:** All slots in an artifact must share one unified visual direction (palette, typography pairing, surface treatment, and rhythm). Do not let each slot invent an unrelated card/shadow/border style.
- **Canvas balance & whitespace discipline:** Fill A4 panels and A5 pages intentionally through scale, imagery, and color blocking. Avoid leaving 40%+ accidental blank space, and never use `justify-content: space-between` to stretch sparse blocks into awkward gaps.
- **Typography:** Use intentional, Vietnamese-capable font pairings (loaded safely for both browser preview and offline/Gotenberg PDF rendering) with clear display-to-body hierarchy. Vietnamese diacritics must remain crisp and legible at actual print size.
- **Flexible, accessible color:** Do not restrict campaigns to a tiny preset theme list. Use a shared semantic hex palette validated by Pydantic, and enforce WCAG contrast (`>= 4.5:1`) for all text/background pairs.

## 6. Asset Discovery & Imagery

- Prefer approved/curated institution assets when configured, followed by configured stock providers (e.g., Unsplash). Never scrape arbitrary pages or copy another designer's finished work.
- Enforce strict subject and aspect-ratio relevance. Reject off-topic stock photos rather than shipping irrelevant imagery.
- Frame images intentionally (`object-fit`, `object-position`, aspect ratio) so subjects and faces are not awkwardly cropped.
- Stock photos are illustrative only—never present them as documentary proof of the university's facilities, students, or actual event. Always preserve required photographer/source attribution.
- When no usable photo is found, render an intentional, polished vector/geometric treatment that clearly reads as graphic design (not a fake photo) and record a warning.

## 7. Schema, Security & Rendering

- Validate all model-controlled design values with Pydantic using explicit bounds, regexes, and allowlists for CSS-facing tokens.
- Escape all user/model text and attribute values. Never interpolate raw model-provided HTML, CSS, URLs, selectors, or class names.
- Handle sparse or empty optional fields gracefully: omit absent blocks and rebalance remaining blocks cleanly.
- Preview HTML and exported PDF must render from the exact same saved artifact. Preserve `@page` dimensions, print color accuracy (`print-color-adjust: exact`), fold boundaries, and page breaks.
- Minimize external runtime dependencies so Gotenberg PDF rendering stays reliable even without external network access.

## 8. Visual Quality Bar & Verification

Before marking any design or renderer change complete, verify that:

1. The primary message and focal point are immediately clear at a glance.
2. Imagery, color blocking, typography, and info blocks form a cohesive visual system across all panels/sides—not disconnected generic cards.
3. No internal slot names, debug labels, or clipped elements appear on the rendered output.
4. Whitespace is intentional; sparse content does not leave giant dead voids or stretched gaps.
5. Vietnamese text and attributions are crisp and legible at actual print size.
6. Visual QA captures and inspects each page/spread cleanly (without preview toolbars) in both browser preview and PDF when print output is affected.

## 9. Change Workflow

- Read the relevant schemas, prompts, renderer, and tests before modifying behavior.
- Prefer improvements to reusable schemas, prompts, design tokens, and generic renderer primitives over special-case conditionals.
- Keep `examples/`, `docs/api-contract.md`, and `tests/` in sync whenever schemas or rendering contracts change.
- Verify across all three formats (`email`, `brochure`, `leaflet`) so improvements do not regress another format.
- Report concisely what changed, what was verified, and any remaining configuration or asset dependencies.
