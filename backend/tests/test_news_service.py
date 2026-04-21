from __future__ import annotations

import sys
from pathlib import Path
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.news import FinanceNewsService


class StubNewsService(FinanceNewsService):
    def __init__(self, items):
        self._items = items

    def _fetch_news(self, limit, page):
        return list(self._items)[:limit]


class FinanceNewsServiceTests(unittest.TestCase):
    def test_search_recent_news_matches_multiple_keywords_and_deduplicates(self):
        service = StubNewsService(
            [
                {
                    "title": "星巴克中国回应开放加盟",
                    "summary": "星巴克回应市场传闻",
                    "content": "",
                    "source": "test",
                    "publishedAt": "2026-04-21 10:00:00",
                    "url": "https://example.com/a",
                },
                {
                    "title": "Starbucks clarifies expansion rumors",
                    "summary": "The company denied franchise speculation.",
                    "content": "",
                    "source": "test",
                    "publishedAt": "2026-04-21 11:00:00",
                    "url": "https://example.com/b",
                },
                {
                    "title": "Starbucks clarifies expansion rumors",
                    "summary": "Duplicate item by title should be removed.",
                    "content": "",
                    "source": "test",
                    "publishedAt": "2026-04-21 11:05:00",
                    "url": "",
                },
            ]
        )

        result = service.search_recent_news(keywords=["星巴克", "Starbucks", "SBUX"], limit=5)

        self.assertTrue(result["matched"])
        self.assertEqual(len(result["items"]), 2)
        self.assertIn("星巴克", result["matchedKeywords"])
        self.assertIn("Starbucks", result["matchedKeywords"])
        self.assertEqual(result["queryCandidates"], ["星巴克", "Starbucks", "SBUX"])
        self.assertEqual(result["items"][0]["matchedKeywords"], ["星巴克"])

    def test_healthcheck_reports_configuration_shape(self):
        service = StubNewsService([])

        status = service.healthcheck()

        self.assertEqual(status["provider"], "juhe")
        self.assertIn("configured", status)
        self.assertIn("apiKeyPresent", status)


if __name__ == "__main__":
    unittest.main()
