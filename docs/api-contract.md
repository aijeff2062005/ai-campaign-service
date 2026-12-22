# API contract

Content generation endpoints accept campaign context from the CRM backend. Do not send recipient lists or unnecessary personal data. The service returns drafts; users must review before approval and campaign use.

Optional authentication header when `SERVICE_API_KEY` is set:

```http
X-Service-Key: <service-to-service-secret>
```

Shared content request fields:

```json
{
  "purpose": "Open Day",
  "audience": "Học sinh lớp 12",
  "tone": "Gần gũi",
  "industry": "Công nghệ thông tin",
  "emphasis": "Học thử cùng giảng viên",
  "facts": {
    "Ngày": "17/01/2027",
    "Giờ": "08:00 đến 16:00",
    "Địa điểm": "Sân trường, cơ sở chính"
  },
  "prohibited_terms": [],
  "template_slots": [],
  "language": "vi"
}
```

## Content generation

### Email

`POST /v1/email-content/generate`

Returns `content_id`, `subject_options` (exactly two), `preheader`, `heading`, `body`, `key_points`, `cta_label`, `closing`, `warnings`, and `provider`.

### Brochure

`POST /v1/brochure-content/generate`

Returns `content_id`, `sections` (each with `slot`, `heading`, and `body`), `warnings`, and `provider`. When `template_slots` is omitted, standard tri-fold slots are `cover`, `inside_flap`, `inside_left`, `inside_center`, `inside_right`, and `back`.

### Leaflet

`POST /v1/leaflet-content/generate`

Returns `content_id`, `front` and `back` panels (each with `slot`, `heading`, and `body`), `warnings`, and `provider`. If custom field identifiers are used, send front and back identifiers in `template_slots` in that order.

The service stores the exact validated response snapshot with `content_id` in SQLite.

## Design generation

The matching design request body is:

```json
{
  "content_id": "copy-the-content-id-from-the-content-response",
  "design_notes": "Tươi sáng, phù hợp học sinh lớp 12"
}
```

Use `POST /v1/email-design/generate`, `POST /v1/brochure-design/generate`, or `POST /v1/leaflet-design/generate` matching the source content format. The result includes `design_id`, `content_id`, `format`, `layout_variant`, `theme_variant`, `visual_motif`, `design_summary`, `preview_url`, `warnings`, and `provider`.

The design agent gets the saved content and education-design knowledge. It returns a validated plan for each required slot, including component order, composition, density, emphasis, selected image placements, and color-token roles. It can create campaign-fit palettes with arbitrary valid hex colors; palettes are not selected from a fixed theme list. The renderer validates text/background contrast and safely substitutes readable token pairs when a proposed pair fails. All slots use the same shared palette so color can vary by role without losing campaign-level consistency. If `UNSPLASH_ACCESS_KEY` is configured, the service can search up to four selected slots concurrently and uses returned hotlinked images with visible photographer/source credit; otherwise it renders an original inline vector illustration in each selected image area. Search results are visual decoration and never a source of campaign facts. The renderer safely escapes source copy and saves an HTML snapshot. Until approved logo files are supplied, the preview uses a text/monogram placeholder.

## Preview and PDF

- `GET /v1/designs/{design_id}/preview?token=...` returns `text/html`. The `preview_url` from design generation includes the required random read-only token. Treat it as a shareable secret.
- `GET /v1/designs/{design_id}/html` returns the raw saved `text/html` (table-based inline CSS for emails). Requires `X-Service-Key` when configured.
- `GET /v1/designs/{design_id}/pdf` returns a PDF for brochure and leaflet designs, rendered by Gotenberg. This endpoint requires `X-Service-Key` if service auth is enabled.
- Swagger opens an embedded preview panel after the design-generation call; its response also includes the URL for a separate tab.

## Additional Campaign AI endpoints

- `POST /v1/article-content/generate`: Generates channel-specific drafts for `fb`, `ig`, `tt`, `yt`, `zalo`, `li`, warning if channel character limits are exceeded.
- `POST /v1/poster-content/generate`: Generates headline, subheadline, bullet points, CTA, and visual direction for a given poster `size`.
- `POST /v1/video-content/generate`: Generates a structured video script with timed `scenes`, `hook`, `cta`, `caption`, and `hashtags`.
- `POST /v1/content/audit`: Audits arbitrary text against `prohibited_terms` (Unicode word boundaries) and numeric `facts`.
- `POST /v1/sentiment/analyze`: Classifies lead feedback into `pos`, `neu`, or `neg` with confidence, keywords, and explanation.
- `POST /v1/comments/suggest-reply`: Suggests replies to social comments with `intent`, `should_create_lead`, and fact/term auditing.

All content responses also include `unverified_numbers`, and design responses include `contains_ai_media` to support AI-media disclosure compliance.

## Storage

SQLite records content and design snapshots at `ARTIFACT_DB_PATH`. Docker Compose mounts a named volume at `/data`. This is for a single service instance. For multiple replicas, use the CRM's shared database or another shared database service.

## Validation and errors

The `prohibited_terms` list is optional. Prompts instruct the model not to use those terms and the content service adds a warning if it detects one. The CRM should still perform its own validation before approval.

Design IDs of the wrong format return 422; unknown content/design IDs return 404; LLM provider errors return 502/503/504; PDF renderer errors return 502/503/504.
