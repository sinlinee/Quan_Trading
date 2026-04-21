"""Prompt builder for prediction plus news based return assessment."""

from __future__ import annotations


class StrategyReviewer:
    """Build prompts and normalize structured market-impact responses."""

    def build_prediction_review_request(self, symbol, prediction, news_items, news_context=None):
        normalized_symbol = str(symbol or "").strip().upper()
        if not normalized_symbol:
            raise ValueError("symbol is required")

        compact_news = []
        for item in news_items:
            compact_news.append(
                {
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "publishedAt": item.get("publishedAt", ""),
                    "summary": item.get("summary", ""),
                }
            )

        news_context = news_context or {}
        query_candidates = news_context.get("queryCandidates") or []
        matched_keywords = news_context.get("matchedKeywords") or []
        news_summary = (
            f"Matched {len(compact_news)} company-related news items."
            if compact_news
            else "No company-specific finance news matched the provided query candidates."
        )

        system_prompt = (
            "You are a quantitative equity research assistant. "
            "Given a baseline model prediction and recent finance news, return strict JSON only."
        )
        user_prompt = (
            "Adjust the baseline stock return estimate using the recent news flow.\n"
            "Return JSON with this exact schema:\n"
            '{'
            '"predictedReturn":0.0,'
            '"predictedMovePercent":0.0,'
            '"direction":"up",'
            '"confidence":0.0,'
            '"newsSentiment":"positive",'
            '"reasoning":"",'
            '"keyDrivers":[""]'
            '}\n'
            "Rules:\n"
            "1. predictedReturn must be a decimal return such as 0.023 for 2.3%.\n"
            "2. predictedMovePercent must equal predictedReturn * 100.\n"
            "3. direction must be one of: up, flat, down.\n"
            "4. confidence must be between 0 and 1.\n"
            "5. newsSentiment must be one of: positive, neutral, negative.\n"
            "6. If news is weak or mixed, stay close to the baseline prediction.\n"
            "7. Do not invent company-specific catalysts from unrelated macro headlines.\n"
            f"Symbol: {normalized_symbol}\n"
            f"Baseline prediction: {prediction}\n"
            f"News retrieval summary: {news_summary}\n"
            f"Query candidates: {query_candidates}\n"
            f"Matched keywords: {matched_keywords}\n"
            f"Recent finance news: {compact_news}"
        )
        return {
            "systemPrompt": system_prompt,
            "userPrompt": user_prompt,
        }

    def normalize_prediction_review(self, payload, baseline_prediction):
        if not isinstance(payload, dict):
            raise ValueError("LLM response must be a JSON object.")

        baseline_return = self._normalize_return_value(baseline_prediction.get("predictedReturn", 0.0))
        predicted_return = self._normalize_return_value(payload.get("predictedReturn", baseline_return))
        confidence = max(0.0, min(1.0, float(payload.get("confidence", baseline_prediction.get("confidence", 0.5)))))
        direction = str(payload.get("direction") or "").strip().lower()
        if direction not in {"up", "flat", "down"}:
            if predicted_return > 0.001:
                direction = "up"
            elif predicted_return < -0.001:
                direction = "down"
            else:
                direction = "flat"

        sentiment = str(payload.get("newsSentiment") or "").strip().lower()
        if sentiment not in {"positive", "neutral", "negative"}:
            sentiment = "neutral"

        raw_drivers = payload.get("keyDrivers", [])
        if not isinstance(raw_drivers, list):
            raw_drivers = []

        key_drivers = [str(item).strip() for item in raw_drivers if str(item).strip()]
        if not key_drivers:
            key_drivers = ["No explicit key drivers returned by the model."]

        return {
            "predictedReturn": predicted_return,
            "predictedMovePercent": round(predicted_return * 100, 4),
            "direction": direction,
            "confidence": round(confidence, 4),
            "newsSentiment": sentiment,
            "reasoning": str(payload.get("reasoning") or "").strip(),
            "keyDrivers": key_drivers[:5],
        }

    def build_mock_prediction_review(self, baseline_prediction, news_items):
        baseline_return = self._normalize_return_value(baseline_prediction.get("predictedReturn", 0.0))
        positive_hits = 0
        negative_hits = 0
        for item in news_items:
            text = " ".join(
                [
                    str(item.get("title") or ""),
                    str(item.get("summary") or ""),
                ]
            ).lower()
            if any(token in text for token in ("beat", "growth", "surge", "upgrade", "profit", "partnership")):
                positive_hits += 1
            if any(token in text for token in ("cut", "fall", "drop", "lawsuit", "risk", "downgrade", "loss")):
                negative_hits += 1

        news_bias = 0.0015 * (positive_hits - negative_hits)
        predicted_return = round(baseline_return + news_bias, 6)
        direction = "up" if predicted_return > 0.001 else "down" if predicted_return < -0.001 else "flat"
        sentiment = "positive" if positive_hits > negative_hits else "negative" if negative_hits > positive_hits else "neutral"
        return {
            "predictedReturn": predicted_return,
            "predictedMovePercent": round(predicted_return * 100, 4),
            "direction": direction,
            "confidence": round(max(0.35, min(0.9, float(baseline_prediction.get("confidence", 0.5)) * 0.95)), 4),
            "newsSentiment": sentiment,
            "reasoning": "Mock fallback adjusted the baseline prediction using simple positive and negative news keyword counts.",
            "keyDrivers": [
                f"positiveNews={positive_hits}",
                f"negativeNews={negative_hits}",
            ],
        }

    def _normalize_return_value(self, value):
        normalized = float(value)
        if abs(normalized) > 1:
            normalized = normalized / 100.0
        return round(normalized, 6)
