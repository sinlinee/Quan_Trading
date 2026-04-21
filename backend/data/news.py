"""Finance news service backed by the Juhe finance-news API."""

from __future__ import annotations

import json
import os
from urllib import error, parse, request

from core.settings import ensure_runtime_env_loaded


ensure_runtime_env_loaded()


class FinanceNewsService:
    """Fetch, normalize, and optionally filter finance news items."""

    API_URL = "https://apis.juhe.cn/fapigx/caijing/query"
    DEFAULT_PAGE = 1
    DEFAULT_LIMIT = 5
    MAX_LIMIT = 20
    TIMEOUT_SEC = 15
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
    SEARCH_MULTIPLIER = 4

    def get_recent_news(self, keyword="", limit=5, page=1):
        """Return normalized recent news for downstream AI analysis."""
        normalized_limit = max(1, min(int(limit or self.DEFAULT_LIMIT), self.MAX_LIMIT))
        normalized_page = max(1, int(page or self.DEFAULT_PAGE))
        keyword_text = str(keyword or "").strip()

        items = self._fetch_news(limit=normalized_limit, page=normalized_page)
        if keyword_text:
            lowered_keyword = keyword_text.lower()
            filtered = [
                item
                for item in items
                if lowered_keyword in item["title"].lower()
                or lowered_keyword in item["summary"].lower()
                or lowered_keyword in item["content"].lower()
            ]
            return filtered[:normalized_limit]

        return items[:normalized_limit]

    def healthcheck(self):
        """Return non-network configuration status for the finance-news provider."""
        api_key = os.getenv("NEWS_API_KEY", "").strip()
        return {
            "provider": "juhe",
            "configured": bool(api_key),
            "apiKeyPresent": bool(api_key),
            "apiUrl": self.API_URL,
        }

    def search_recent_news(self, keywords=None, limit=5, page=1):
        """Search the latest news batch against multiple local keyword candidates."""
        normalized_limit = max(1, min(int(limit or self.DEFAULT_LIMIT), self.MAX_LIMIT))
        normalized_page = max(1, int(page or self.DEFAULT_PAGE))
        normalized_keywords = self._normalize_keywords(keywords)
        fetch_limit = normalized_limit
        if normalized_keywords:
            fetch_limit = max(normalized_limit * self.SEARCH_MULTIPLIER, 20)
            fetch_limit = min(fetch_limit, self.MAX_LIMIT)

        items = self._fetch_news(limit=fetch_limit, page=normalized_page)
        if not normalized_keywords:
            return {
                "items": items[:normalized_limit],
                "queryCandidates": [],
                "matchedKeywords": [],
                "matched": False,
                "totalFetched": len(items),
            }

        matches = []
        matched_keywords = []
        seen_keys = set()
        for item in items:
            item_matches = self._match_keywords(item, normalized_keywords)
            if not item_matches:
                continue

            dedupe_key = self._build_dedupe_key(item)
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)

            matched_keywords.extend(item_matches)
            matches.append({**item, "matchedKeywords": item_matches})
            if len(matches) >= normalized_limit:
                break

        return {
            "items": matches,
            "queryCandidates": normalized_keywords,
            "matchedKeywords": self._unique_strings(matched_keywords),
            "matched": bool(matches),
            "totalFetched": len(items),
        }

    def _fetch_news(self, limit, page):
        api_key = os.getenv("NEWS_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("NEWS_API_KEY is not configured. Set it in backend/qt.env or the process environment.")

        params = {
            "key": api_key,
            "num": limit,
            "page": page,
        }
        req = request.Request(
            url=f"{self.API_URL}?{parse.urlencode(params)}",
            headers={"User-Agent": self.USER_AGENT},
            method="GET",
        )

        try:
            with request.urlopen(req, timeout=self.TIMEOUT_SEC) as response:
                payload_text = response.read().decode("utf-8")
        except error.HTTPError as exc:
            raise RuntimeError(f"Juhe news request failed with HTTP {exc.code}.") from exc
        except error.URLError as exc:
            raise RuntimeError(f"Juhe news request failed: {exc.reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError("Juhe news request timed out.") from exc

        try:
            payload = json.loads(payload_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Juhe news API returned non-JSON data.") from exc

        error_code = int(payload.get("error_code", 0) or 0)
        if error_code != 0:
            reason = str(payload.get("reason") or "Juhe news API returned an error.")
            raise RuntimeError(reason)

        raw_items = self._extract_items(payload)
        normalized_items = []
        for item in raw_items:
            normalized_item = self._normalize_item(item)
            if normalized_item:
                normalized_items.append(normalized_item)
        return normalized_items

    def _extract_items(self, payload):
        result = payload.get("result")
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            for key in ("newslist", "data", "list", "news", "articles"):
                value = result.get(key)
                if isinstance(value, list):
                    return value
        return []

    def _normalize_item(self, item):
        if not isinstance(item, dict):
            return None

        title = self._pick(item, "title", "news_title", "headline")
        summary = self._pick(item, "description", "digest", "summary", "desc", "intro")
        content = self._pick(item, "content")
        source = self._pick(item, "source", "src", "media")
        published_at = self._pick(item, "ctime", "time", "date", "publishedAt")
        article_url = self._pick(item, "url", "weburl")

        if not title and not summary and not content:
            return None

        return {
            "title": title or "Untitled finance news",
            "summary": summary or "",
            "content": content or "",
            "source": source or "juhe",
            "publishedAt": published_at or "",
            "url": article_url or "",
        }

    def _pick(self, payload, *keys):
        for key in keys:
            value = payload.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
        return ""

    def _normalize_keywords(self, keywords):
        if keywords is None:
            return []

        raw_items = keywords if isinstance(keywords, (list, tuple, set)) else [keywords]
        normalized = []
        seen = set()
        for item in raw_items:
            text = str(item or "").strip()
            if not text:
                continue
            lowered = text.lower()
            if lowered in seen:
                continue
            seen.add(lowered)
            normalized.append(text)
        return normalized

    def _match_keywords(self, item, keywords):
        haystack = " ".join(
            [
                str(item.get("title") or ""),
                str(item.get("summary") or ""),
                str(item.get("content") or ""),
            ]
        ).lower()
        matched = []
        for keyword in keywords:
            if keyword.lower() in haystack:
                matched.append(keyword)
        return matched

    def _build_dedupe_key(self, item):
        title = str(item.get("title") or "").strip().lower()
        url = str(item.get("url") or "").strip().lower()
        return title or url

    def _unique_strings(self, values):
        unique = []
        seen = set()
        for value in values:
            text = str(value or "").strip()
            lowered = text.lower()
            if not text or lowered in seen:
                continue
            seen.add(lowered)
            unique.append(text)
        return unique
