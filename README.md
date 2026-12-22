# GDU AI Campaign Service

API that drafts campaign copy and education-focused visual design drafts for email, tri-fold brochure, A5 two-sided leaflet, social articles, posters, and video scripts, plus content auditing, lead sentiment analysis, and comment reply suggestions. It does not approve content, manage recipients, or send email. The existing email gateway remains responsible for delivery.

## Architecture

Content and design requests use the company LiteLLM/LLM Gate over its OpenAI-compatible `POST /chat/completions` API. Content output is stored under a UUID `content_id`; the design endpoint loads that exact content and asks the design agent for a validated per-slot composition plan, an open campaign-specific color palette, and selected image-search queries. The plan chooses block order, composition, density, image placement, emphasis, and palette roles from reusable renderer components. The palette is not restricted to preset themes; hex colors are validated and text/background contrast is checked before rendering. With `UNSPLASH_ACCESS_KEY` configured, the service can search several selected slots in parallel and preserves photographer/source credit; if no photo is available, the renderer uses its inline vector illustration. Search photos are decorative and never used as sources for campaign facts. The CRM should call this service from its backend; provider credentials stay server-side.

Generated content and design drafts are persisted in SQLite at `ARTIFACT_DB_PATH` (Docker Compose mounts a named volume). Gotenberg runs as an internal Compose service and renders saved brochure/leaflet HTML to PDF. The generated GDU mark is a text placeholder until an approved logo asset is provided.

The exact internal LLM Gate endpoint, model alias, authentication requirements, and supported request options must be confirmed with its owner. No key is hard-coded here.

## Source layout

```text
app/
├── api/routes/          # HTTP endpoints and Swagger preview integration
├── core/                # Environment configuration and service auth
├── providers/           # Mock and LLM Gate HTTP adapters
├── schemas/             # Validated content/design request and response models
├── services/            # Content/design use cases, persistence and HTML renderer
├── static/              # Swagger preview panel integration
└── main.py              # FastAPI app and Swagger UI
prompts/                 # Content prompts and design knowledge/rules
docs/                    # API contract
examples/                # Sample Swagger content requests
```

Design knowledge is loaded from `EDUCATION_DESIGN_KNOWLEDGE.md`, `PRINT_AND_EMAIL_RULES.md`, and a format-specific design prompt. The design agent creates a shared education-oriented visual direction and can vary palette, composition, image placement, and emphasis without reordering print panels or inventing copy. The renderer safely escapes saved content and constructs HTML from validated reusable components and color tokens.

## Run locally

```powershell
cd D:\Downloads\Job\Campaign\ai-campaign-service-main\ai-campaign-service-main
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
```

Open `http://127.0.0.1:8000/docs`. Compose starts the API and internal Gotenberg renderer; generated records survive container recreation in the `ai-campaign-data` named volume. With `LLM_PROVIDER=mock`, generation returns deterministic sample content/design without contacting an AI model. With `LLM_PROVIDER=llm-gate`, calls may incur gateway usage charges.

### Swagger flow

1. Call `POST /v1/email-content/generate`, `POST /v1/brochure-content/generate`, or `POST /v1/leaflet-content/generate`.
2. Copy the returned `content_id` into the matching `POST /v1/{format}-design/generate` request.
3. On success, Swagger opens an embedded preview panel and the response includes a `preview_url` that can be opened in a separate browser tab.
4. Brochure and leaflet designs can be exported through `GET /v1/designs/{design_id}/pdf`.

If `SERVICE_API_KEY` is set, enter it in the `X-Service-Key` field in Swagger. The preview URL has a random read-only token and should be treated as a shareable secret.

## Connect to the internal LLM Gate

Set in `.env` after confirming the gateway contract and credentials:

```dotenv
LLM_PROVIDER=llm-gate
LLM_GATE_BASE_URL=https://<internal-llm-gate-host>/v1
LLM_GATE_API_KEY=<server-side-secret>
LLM_GATE_MODEL=<approved-model-alias>
LLM_GATE_JSON_MODE=true
LLM_TIMEOUT_SECONDS=45
```

For stock-photo lookup, set `UNSPLASH_ACCESS_KEY` in the same server-side `.env`. It is optional; the service uses the vector illustration fallback when it is absent or the image search has no usable result.

The base URL ends at the API version; the adapter adds `/chat/completions`. If the gateway/model does not support `response_format`, set `LLM_GATE_JSON_MODE=false`; prompts still request JSON and the service validates the response. Never put the provider key in the CRM browser or commit `.env`.

Keep `AI_SERVICE_BIND_HOST=127.0.0.1` for local testing. Before exposing the service beyond localhost, set a strong `SERVICE_API_KEY`, bind behind the approved internal network/reverse proxy, and use HTTPS. The CRM backend sends the key as `X-Service-Key`.

## API and storage

Content endpoints:
- `POST /v1/email-content/generate`
- `POST /v1/brochure-content/generate`
- `POST /v1/leaflet-content/generate`
- `POST /v1/article-content/generate`
- `POST /v1/poster-content/generate`
- `POST /v1/video-content/generate`
- `POST /v1/content/audit`

Design endpoints: `POST /v1/email-design/generate`, `POST /v1/brochure-design/generate`, and `POST /v1/leaflet-design/generate`. Each design request references `content_id`; the service persists HTML and a validated layout plan, then returns `design_id`, `preview_url`, and `contains_ai_media`. Email designs are rendered as table-based inline-CSS HTML compatible with major email clients.

Engagement & Lead AI endpoints:
- `POST /v1/sentiment/analyze`
- `POST /v1/comments/suggest-reply`

Rendering endpoints: `GET /v1/designs/{design_id}/preview?token=...` for HTML preview, `GET /v1/designs/{design_id}/html` for raw HTML integration (email gateway), and `GET /v1/designs/{design_id}/pdf` for brochure/leaflet PDF. See [docs/api-contract.md](docs/api-contract.md).

SQLite is appropriate for this single-instance prototype. Before running multiple service replicas, move artifact storage to the CRM's shared database or another shared database; local SQLite volumes do not coordinate across replicas.
