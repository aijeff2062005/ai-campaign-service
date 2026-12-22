from html import escape
import re
from typing import Any

from app.schemas.design import DesignPlan, SlotDesign
from app.services.image_search import DesignImage

INTERNAL_SLOT_LABELS = {
    "front",
    "back",
    "cover",
    "insideflap",
    "insideleft",
    "insidecenter",
    "insideright",
    "emailheader",
    "emailbody",
    "keypoints",
    "cta",
    "closing",
}

FONT_IMPORT_CSS = (
    "@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800"
    "&family=Merriweather:wght@700;900"
    "&family=Montserrat:wght@600;700;800;900"
    "&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');"
)

BASE_CSS = """
* { box-sizing: border-box; }
html { color-scheme: light; -webkit-font-smoothing: antialiased; }
body {
  --font-body: 'Be Vietnam Pro', 'Segoe UI', system-ui, -apple-system, sans-serif;
  --font-heading: 'Plus Jakarta Sans', 'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif;
  margin: 0;
  font-family: var(--font-body);
  color: var(--palette-text);
  background: var(--palette-background);
}

/* Preview shell & toolbar (screen only) */
.preview-shell {
  min-height: 100vh;
  padding: 24px 20px 40px;
  background: var(--palette-background);
  color: var(--palette-text);
}
.preview-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  max-width: 1180px;
  margin: 0 auto 20px;
}
.preview-toolbar a,
.preview-toolbar button {
  border: 1px solid var(--palette-primary);
  border-radius: 6px;
  padding: 9px 14px;
  color: var(--palette-on_primary);
  background: var(--palette-primary);
  font: 700 13px/1 var(--font-body);
  text-decoration: none;
  cursor: pointer;
}
.preview-toolbar .hint {
  color: var(--palette-muted_text);
  font-size: 12px;
}

/* Brand anchor */
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font: 700 11px/1.15 var(--font-heading);
  letter-spacing: .06em;
  text-transform: uppercase;
}
.brand-mark {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  border: 2px solid var(--slot-accent, var(--palette-accent));
  border-radius: var(--surface-radius, 6px);
  color: var(--slot-accent, var(--palette-accent));
  font-weight: 800;
  font-size: 14px;
}
.brand-name { color: var(--slot-text, var(--palette-text)); }

/* Typography tokens */
.type-scale-compact {
  --type-display: clamp(24px, 3.2vw, 34px);
  --type-heading: clamp(18px, 2.3vw, 24px);
  --type-quiet: clamp(15px, 1.9vw, 20px);
  --type-body: 13.5px;
  --type-caption: 12px;
}
.type-scale-standard {
  --type-display: clamp(28px, 4vw, 42px);
  --type-heading: clamp(20px, 2.8vw, 30px);
  --type-quiet: clamp(16px, 2.1vw, 22px);
  --type-body: 14.5px;
  --type-caption: 12.5px;
}
.type-scale-expressive {
  --type-display: clamp(32px, 4.8vw, 50px);
  --type-heading: clamp(22px, 3.2vw, 34px);
  --type-quiet: clamp(17px, 2.3vw, 24px);
  --type-body: 15px;
  --type-caption: 13px;
}
.heading-weight-semibold { --heading-weight: 600; }
.heading-weight-bold { --heading-weight: 700; }
.heading-weight-black { --heading-weight: 800; }
.letter-style-normal { --heading-tracking: -.01em; }
.letter-style-tight { --heading-tracking: -.03em; }
.letter-style-wide { --heading-tracking: .02em; }

.font-heading-neutral { --font-heading: 'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif; }
.font-heading-humanist { --font-heading: 'Plus Jakarta Sans', 'Be Vietnam Pro', 'Segoe UI', sans-serif; }
.font-heading-editorial { --font-heading: 'Merriweather', Georgia, 'Times New Roman', serif; }
.font-heading-geometric { --font-heading: 'Montserrat', 'Be Vietnam Pro', 'Segoe UI', sans-serif; }
.font-body-neutral { --font-body: 'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif; }
.font-body-humanist { --font-body: 'Plus Jakarta Sans', 'Be Vietnam Pro', 'Segoe UI', sans-serif; }
.font-body-editorial { --font-body: 'Be Vietnam Pro', Georgia, serif; }
.font-body-geometric { --font-body: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif; }

/* Shape & spacing tokens */
.shape-angular { --surface-radius: 0px; }
.shape-soft { --surface-radius: 10px; }
.shape-organic { --surface-radius: 16px 4px 16px 4px; }
.shape-editorial { --surface-radius: 3px; }
.shape-minimal { --surface-radius: 0px; }

.spacing-compact { --section-gap: 0px; --slot-gap: 10px; }
.spacing-balanced { --section-gap: 0px; --slot-gap: 14px; }
.spacing-generous { --section-gap: 0px; --slot-gap: 18px; }

/* Core slot primitive */
.design-slot {
  position: relative;
  min-width: 0;
  overflow: hidden;
  padding: var(--slot-pad-y, 24px) var(--slot-pad-x, 24px);
  color: var(--slot-text);
  background: var(--slot-bg);
}
.design-slot > .slot-flow {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: var(--slot-gap, 14px);
  min-width: 0;
}
.design-slot.density-compact { --slot-pad-y: 16px; --slot-pad-x: 18px; --slot-gap: 9px; }
.design-slot.density-balanced { --slot-pad-y: 22px; --slot-pad-x: 22px; --slot-gap: 13px; }
.design-slot.density-airy { --slot-pad-y: 28px; --slot-pad-x: 26px; --slot-gap: 17px; }

.design-slot.align-center > .slot-flow { align-items: center; text-align: center; }
.design-slot.align-right > .slot-flow { align-items: flex-end; text-align: right; }
.design-slot.valign-center > .slot-flow { justify-content: center; }
.design-slot.valign-bottom > .slot-flow { justify-content: flex-end; }
/* Avoid awkward space-between voids; anchor only trailing CTA/closing cleanly */
.design-slot.valign-distributed > .slot-flow { justify-content: flex-start; }
.design-slot.valign-distributed .design-block-cta,
.design-slot.valign-distributed .design-block-closing { margin-top: auto; }

.design-slot.width-narrow > .slot-flow { max-width: 80%; }
.design-slot.width-standard > .slot-flow { max-width: 96%; }
.design-slot.width-wide > .slot-flow,
.design-slot.width-full > .slot-flow { max-width: 100%; }

/* Surface treatments (cohesive, never floating disconnected cards) */
.design-slot.surface-open { border: 0; box-shadow: none; }
.design-slot.surface-rule { border-top: 3px solid var(--slot-accent); }
.design-slot.surface-tint {
  background: color-mix(in srgb, var(--slot-bg) 92%, var(--slot-accent));
}
.design-slot.surface-frame {
  border-top: 3px solid var(--slot-accent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--slot-text) 12%, transparent);
}
.design-slot.surface-panel {
  background: color-mix(in srgb, var(--slot-bg) 96%, var(--slot-text));
}

/* Dynamic panel background styles (multi-layer SVG vector backdrops) */
.slot-backdrop-svg {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.brochure-spread > .spread-master-svg {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.design-slot.bg-framed_band {
  background: color-mix(in srgb, var(--slot-bg) 94%, var(--slot-accent));
  box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--slot-accent) 45%, transparent);
}
.design-slot.bg-bento_modular .design-block-body,
.design-slot.bg-bento_modular .key-points.info-tiles li {
  padding: 12px 14px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--slot-text) 5%, var(--slot-bg));
  border: 1px solid color-mix(in srgb, var(--slot-text) 10%, transparent);
}
.design-slot.bg-neo_pop .design-block-cta,
.design-slot.bg-neo_pop .key-points.info-tiles li {
  border: 2px solid var(--slot-text);
  box-shadow: 4px 4px 0 var(--slot-text);
}
.design-slot.bg-neo_pop .design-block-eyebrow {
  padding: 4px 10px;
  border: 1.5px solid var(--slot-text);
  background: var(--slot-accent);
  color: var(--palette-on_accent);
  box-shadow: 3px 3px 0 var(--slot-text);
}
.design-slot.bg-neo_pop .design-block-eyebrow::before { display: none; }

/* Flexible bottom & center image placements */
.design-slot.image-placement-bottom .design-block-image {
  margin-top: auto;
}
.design-slot.composition-hero.image-placement-bottom .design-block-image,
.design-slot.composition-poster.image-placement-bottom .design-block-image,
.design-slot.composition-split.image-placement-bottom .design-block-image {
  margin-left: calc(-1 * var(--slot-pad-x, 22px));
  margin-right: calc(-1 * var(--slot-pad-x, 22px));
  margin-bottom: calc(-1 * var(--slot-pad-y, 22px));
  width: calc(100% + 2 * var(--slot-pad-x, 22px));
  max-width: none;
  border-radius: 0;
}

/* Composition primitives */
.design-slot.composition-editorial {
  border-left: 3px solid var(--slot-accent);
}
.design-slot.composition-cards {
  border-top: 4px solid var(--slot-accent);
}
.design-slot.composition-timeline,
.design-slot.composition-sequence {
  border-left: 3px solid var(--slot-accent);
}
.design-slot.composition-poster .design-block-heading,
.design-slot.composition-manifesto .design-block-heading {
  font-size: var(--type-display);
  line-height: 1.06;
}
.design-slot.composition-manifesto .design-block-heading {
  max-width: 18ch;
}
.design-slot.composition-grid > .slot-flow,
.design-slot.composition-mosaic > .slot-flow {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: start;
}
.design-slot.composition-grid .design-block-brand,
.design-slot.composition-grid .design-block-eyebrow,
.design-slot.composition-grid .design-block-heading,
.design-slot.composition-grid .design-block-body,
.design-slot.composition-grid .design-block-cta,
.design-slot.composition-mosaic .design-block-brand,
.design-slot.composition-mosaic .design-block-eyebrow,
.design-slot.composition-mosaic .design-block-heading,
.design-slot.composition-mosaic .design-block-body {
  grid-column: 1 / -1;
}
.design-slot.composition-split.image-placement-side > .slot-flow {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  align-items: center;
  gap: 18px;
}
.design-slot.composition-split.image-placement-side .design-block-image {
  grid-row: 1 / span 8;
  height: 100%;
  min-height: 140px;
}

/* Full-bleed top image band for hero / poster / split */
.design-slot.composition-hero.image-placement-top .design-block-image,
.design-slot.composition-poster.image-placement-top .design-block-image,
.design-slot.composition-split.image-placement-top .design-block-image {
  margin-left: calc(-1 * var(--slot-pad-x, 22px));
  margin-right: calc(-1 * var(--slot-pad-x, 22px));
  width: calc(100% + 2 * var(--slot-pad-x, 22px));
  max-width: none;
  border-radius: 0;
}
.design-slot.composition-hero.image-placement-top .design-block-image:first-child,
.design-slot.composition-poster.image-placement-top .design-block-image:first-child,
.design-slot.composition-split.image-placement-top .design-block-image:first-child {
  margin-top: calc(-1 * var(--slot-pad-y, 22px));
}
.design-slot.composition-hero.image-placement-top .photo-frame,
.design-slot.composition-poster.image-placement-top .photo-frame,
.design-slot.composition-split.image-placement-top .photo-frame,
.design-slot.composition-hero.image-placement-top img,
.design-slot.composition-poster.image-placement-top img,
.design-slot.composition-split.image-placement-top img {
  border-radius: 0;
}

/* Full-bleed background image with high-contrast scrim overlay */
.image-placement-background {
  isolation: isolate;
}
.image-placement-background > .slot-bg-image {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  height: 100%;
  max-height: none !important;
  aspect-ratio: auto !important;
  margin: 0 !important;
}
.image-placement-background > .slot-bg-image .photo-frame,
.image-placement-background > .slot-bg-image .photo-frame img {
  border-radius: 0 !important;
}
.image-placement-background::before {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--slot-bg) 82%, transparent) 0%,
    color-mix(in srgb, var(--slot-bg) 56%, transparent) 42%,
    color-mix(in srgb, var(--slot-bg) 92%, transparent) 84%,
    var(--slot-bg) 100%
  );
  pointer-events: none;
}

/* Subtle architectural decorations (never cut awkwardly across text) */
.decoration-geometric::after {
  content: '';
  position: absolute;
  z-index: 1;
  top: 0;
  right: 0;
  width: 44px;
  height: 44px;
  background: var(--slot-accent);
  clip-path: polygon(0 0, 100% 0, 100% 100%);
  opacity: .85;
  pointer-events: none;
}
.decoration-organic::after {
  content: '';
  position: absolute;
  z-index: 1;
  right: -28px;
  bottom: -28px;
  width: 110px;
  height: 110px;
  border-radius: 50%;
  background: var(--slot-accent);
  opacity: .14;
  pointer-events: none;
}
.decoration-linework::after {
  content: '';
  position: absolute;
  z-index: 1;
  left: var(--slot-pad-x, 22px);
  right: var(--slot-pad-x, 22px);
  bottom: 0;
  height: 3px;
  background: var(--slot-accent);
  opacity: .75;
  pointer-events: none;
}
.decoration-editorial {
  border-top: 2px solid var(--slot-accent);
}
.decoration-none::after { content: none; }

/* Blocks */
.design-block { min-width: 0; max-width: 100%; }
.design-block-brand { margin-bottom: 2px; }
.design-block-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--slot-accent);
  font: 800 10px/1.3 var(--font-heading);
  letter-spacing: .12em;
  text-transform: uppercase;
}
.design-block-eyebrow::before {
  content: '';
  display: inline-block;
  width: 14px;
  height: 2px;
  background: var(--slot-accent);
}
.design-block-heading {
  margin: 0;
  color: var(--slot-text);
  font: var(--heading-weight, 700) var(--type-heading)/1.12 var(--font-heading);
  letter-spacing: var(--heading-tracking, -.015em);
  text-wrap: balance;
}
.emphasis-primary .design-block-heading { font-size: var(--type-display); line-height: 1.08; }
.emphasis-quiet .design-block-heading { font-size: var(--type-quiet); }
.design-block-body {
  color: var(--slot-text);
  font: 400 var(--type-body)/1.58 var(--font-body);
  white-space: pre-line;
  opacity: .94;
}
.design-block-preheader {
  color: color-mix(in srgb, var(--slot-text) 72%, transparent);
  font: 500 var(--type-caption)/1.45 var(--font-body);
}
.design-block-closing {
  color: color-mix(in srgb, var(--slot-text) 82%, transparent);
  font: 500 var(--type-caption)/1.5 var(--font-body);
  white-space: pre-line;
}

/* Image block & framing */
.design-block-image {
  width: 100%;
  min-width: 0;
  overflow: hidden;
  aspect-ratio: var(--image-ratio, 16 / 10);
  background: var(--palette-primary);
}
.design-block-image img,
.photo-frame svg {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: var(--image-fit, cover);
  object-position: var(--image-focus, 50% 25%);
}
.photo-frame {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: linear-gradient(135deg, var(--palette-primary), var(--palette-secondary));
}
.photo-credit {
  position: absolute;
  right: 6px;
  bottom: 5px;
  z-index: 3;
  padding: 2px 5px;
  border-radius: 3px;
  background: rgba(15, 23, 42, .68);
  color: #fff;
  font: 500 8.5px/1.2 var(--font-body);
}
.photo-credit a { color: inherit; text-decoration: none; }

.image-shape-square .photo-frame, .image-shape-square img { border-radius: 0; }
.image-shape-soft .photo-frame, .image-shape-soft img { border-radius: 8px; }
.image-shape-circle .design-block-image {
  width: 72%;
  max-width: 220px;
  aspect-ratio: 1 / 1 !important;
  margin-left: auto;
  margin-right: auto;
  background: transparent;
}
.image-shape-circle .photo-frame, .image-shape-circle img { border-radius: 50%; }
.image-shape-circle_dashed .design-block-image {
  width: 72%;
  max-width: 220px;
  aspect-ratio: 1 / 1 !important;
  margin-left: auto;
  margin-right: auto;
  padding: 5px;
  border-radius: 50%;
  border: 2.5px dashed var(--slot-accent);
  background: transparent;
}
.image-shape-circle_dashed .photo-frame, .image-shape-circle_dashed img { border-radius: 50%; }
.image-shape-arch .photo-frame, .image-shape-arch img { border-radius: 50% 50% 6px 6px; }
.image-shape-pill .photo-frame, .image-shape-pill img { border-radius: 999px; }
.image-shape-hexagon .design-block-image {
  width: 76%;
  max-width: 240px;
  aspect-ratio: 1 / 1 !important;
  margin-left: auto;
  margin-right: auto;
  background: transparent;
}
.image-shape-hexagon .photo-frame,
.image-shape-hexagon img {
  clip-path: polygon(50% 0%, 95% 25%, 95% 75%, 50% 100%, 5% 75%, 5% 25%);
  border-radius: 0;
}
.image-shape-cut .photo-frame, .image-shape-cut img {
  clip-path: polygon(0 0, 92% 0, 100% 14%, 100% 100%, 0 100%);
}
.image-ratio-auto .design-block-image { aspect-ratio: 16 / 10; }
.image-ratio-wide .design-block-image { aspect-ratio: 16 / 9; }
.image-ratio-landscape .design-block-image { aspect-ratio: 4 / 3; }
.image-ratio-square .design-block-image { aspect-ratio: 1 / 1; }
.image-ratio-portrait .design-block-image { aspect-ratio: 4 / 5; }
.image-ratio-tall .design-block-image { aspect-ratio: 2 / 3; }

/* Structured key points (adapts cleanly to both dark and light slots) */
.key-points {
  margin: 2px 0;
  padding: 0;
  list-style: none;
  color: var(--slot-text);
  font: 500 var(--type-caption)/1.48 var(--font-body);
}
.key-points.info-plain {
  display: grid;
  gap: 11px;
}
.key-points.info-plain li {
  display: grid;
  grid-template-columns: 32px 1fr;
  gap: 11px;
  align-items: start;
  padding: 2px 0;
}
.kp-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: color-mix(in srgb, var(--slot-accent) 16%, var(--slot-bg));
  color: var(--slot-accent);
  box-shadow: 0 3px 10px rgba(15, 23, 42, .08);
  flex: 0 0 32px;
}
.kp-icon svg {
  width: 16px;
  height: 16px;
  stroke: currentColor;
  fill: none;
  stroke-width: 2.1;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.kp-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.kp-title {
  font: 700 var(--type-caption)/1.28 var(--font-heading);
  color: var(--slot-text);
}
.kp-desc {
  font: 400 calc(var(--type-caption) - 0.5px)/1.45 var(--font-body);
  color: color-mix(in srgb, var(--slot-text) 82%, transparent);
}
.key-points.info-bullets {
  display: grid;
  gap: 7px;
  padding-left: 1.2em;
  list-style: disc;
}
.key-points.info-bullets li::marker { color: var(--slot-accent); }
.key-points.info-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 8px;
}
.key-points.info-tiles li {
  padding: 10px 12px;
  border-radius: var(--surface-radius, 6px);
  background: color-mix(in srgb, var(--slot-text) 6%, transparent);
  border: 1px solid color-mix(in srgb, var(--slot-text) 14%, transparent);
  border-top: 2px solid var(--slot-accent);
}
.key-points.info-timeline {
  display: grid;
  gap: 10px;
  padding-left: 16px;
  border-left: 2px solid var(--slot-accent);
}
.key-points.info-timeline li {
  position: relative;
  padding: 2px 0;
}
.key-points.info-timeline li::before {
  content: '';
  position: absolute;
  left: -21px;
  top: 6px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--slot-accent);
}
.key-points.info-numbered {
  display: grid;
  gap: 9px;
  counter-reset: design-step;
}
.key-points.info-numbered li {
  counter-increment: design-step;
  display: grid;
  grid-template-columns: 26px 1fr;
  align-items: start;
  gap: 8px;
}
.key-points.info-numbered li::before {
  content: counter(design-step, decimal-leading-zero);
  color: var(--slot-accent);
  font: 800 13px/1.4 var(--font-heading);
}
.key-points.info-inline {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}
.key-points.info-inline li {
  padding: 6px 10px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--slot-text) 7%, transparent);
  border: 1px solid color-mix(in srgb, var(--slot-text) 16%, transparent);
}

/* CTA */
.design-block-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  align-self: flex-start;
  max-width: 100%;
  padding: 11px 20px;
  border-radius: var(--surface-radius, 6px);
  color: var(--palette-on_primary);
  background: var(--palette-primary);
  font: 700 var(--type-caption)/1.2 var(--font-heading);
  letter-spacing: .02em;
  text-decoration: none;
}
.align-center .design-block-cta { align-self: center; }
.align-right .design-block-cta { align-self: flex-end; }
.cta-solid .design-block-cta {
  background: var(--palette-accent);
  color: var(--palette-on_accent);
}
.cta-outline .design-block-cta {
  color: var(--slot-text);
  background: transparent;
  border: 2px solid var(--slot-accent);
}
.cta-text .design-block-cta {
  color: var(--slot-accent);
  background: transparent;
  padding: 6px 0;
  border-radius: 0;
  border-bottom: 2px solid var(--slot-accent);
}
.cta-banner .design-block-cta {
  align-self: stretch;
  color: var(--palette-on_accent);
  background: var(--palette-accent);
  text-align: center;
}

/* =========================================================
   FORMAT 1: EMAIL (Single-column, clean reading flow)
   ========================================================= */
.email-canvas {
  width: min(100%, 640px);
  margin: 0 auto;
}
.email-card {
  overflow: hidden;
  border-radius: 12px;
  background: var(--palette-surface);
  border: 1px solid var(--palette-border);
  box-shadow: 0 8px 30px rgba(15, 23, 42, .06);
}
.email-card .design-slot {
  border-radius: 0;
  box-shadow: none;
}
.email-card .design-slot + .design-slot {
  margin-top: 0;
}
.email-card .design-slot[data-slot="closing"] {
  border-top: 1px solid var(--palette-border);
  padding-top: 16px;
  padding-bottom: 20px;
}
.email-card .design-block-image {
  min-height: 170px;
  max-height: 260px;
}

/* =========================================================
   FORMAT 2: BROCHURE (A4 Landscape 297x210mm, 3 panels/side)
   ========================================================= */
.brochure-preview {
  display: grid;
  gap: 20px;
  width: max-content;
  max-width: 100%;
  margin: 0 auto;
}
.brochure-spread {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  width: 297mm;
  height: 210mm;
  overflow: hidden;
  background: var(--palette-surface);
  box-shadow: 0 12px 36px rgba(15, 23, 42, .12);
  page-break-after: always;
}
.brochure-panel {
  position: relative;
  min-width: 0;
  height: 210mm;
  padding: 0;
  overflow: hidden;
  border-right: 1px dashed color-mix(in srgb, var(--palette-border) 75%, transparent);
  color: var(--slot-text);
  background: var(--slot-bg);
}
.brochure-panel:last-child { border-right: 0; }
.brochure-panel .design-slot {
  height: 100%;
  min-height: 100%;
  --slot-pad-y: 12mm;
  --slot-pad-x: 9.5mm;
}
.brochure-panel .design-slot > .slot-flow {
  min-height: 100%;
}
.brochure-panel .design-block-heading {
  font-size: clamp(18px, 2vw, 24px);
}
.brochure-panel .emphasis-primary .design-block-heading {
  font-size: clamp(22px, 2.5vw, 28px);
}
.brochure-panel .design-block-body {
  font-size: 11px;
  line-height: 1.55;
}
.brochure-panel .key-points {
  font-size: 10.5px;
}
.brochure-panel .design-block-image {
  min-height: 54mm;
  max-height: 82mm;
}
.brochure-panel .composition-split.image-placement-side > .slot-flow {
  display: flex;
  flex-direction: column;
}

/* =========================================================
   FORMAT 3: LEAFLET (A5 Portrait 148x210mm, 2 sides)
   ========================================================= */
.leaflet-preview {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  width: max-content;
  max-width: 100%;
  margin: 0 auto;
}
.leaflet-page {
  position: relative;
  width: 148mm;
  height: 210mm;
  padding: 0;
  overflow: hidden;
  color: var(--slot-text);
  background: var(--slot-bg);
  box-shadow: 0 12px 36px rgba(15, 23, 42, .12);
  page-break-after: always;
}
.leaflet-page .design-slot {
  height: 100%;
  min-height: 100%;
  --slot-pad-y: 13mm;
  --slot-pad-x: 12mm;
}
.leaflet-page .design-slot > .slot-flow {
  min-height: 100%;
}
.leaflet-page .design-block-image {
  min-height: 68mm;
  max-height: 98mm;
}
.leaflet-page .design-block-heading {
  font-size: clamp(22px, 2.8vw, 30px);
}
.leaflet-page .emphasis-primary .design-block-heading {
  font-size: clamp(26px, 3.4vw, 36px);
}
.leaflet-page .design-block-body {
  font-size: 12.5px;
  line-height: 1.58;
}
.leaflet-page .key-points {
  font-size: 12px;
}

/* Responsive screen preview */
@media (max-width: 860px) {
  .preview-shell { padding: 12px; }
  .brochure-preview, .leaflet-preview { width: 100%; display: block; }
  .brochure-spread { width: 100%; height: auto; }
  .brochure-panel { height: auto; min-height: 420px; }
  .leaflet-page { width: 100%; height: auto; min-height: 640px; margin-bottom: 16px; }
  .composition-split.image-placement-side > .slot-flow { grid-template-columns: minmax(0, 1fr); }
  .composition-split.image-placement-side .design-block-image { grid-row: auto; }
}

/* Print & Gotenberg PDF export */
@media print {
  .preview-shell { min-height: 0; padding: 0; background: var(--palette-surface); }
  .preview-toolbar { display: none !important; }
  .email-canvas { width: auto; max-width: none; margin: 0; padding: 0; }
  .email-card { border: 0; border-radius: 0; box-shadow: none; }
  .brochure-preview, .leaflet-preview { display: block; width: auto; max-width: none; margin: 0; }
  .brochure-spread, .leaflet-page {
    box-shadow: none;
    margin: 0;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .brochure-panel { border-right: 0; }
  .brochure-spread, .leaflet-page { page-break-after: always; }
  .photo-credit { font-size: 7.5px; }
}
"""


def _text(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(str(item) for item in value)
    return "" if value is None else str(value)


def _clean_eyebrow(value: Any) -> str:
    text = _text(value).strip()
    if not text:
        return ""
    normalized = re.sub(r"[^a-z0-9]+", "", text.lower())
    if normalized in INTERNAL_SLOT_LABELS:
        return ""
    return text


def _brand() -> str:
    return (
        '<div class="brand"><span class="brand-mark">G</span>'
        '<span class="brand-name">GIA ĐỊNH<br>UNIVERSITY</span></div>'
    )


def _image_markup(
    image: DesignImage | None,
    class_name: str,
    *,
    motif: str,
    slot: str = "default",
) -> str:
    if image is None:
        variant = sum(ord(ch) for ch in slot) % 4
        uid = re.sub(r"[^a-z0-9]", "", slot.lower()) or "s"
        if variant == 0:
            shapes = (
                f'<circle cx="585" cy="95" r="150" fill="var(--palette-accent)" opacity=".22"/>'
                f'<circle cx="585" cy="95" r="95" fill="var(--palette-accent)" opacity=".34"/>'
                f'<path d="M0 320 L260 190 L510 340 L720 230 L720 420 L0 420 Z" fill="var(--palette-surface)" opacity=".12"/>'
                f'<path d="M0 365 L320 260 L720 350 L720 420 L0 420 Z" fill="var(--palette-accent)" opacity=".75"/>'
            )
        elif variant == 1:
            shapes = (
                f'<polygon points="0,0 440,0 260,420 0,420" fill="var(--palette-surface)" opacity=".08"/>'
                f'<polygon points="480,0 720,0 720,260" fill="var(--palette-accent)" opacity=".72"/>'
                f'<rect x="52" y="290" width="220" height="14" rx="7" fill="var(--palette-accent)" opacity=".85"/>'
                f'<rect x="52" y="320" width="140" height="10" rx="5" fill="var(--palette-surface)" opacity=".45"/>'
            )
        elif variant == 2:
            shapes = (
                f'<circle cx="140" cy="340" r="180" fill="none" stroke="var(--palette-accent)" stroke-width="24" opacity=".28"/>'
                f'<circle cx="140" cy="340" r="110" fill="none" stroke="var(--palette-surface)" stroke-width="6" opacity=".25"/>'
                f'<path d="M410 420 L570 110 L720 420 Z" fill="var(--palette-accent)" opacity=".65"/>'
                f'<circle cx="570" cy="110" r="32" fill="var(--palette-surface)" opacity=".3"/>'
            )
        else:
            shapes = (
                f'<path d="M0 240 Q180 140 360 240 T720 220 L720 420 L0 420 Z" fill="var(--palette-surface)" opacity=".14"/>'
                f'<path d="M0 310 Q220 230 440 310 T720 290 L720 420 L0 420 Z" fill="var(--palette-accent)" opacity=".78"/>'
                f'<rect x="520" y="54" width="130" height="130" rx="24" transform="rotate(15 585 119)" '
                f'fill="none" stroke="var(--palette-surface)" stroke-width="6" opacity=".28"/>'
            )
        return (
            f'<div class="photo-frame {class_name} vector-fallback motif-{escape(motif)}" role="img" '
            'aria-label="Minh họa đồ họa hình học">'
            '<svg viewBox="0 0 720 420" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<defs>'
            f'<linearGradient id="gduBg-{uid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0%" stop-color="var(--palette-primary)"/>'
            '<stop offset="100%" stop-color="var(--palette-secondary)"/>'
            '</linearGradient>'
            f'<pattern id="gduDots-{uid}" width="24" height="24" patternUnits="userSpaceOnUse">'
            '<circle cx="4" cy="4" r="1.5" fill="var(--palette-surface)" fill-opacity=".2"/>'
            '</pattern>'
            '</defs>'
            f'<rect width="720" height="420" fill="url(#gduBg-{uid})"/>'
            f'<rect width="720" height="420" fill="url(#gduDots-{uid})"/>'
            f'{shapes}</svg></div>'
        )
    src = escape(image.url, quote=True)
    photographer = escape(image.photographer)
    photographer_url = escape(image.photographer_url, quote=True)
    photo_url = escape(image.photo_url, quote=True)
    return (
        f'<div class="photo-frame {class_name}"><img src="{src}" alt="Ảnh minh họa giáo dục">'
        f'<small class="photo-credit">Ảnh minh họa: <a href="{photographer_url}">{photographer}</a> · '
        f'<a href="{photo_url}">Unsplash</a></small></div>'
    )


ICON_CALENDAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
ICON_PIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>'
ICON_PHONE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/></svg>'
ICON_CAP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 10L12 5 2 10l10 5 10-5z"/><path d="M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/></svg>'
ICON_GIFT = '<svg viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 12 20 22 4 22 4 12"/><rect x="2" y="7" width="20" height="5"/><line x1="12" y1="22" x2="12" y2="7"/><path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"/><path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"/></svg>'
ICON_USERS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
ICON_WORKSHOP = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>'
ICON_SPARK = '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'


def _icon_for_point(text: str) -> str:
    lowered = text.lower()
    if any(k in lowered for k in ("thời gian", "ngày", "giờ", "lịch", "08:", "09:", "10:", "13:", "14:")):
        return ICON_CALENDAR
    if any(k in lowered for k in ("địa điểm", "cơ sở", "sân trường", "hội trường", "phòng", "địa chỉ")):
        return ICON_PIN
    if any(k in lowered for k in ("hotline", "điện thoại", "liên hệ", "email", "website", "zalo")):
        return ICON_PHONE
    if any(k in lowered for k in ("học bổng", "miễn phí", "quà", "quyền lợi", "ưu đãi", "chứng nhận")):
        return ICON_GIFT
    if any(k in lowered for k in ("ngành", "đào tạo", "chương trình", "học tập", "giảng viên", "tuyển sinh")):
        return ICON_CAP
    if any(k in lowered for k in ("học sinh", "sinh viên", "phụ huynh", "đối tượng", "dành cho")):
        return ICON_USERS
    if any(k in lowered for k in ("workshop", "studio", "thực hành", "trải nghiệm", "hoạt động", "tham quan")):
        return ICON_WORKSHOP
    return ICON_SPARK


def _slot_backdrop_svg(background_style: str, slot: str) -> str:
    if background_style in {"solid", "bento_modular"}:
        return ""
    uid = re.sub(r"[^a-z0-9]", "", slot.lower()) or "s"
    if background_style == "wave_bottom":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><linearGradient id="wb-{uid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0%" stop-color="var(--palette-primary)"/>'
            '<stop offset="100%" stop-color="var(--palette-accent)"/>'
            '</linearGradient></defs>'
            '<path d="M365,0 L560,0 L560,135 C485,120 425,70 365,0 Z" fill="var(--slot-accent)" opacity=".22"/>'
            '<path d="M0,585 C155,530 315,645 475,570 C515,552 542,555 560,565 L560,794 L0,794 Z" '
            'fill="var(--slot-accent)" opacity=".24"/>'
            '<path d="M0,635 C180,585 355,695 560,605 L560,794 L0,794 Z" '
            f'fill="url(#wb-{uid})" opacity=".86"/>'
            '</svg>'
        )
    if background_style == "wave_top":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><linearGradient id="wt-{uid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0%" stop-color="var(--palette-primary)"/>'
            '<stop offset="100%" stop-color="var(--palette-secondary)"/>'
            '</linearGradient></defs>'
            '<path d="M0,0 L560,0 L560,170 C425,235 285,110 145,180 C65,215 25,195 0,175 Z" '
            'fill="var(--slot-accent)" opacity=".24"/>'
            '<path d="M0,0 L560,0 L560,128 C410,190 270,82 125,145 C55,175 20,160 0,140 Z" '
            f'fill="url(#wt-{uid})" opacity=".18"/>'
            '<path d="M0,715 C185,670 365,755 560,690 L560,794 L0,794 Z" fill="var(--slot-accent)" opacity=".22"/>'
            '</svg>'
        )
    if background_style == "split_top_bottom":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<path d="M0,540 L560,475 L560,794 L0,794 Z" fill="var(--slot-accent)" opacity=".16"/>'
            '<path d="M0,625 L560,575 L560,794 L0,794 Z" fill="var(--palette-primary)" opacity=".14"/>'
            '</svg>'
        )
    if background_style == "framed_band":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<circle cx="515" cy="735" r="78" fill="var(--slot-accent)" opacity=".22"/>'
            '<circle cx="45" cy="65" r="46" fill="var(--slot-accent)" opacity=".14"/>'
            '</svg>'
        )
    if background_style == "diagonal_prism":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<polygon points="360,0 560,0 560,210" fill="var(--slot-accent)" opacity=".24"/>'
            '<polygon points="440,0 560,0 560,130" fill="var(--palette-primary)" opacity=".22"/>'
            '<polygon points="0,610 560,520 560,794 0,794" fill="var(--palette-secondary)" opacity=".14"/>'
            '<polygon points="0,695 360,635 190,794 0,794" fill="var(--slot-accent)" opacity=".32"/>'
            '</svg>'
        )
    if background_style == "ribbon_header":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<rect x="0" y="0" width="560" height="16" fill="var(--palette-primary)"/>'
            '<polygon points="0,16 260,16 232,42 0,42" fill="var(--slot-accent)" opacity=".85"/>'
            '<polygon points="330,746 560,746 560,794 300,794" fill="var(--palette-primary)" opacity=".16"/>'
            '<rect x="0" y="782" width="560" height="12" fill="var(--slot-accent)"/>'
            '</svg>'
        )
    if background_style == "editorial_gradient":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><linearGradient id="eg-{uid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0%" stop-color="var(--palette-accent)" stop-opacity=".14"/>'
            '<stop offset="55%" stop-color="var(--slot-bg)" stop-opacity="0"/>'
            '<stop offset="100%" stop-color="var(--palette-primary)" stop-opacity=".12"/>'
            '</linearGradient></defs>'
            f'<rect width="560" height="794" fill="url(#eg-{uid})"/>'
            '<line x1="36" y1="744" x2="524" y2="744" stroke="var(--slot-accent)" stroke-width="2" opacity=".55"/>'
            '</svg>'
        )
    if background_style == "tech_grid":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><pattern id="tg-{uid}" width="28" height="28" patternUnits="userSpaceOnUse">'
            '<path d="M28 0H0V28" fill="none" stroke="var(--slot-text)" stroke-opacity=".07" stroke-width="1"/>'
            '</pattern></defs>'
            f'<rect width="560" height="794" fill="url(#tg-{uid})"/>'
            '<rect x="445" y="0" width="115" height="8" fill="var(--slot-accent)"/>'
            '<polygon points="0,710 140,710 175,794 0,794" fill="var(--slot-accent)" opacity=".22"/>'
            '</svg>'
        )
    if background_style == "swiss_grid":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<line x1="186" y1="0" x2="186" y2="794" stroke="var(--slot-text)" stroke-opacity=".08" stroke-width="1"/>'
            '<line x1="373" y1="0" x2="373" y2="794" stroke="var(--slot-text)" stroke-opacity=".08" stroke-width="1"/>'
            '<line x1="0" y1="264" x2="560" y2="264" stroke="var(--slot-text)" stroke-opacity=".08" stroke-width="1"/>'
            '<line x1="0" y1="528" x2="560" y2="528" stroke="var(--slot-text)" stroke-opacity=".08" stroke-width="1"/>'
            '<rect x="476" y="0" width="84" height="84" fill="var(--slot-accent)" opacity=".26"/>'
            '<rect x="0" y="758" width="186" height="36" fill="var(--palette-primary)" opacity=".18"/>'
            '</svg>'
        )
    if background_style == "neo_pop":
        return (
            '<svg class="slot-backdrop-svg" viewBox="0 0 560 794" preserveAspectRatio="none" aria-hidden="true">'
            '<circle cx="510" cy="70" r="34" fill="var(--slot-accent)" opacity=".35"/>'
            '<rect x="24" y="728" width="96" height="22" rx="11" fill="var(--slot-accent)" opacity=".32"/>'
            '</svg>'
        )
    return ""


def _resolve_spread_style(plan: DesignPlan) -> str:
    if plan.spread_style != "auto":
        return plan.spread_style
    styles = {s.background_style for s in plan.slot_designs}
    if styles & {"tech_grid", "swiss_grid"}:
        return "tech_grid"
    if styles & {"diagonal_prism", "split_top_bottom"}:
        return "diagonal_ribbon"
    if styles & {"ribbon_header", "framed_band", "bento_modular"}:
        return "horizontal_band"
    if styles & {"neo_pop"}:
        return "playful_circle"
    if styles & {"editorial_gradient"}:
        return "editorial_clean"
    return "organic_wave"


def _spread_master_svg(spread_style: str, spread_id: str) -> str:
    if spread_style == "organic_wave":
        return (
            '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><linearGradient id="sm-{spread_id}" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0%" stop-color="var(--palette-primary)"/>'
            '<stop offset="55%" stop-color="var(--palette-secondary)"/>'
            '<stop offset="100%" stop-color="var(--palette-accent)"/>'
            '</linearGradient></defs>'
            '<path d="M0,695 C195,645 360,745 560,695 C740,645 915,735 1122,675 L1122,794 L0,794 Z" '
            'fill="var(--palette-accent)" opacity=".20"/>'
            '<path d="M0,728 C215,685 390,765 600,722 C780,685 945,752 1122,712 L1122,794 L0,794 Z" '
            f'fill="url(#sm-{spread_id})" opacity=".72"/>'
            '</svg>'
        )
    if spread_style == "diagonal_ribbon":
        return (
            '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
            '<polygon points="0,0 120,0 0,120" fill="var(--palette-accent)" opacity=".28"/>'
            '<polygon points="340,0 410,0 780,370 710,370" fill="var(--palette-accent)" opacity=".14"/>'
            '<polygon points="0,748 1122,688 1122,794 0,794" fill="var(--palette-primary)" opacity=".12"/>'
            '<polygon points="748,742 1122,682 1122,716 748,776" fill="var(--palette-accent)" opacity=".55"/>'
            '</svg>'
        )
    if spread_style == "horizontal_band":
        return (
            '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
            '<rect x="0" y="0" width="1122" height="10" fill="var(--palette-primary)"/>'
            '<rect x="0" y="772" width="1122" height="22" fill="var(--palette-accent)" opacity=".85"/>'
            '<rect x="374" y="772" width="374" height="22" fill="var(--palette-primary)" opacity=".75"/>'
            '</svg>'
        )
    if spread_style == "playful_circle":
        return (
            '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
            '<circle cx="374" cy="40" r="64" fill="var(--palette-accent)" opacity=".26"/>'
            '<circle cx="748" cy="410" r="32" fill="var(--palette-accent)" opacity=".78"/>'
            '<circle cx="1085" cy="740" r="68" fill="var(--palette-accent)" opacity=".32"/>'
            '</svg>'
        )
    if spread_style == "tech_grid":
        return (
            '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
            '<rect x="0" y="0" width="1122" height="5" fill="var(--palette-accent)" opacity=".85"/>'
            '<polygon points="0,762 210,762 232,794 0,794" fill="var(--palette-accent)" opacity=".7"/>'
            '<rect x="242" y="786" width="880" height="8" fill="var(--palette-primary)" opacity=".45"/>'
            '</svg>'
        )
    return (
        '<svg class="spread-master-svg" viewBox="0 0 1122 794" preserveAspectRatio="none" aria-hidden="true">'
        '<line x1="28" y1="766" x2="1094" y2="766" stroke="var(--palette-accent)" stroke-width="2" opacity=".5"/>'
        '</svg>'
    )


def _format_plain_point(point: str) -> str:
    if ":" in point:
        head, tail = point.split(":", 1)
        if 1 <= len(head.strip()) <= 42 and tail.strip():
            return (
                f'<span class="kp-text"><span class="kp-title">{escape(head.strip())}</span>'
                f'<span class="kp-desc">{escape(tail.strip())}</span></span>'
            )
    return f'<span class="kp-text"><span class="kp-desc">{escape(point)}</span></span>'


def _key_points(
    points: Any,
    class_name: str = "key-points",
    information_style: str = "plain",
) -> str:
    if not isinstance(points, list):
        return ""
    items = [str(point).strip() for point in points if str(point).strip()]
    if not items:
        return ""
    if information_style == "plain":
        rendered_items = "".join(
            f'<li><span class="kp-icon">{_icon_for_point(point)}</span>{_format_plain_point(point)}</li>'
            for point in items
        )
    else:
        rendered_items = "".join(f"<li>{escape(point)}</li>" for point in items)
    return f'<ul class="{class_name} info-{escape(information_style)}">{rendered_items}</ul>'


def _slot_color_style(design: SlotDesign) -> str:
    return (
        f"--slot-bg:var(--palette-{escape(design.background_token)});"
        f"--slot-text:var(--palette-{escape(design.text_token)});"
        f"--slot-accent:var(--palette-{escape(design.accent_token)});"
    )


def _slot_data(format: str, content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if format == "email":
        subjects = content.get("subject_options", [])
        subject = subjects[0] if isinstance(subjects, list) and subjects else ""
        return {
            "email_header": {"brand": True, "eyebrow": subject},
            "email_body": {
                "preheader": content.get("preheader"),
                "heading": content.get("heading"),
                "body": content.get("body"),
            },
            "key_points": {"key_points": content.get("key_points", [])},
            "cta": {"cta": content.get("cta_label")},
            "closing": {"closing": content.get("closing")},
        }
    if format == "brochure":
        return {
            section.get("slot", ""): {
                "heading": section.get("heading"),
                "body": section.get("body"),
                "key_points": section.get("key_points", []),
                "brand": section.get("brand", False),
                "eyebrow": _clean_eyebrow(section.get("eyebrow")),
                "cta": section.get("cta_label"),
            }
            for section in content.get("sections", [])
            if isinstance(section, dict)
        }
    if format == "leaflet":
        result = {}
        for slot in ("front", "back"):
            panel = content.get(slot, {})
            if isinstance(panel, dict):
                result[slot] = {
                    "heading": panel.get("heading"),
                    "body": panel.get("body"),
                    "key_points": panel.get("key_points", []),
                    "brand": True,
                    "eyebrow": _clean_eyebrow(panel.get("eyebrow")),
                    "cta": content.get("cta_label") if slot == "front" else None,
                }
        return result
    raise ValueError(f"Unsupported design format: {format}")


def _render_slot(
    data: dict[str, Any],
    design: SlotDesign,
    image: DesignImage | None,
    *,
    use_image: bool,
    visual_motif: str,
) -> str:
    eyebrow_text = _clean_eyebrow(data.get("eyebrow"))
    available = {
        "brand": bool(data.get("brand")) or "brand" in design.block_order,
        "image": use_image and design.image_placement != "none",
        "eyebrow": bool(eyebrow_text),
        "preheader": bool(_text(data.get("preheader")).strip()),
        "heading": bool(_text(data.get("heading")).strip()),
        "body": bool(_text(data.get("body")).strip()),
        "key_points": bool(data.get("key_points")),
        "cta": bool(_text(data.get("cta")).strip()),
        "closing": bool(_text(data.get("closing")).strip()),
    }
    order = [block for block in design.block_order if available.get(block, False)]
    # Preserve all supplied copy even if a model omits its block from the plan.
    # Brand marks are an anchor, so never append a missing mark after the copy.
    if available.get("brand") and "brand" not in order:
        order.insert(0, "brand")
    for block in ("brand", "eyebrow", "preheader", "heading", "body", "key_points", "cta", "closing"):
        if available.get(block) and block not in order:
            order.append(block)
    if available["image"] and "image" not in order:
        if design.image_placement == "top":
            order.insert(0, "image")
        elif design.image_placement == "bottom":
            order.append("image")
        elif design.image_placement == "center":
            insert_at = order.index("heading") + 1 if "heading" in order else 1
            order.insert(insert_at, "image")
        else:
            order.insert(1, "image")

    background_image_html = ""
    if available["image"] and design.image_placement == "background":
        background_image_html = (
            '<div class="design-block design-block-image slot-bg-image">'
            f'{_image_markup(image, "slot-image", motif=visual_motif, slot=design.slot)}</div>'
        )
        order = [block for block in order if block != "image"]

    pieces = []
    for block in order:
        if block == "brand":
            pieces.append(f'<div class="design-block design-block-brand">{_brand()}</div>')
        elif block == "image":
            pieces.append(
                '<div class="design-block design-block-image">'
                f'{_image_markup(image, "slot-image", motif=visual_motif, slot=design.slot)}</div>'
            )
        elif block == "eyebrow":
            pieces.append(f'<div class="design-block design-block-eyebrow">{escape(eyebrow_text)}</div>')
        elif block == "preheader":
            pieces.append(
                f'<div class="design-block design-block-preheader">{escape(_text(data.get("preheader")))}</div>'
            )
        elif block == "heading":
            pieces.append(
                f'<h2 class="design-block design-block-heading">{escape(_text(data.get("heading")))}</h2>'
            )
        elif block == "body":
            pieces.append(
                f'<div class="design-block design-block-body">{escape(_text(data.get("body")))}</div>'
            )
        elif block == "key_points":
            pieces.append(
                _key_points(
                    data.get("key_points"),
                    "design-block design-block-key-points key-points",
                    information_style=design.information_style,
                )
            )
        elif block == "cta":
            pieces.append(
                f'<div class="design-block design-block-cta">{escape(_text(data.get("cta")))}</div>'
            )
        elif block == "closing":
            pieces.append(
                f'<div class="design-block design-block-closing">{escape(_text(data.get("closing")))}</div>'
            )

    focus_y = 25 if (design.image_focus_x == 50 and design.image_focus_y == 50) else design.image_focus_y
    classes = " ".join(
        (
            "design-slot",
            f"composition-{design.composition}",
            f"density-{design.density}",
            f"emphasis-{design.emphasis}",
            f"image-placement-{design.image_placement}",
            f"align-{design.alignment}",
            f"valign-{design.vertical_alignment}",
            f"width-{design.content_width}",
            f"info-{design.information_style}",
            f"cta-{design.cta_style}",
            f"surface-{design.surface_style}",
            f"bg-{design.background_style}",
            f"decoration-{design.decoration}",
            f"image-ratio-{design.image_ratio}",
            f"image-shape-{design.image_shape}",
        )
    )
    backdrop_svg = _slot_backdrop_svg(design.background_style, design.slot)
    return (
        f'<section class="{classes}" data-slot="{escape(design.slot, quote=True)}" '
        f'style="{_slot_color_style(design)}'
        f"--image-focus:{design.image_focus_x}% {focus_y}%;"
        f'--image-fit:{design.image_fit};">'
        f'{backdrop_svg}{background_image_html}<div class="slot-flow">{"".join(pieces)}</div></section>'
    )


def _render_content(
    format: str,
    content: dict[str, Any],
    plan: DesignPlan,
    images: dict[str, DesignImage],
) -> str:
    slot_data = _slot_data(format, content)
    designs = {slot_design.slot: slot_design for slot_design in plan.slot_designs}
    rendered = []
    image_slots = {item.slot for item in plan.image_queries}
    for slot in plan.slot_order:
        data = slot_data.get(slot, {})
        design = designs[slot]
        wants_image = design.image_placement != "none" or "image" in design.block_order
        use_image = wants_image and slot in image_slots
        body = _render_slot(
            data,
            design,
            images.get(slot),
            use_image=use_image,
            visual_motif=plan.visual_motif,
        )
        if format == "brochure":
            rendered.append(
                f'<article class="brochure-panel" data-slot="{escape(slot, quote=True)}" '
                f'style="{_slot_color_style(design)}">{body}</article>'
            )
        elif format == "leaflet":
            rendered.append(
                f'<article class="leaflet-page" data-slot="{escape(slot, quote=True)}" '
                f'style="{_slot_color_style(design)}">{body}</article>'
            )
        else:
            rendered.append(body)

    if format == "email":
        return f'<main class="email-canvas"><article class="email-card">{"".join(rendered)}</article></main>'
    if format == "brochure":
        spread_style = _resolve_spread_style(plan)
        return (
            '<main class="brochure-preview">'
            f'<section class="brochure-spread spread-style-{escape(spread_style)}" aria-label="Mặt ngoài">'
            f'{"".join(rendered[:3])}{_spread_master_svg(spread_style, "out")}</section>'
            f'<section class="brochure-spread spread-style-{escape(spread_style)}" aria-label="Mặt trong">'
            f'{"".join(rendered[3:6])}{_spread_master_svg(spread_style, "in")}</section>'
            "</main>"
        )
    return f'<main class="leaflet-preview">{"".join(rendered)}</main>'


def render_design(
    format: str,
    content: dict[str, Any],
    plan: DesignPlan,
    *,
    image: dict[str, DesignImage] | None = None,
    design_id: str,
    preview_token: str,
) -> str:
    palette = plan.palette.tokens
    page_sizes = {"email": "A4 portrait", "brochure": "A4 landscape", "leaflet": "A5 portrait"}
    if format not in page_sizes:
        raise ValueError(f"Unsupported design format: {format}")
    page_size = page_sizes[format]
    body = _render_content(format, content, plan, image or {})
    token_css = "".join(
        f"--palette-{name}:{value};" for name, value in palette.items()
    )
    typography = plan.typography
    typography_classes = " ".join(
        (
            f"type-scale-{typography.scale}",
            f"heading-weight-{typography.heading_weight}",
            f"letter-style-{typography.letter_style}",
            f"font-heading-{typography.heading_family}",
            f"font-body-{typography.body_family}",
        )
    )
    shell_classes = " ".join(
        (
            "preview-shell",
            f"format-{format}",
            f"motif-{plan.visual_motif}",
            f"spacing-{plan.spacing}",
            f"shape-{plan.shape_language}",
            f"decorative-language-{plan.decorative_language}",
            typography_classes,
        )
    )

    preview_path = f"/v1/designs/{escape(design_id)}/preview?token={escape(preview_token)}"
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GDU {escape(format.title())} Preview</title><style>{FONT_IMPORT_CSS}
@page {{ size: {page_size}; margin: 0; }}
:root{{{token_css}
--primary:var(--palette-primary);--accent:var(--palette-accent);--page-bg:var(--palette-background);}}
{BASE_CSS}
body {{ background: var(--page-bg); }}
</style></head><body>
<main class="{shell_classes}">
<nav class="preview-toolbar"><button onclick="window.print()">In / Lưu PDF</button>
<a href="{preview_path}" target="_blank" rel="noopener">Mở preview riêng</a>
<span class="hint">Bản nháp thiết kế giáo dục · {escape(plan.theme_variant)}</span></nav>
{body}
</main></body></html>"""
