from __future__ import annotations

import sys
from pathlib import Path
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.ai_service import AiService


class FakeNewsService:
    def __init__(self):
        self.last_keywords = None

    def search_recent_news(self, keywords=None, limit=5, page=1):
        self.last_keywords = list(keywords or [])
        return {
            "items": [
                {
                    "title": "星巴克中国回应开放加盟",
                    "summary": "公司回应称消息不实。",
                    "content": "",
                    "source": "test",
                    "publishedAt": "2026-04-21 12:00:00",
                    "url": "https://example.com/starbucks",
                    "matchedKeywords": ["星巴克"],
                }
            ],
            "queryCandidates": list(keywords or []),
            "matchedKeywords": ["星巴克"],
            "matched": True,
            "totalFetched": 20,
        }

    def healthcheck(self):
        return {
            "provider": "fake-news",
            "configured": True,
            "apiKeyPresent": True,
            "apiUrl": "https://example.com",
        }


class AiServiceTests(unittest.TestCase):
    def test_review_prediction_with_news_builds_alias_candidates_and_returns_search_metadata(self):
        news_service = FakeNewsService()
        service = AiService(news_service=news_service)

        with patch.object(
            service,
            "_generate_llm_json",
            return_value=(
                {
                    "predictedReturn": 0.018,
                    "predictedMovePercent": 1.8,
                    "direction": "up",
                    "confidence": 0.63,
                    "newsSentiment": "neutral",
                    "reasoning": "News flow slightly lowers uncertainty.",
                    "keyDrivers": ["Rumor clarification"],
                },
                "deepseek",
                False,
            ),
        ):
            result = service.review_prediction_with_news(
                {
                    "symbol": "SBUX",
                    "predictedReturn": 0.02,
                    "confidence": 0.61,
                }
            )

        self.assertEqual(result["provider"], "deepseek")
        self.assertEqual(result["mode"], "llm")
        self.assertEqual(result["newsSearch"]["matchedKeywords"], ["星巴克"])
        self.assertIn("Starbucks", news_service.last_keywords)
        self.assertIn("星巴克", news_service.last_keywords)
        self.assertEqual(result["assessment"]["predictedMovePercent"], 1.8)

    def test_generate_graph_normalizes_llm_graph_and_preserves_validation(self):
        service = AiService(news_service=FakeNewsService())
        llm_payload = {
            "summary": "A momentum strategy with backtest.",
            "graph": {
                "nodes": [
                    {"id": "n1", "type": "market_data", "label": "Market Data"},
                    {"id": "n2", "type": "momentum", "label": "Momentum"},
                    {"id": "n3", "type": "xgboost", "label": "XGBoost"},
                    {"id": "n4", "type": "signal", "label": "Signal"},
                    {"id": "n5", "type": "backtest", "label": "Backtest"},
                ],
                "edges": [
                    {"source": "n1", "target": "n2"},
                    {"source": "n2", "target": "n3"},
                    {"source": "n3", "target": "n4"},
                    {"source": "n4", "target": "n5"},
                ],
            },
        }

        with patch.object(service, "_generate_llm_json", return_value=(llm_payload, "deepseek", False)):
            result = service.generate_graph({"prompt": "构建动量XGBoost回测策略"})

        self.assertTrue(result["valid"])
        self.assertEqual(result["provider"], "deepseek")
        self.assertEqual(result["mode"], "llm")
        self.assertEqual(len(result["graph"]["nodes"]), 5)
        self.assertEqual(result["graph"]["nodes"][2]["family"], "model")
        self.assertEqual(result["validation"]["errors"], [])

    def test_healthcheck_includes_news_status(self):
        service = AiService(news_service=FakeNewsService())

        status = service.healthcheck()

        self.assertIn("llmConfigured", status)
        self.assertEqual(status["news"]["provider"], "fake-news")


if __name__ == "__main__":
    unittest.main()
