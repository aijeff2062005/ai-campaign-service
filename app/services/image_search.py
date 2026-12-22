import base64
from dataclasses import dataclass
import math
import mimetypes
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlencode

import httpx

from app.core.config import settings


@dataclass(frozen=True)
class DesignImage:
    url: str
    photographer: str
    photographer_url: str
    photo_url: str
    width: int = 0
    height: int = 0
    relevance: float = 0.0


class UnsplashImageSearch:
    """Optional image lookup; design generation remains usable without a key."""

    @staticmethod
    def _normalize_query(query: str) -> str:
        """Turn Vietnamese planner text into short English visual-search terms."""
        decomposed = unicodedata.normalize("NFKD", query.lower())
        ascii_text = "".join(char for char in decomposed if not unicodedata.combining(char))
        phrases = (
            ("nganh cong nghe thong tin", "computer science"),
            ("cong nghe thong tin", "computer science"),
            ("hoc sinh lop 12", "high school students"),
            ("ky nang hoc tap", "study skills"),
            ("ky thuat ghi chu", "note taking"),
            ("quan ly thoi gian", "time management"),
            ("thong tin su kien", "education event"),
            ("tham quan truong", "campus tour"),
            ("giang vien", "lecturer"),
            ("sinh vien", "students"),
            ("trai nghiem", "learning"),
            ("dai hoc", "university"),
            ("su kien", "event"),
            ("open day", "open day"),
        )
        for source, target in phrases:
            ascii_text = re.sub(rf"\b{re.escape(source)}\b", target, ascii_text)
        removed_phrases = (
            "co hoi", "danh cho", "cac ban", "kham pha", "hanh trinh", "moi truong",
            "thong tin", "tham gia", "cung chung toi", "chung toi", "nganh", "lop",
        )
        for phrase in removed_phrases:
            ascii_text = re.sub(rf"\b{re.escape(phrase)}\b", " ", ascii_text)
        stopwords = {
            "a", "an", "and", "at", "for", "from", "in", "of", "on", "the", "to",
            "with", "about", "danh", "de", "va", "cua", "duoc", "cho", "voi", "la",
            "nhung", "mot", "ban", "hoc", "lop", "12", "open", "day", "event",
        }
        terms = [
            token for token in re.findall(r"[a-z0-9]+", ascii_text)
            if token not in stopwords and len(token) > 1
        ]
        return " ".join(dict.fromkeys(terms))[:120] or "university students learning"

    @staticmethod
    def _search_curated_assets(search_query: str) -> DesignImage | None:
        """Prefer approved local institution photos in CURATED_ASSETS_DIR when present."""
        assets_dir = Path(settings.curated_assets_dir)
        if not assets_dir.is_dir():
            return None
        query_terms = set(re.findall(r"[a-z0-9]{2,}", search_query.lower()))
        best: tuple[float, Path] | None = None
        for path in assets_dir.iterdir():
            if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            name_terms = set(re.findall(r"[a-z0-9]{2,}", path.stem.lower()))
            overlap = len(query_terms & name_terms)
            score = overlap / max(1, len(query_terms)) if query_terms else 0.1
            if overlap > 0 and (best is None or score > best[0]):
                best = (score, path)
        if best is None:
            return None
        chosen = best[1]
        mime, _ = mimetypes.guess_type(chosen.name)
        encoded = base64.b64encode(chosen.read_bytes()).decode("ascii")
        return DesignImage(
            url=f"data:{mime or 'image/jpeg'};base64,{encoded}",
            photographer="GDU",
            photographer_url="#",
            photo_url="#",
            relevance=1.0,
        )

    @staticmethod
    async def _generate_ai_image(search_query: str, *, orientation: str) -> DesignImage | None:
        """Optional AI image generation via LLM Gate /images/generations when IMAGE_GEN_MODEL is set."""
        if not (settings.image_gen_model and settings.llm_gate_base_url and settings.llm_gate_api_key):
            return None
        size = "1024x1024" if orientation == "square" else ("1024x1536" if orientation == "portrait" else "1536x1024")
        prompt = (
            f"Clean, bright, modern editorial photography for a university education campaign: {search_query}. "
            "Natural lighting, authentic atmosphere, sharp focus, zero text, zero watermark, no logos."
        )
        try:
            async with httpx.AsyncClient(timeout=35) as client:
                response = await client.post(
                    f"{settings.llm_gate_base_url}/images/generations",
                    json={
                        "model": settings.image_gen_model,
                        "prompt": prompt,
                        "n": 1,
                        "size": size,
                        "response_format": "b64_json",
                    },
                    headers={"Authorization": f"Bearer {settings.llm_gate_api_key}"},
                )
                response.raise_for_status()
                data = (response.json().get("data") or [{}])[0]
                if data.get("b64_json"):
                    return DesignImage(
                        url=f"data:image/png;base64,{data['b64_json']}",
                        photographer="AI Illustration",
                        photographer_url="#",
                        photo_url="#",
                        relevance=0.95,
                    )
                if data.get("url"):
                    return DesignImage(
                        url=str(data["url"]),
                        photographer="AI Illustration",
                        photographer_url="#",
                        photo_url="#",
                        relevance=0.95,
                    )
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            return None
        return None

    async def search(
        self,
        query: str,
        *,
        orientation: str,
        aspect_ratio: str,
    ) -> DesignImage | None:
        if not query.strip():
            return None

        search_query = self._normalize_query(query)
        curated = self._search_curated_assets(search_query)
        if curated is not None:
            return curated

        generated = await self._generate_ai_image(search_query, orientation=orientation)
        if generated is not None:
            return generated

        if not settings.unsplash_access_key:
            return None
        desired_ratio = {
            "wide": 16 / 9,
            "landscape": 4 / 3,
            "square": 1.0,
            "portrait": 4 / 5,
            "tall": 2 / 3,
        }.get(aspect_ratio, 4 / 3)
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.get(
                    "https://api.unsplash.com/search/photos",
                    params={
                        "query": search_query,
                        "per_page": 10,
                        "orientation": orientation,
                        "content_filter": "high",
                    },
                    headers={
                        "Authorization": f"Client-ID {settings.unsplash_access_key}"
                    },
                )
                response.raise_for_status()
                photos = response.json().get("results", [])
                query_terms = set(re.findall(r"[a-z0-9]{3,}", search_query.lower()))
                stopwords = {
                    "with", "from", "into", "their", "this", "that", "students",
                    "student", "university", "college", "school", "campus", "education",
                    "event", "information", "about", "group", "people",
                }
                query_terms -= stopwords
                candidates = []
                for index, photo in enumerate(photos):
                    user = photo.get("user", {})
                    urls = photo.get("urls", {})
                    links = photo.get("links", {})
                    user_url = user.get("links", {}).get("html", "")
                    photo_url = links.get("html", "")
                    width = photo.get("width") or 0
                    height = photo.get("height") or 0
                    if not all((urls.get("regular"), user.get("name"), user_url, photo_url)):
                        continue
                    metadata = " ".join(
                        [
                            str(photo.get("alt_description") or ""),
                            str(photo.get("description") or ""),
                            str(photo.get("slug") or ""),
                            " ".join(
                                str(tag.get("title") or "")
                                for tag in (photo.get("tags") or [])
                                if isinstance(tag, dict)
                            ),
                        ]
                    ).lower()
                    metadata_terms = set(re.findall(r"[a-z0-9]{3,}", metadata))
                    text_score = (
                        len(query_terms & metadata_terms) / max(1, len(query_terms))
                        if metadata_terms
                        else 0.0
                    )
                    # Require subject evidence, not only a matching image shape.
                    if text_score < 0.12:
                        continue
                    actual_ratio = width / height if width and height else desired_ratio
                    ratio_score = max(
                        0.0,
                        1.0 - abs(math.log(max(actual_ratio, 0.01) / desired_ratio)) / 1.5,
                    )
                    position_score = 1.0 - index / max(1, len(photos))
                    relevance = 0.62 * text_score + 0.28 * ratio_score + 0.10 * position_score
                    if relevance < 0.22:
                        continue
                    attribution_params = urlencode(
                        {
                            "utm_source": "gdu_ai_campaign_service",
                            "utm_medium": "referral",
                        }
                    )
                    separator = "&" if "?" in user_url else "?"
                    candidates.append(
                        (
                            relevance,
                            DesignImage(
                                url=urls["regular"],
                                photographer=user["name"],
                                photographer_url=f"{user_url}{separator}{attribution_params}",
                                photo_url=photo_url,
                                width=width,
                                height=height,
                                relevance=relevance,
                            ),
                        )
                    )
                return max(candidates, key=lambda item: item[0])[1] if candidates else None
        except httpx.HTTPError:
            return None
        return None
