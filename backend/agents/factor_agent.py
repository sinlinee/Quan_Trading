"""Helpers for node-family metadata and factor suggestions."""

from __future__ import annotations


class FactorAgent:
    """Infer node families and suggest factor-related hints."""

    def suggest(self, prompt=None):
        text = str(prompt or "").lower()
        suggestions = ["momentum", "fundamental", "mean_reversion"]
        if "macd" in text:
            suggestions.insert(0, "macd")
        if "rsi" in text:
            suggestions.insert(0, "rsi")
        if "news" in text or "sentiment" in text:
            suggestions.insert(0, "sentiment")
        return {"factors": suggestions[:5]}

    def build_node_catalog(self, supported_types):
        catalog = {}
        for node_type in supported_types:
            family = self.infer_family(node_type)
            catalog.setdefault(family, []).append(node_type)

        for family in catalog:
            catalog[family] = sorted(catalog[family])
        return dict(sorted(catalog.items(), key=lambda item: item[0]))

    def build_family_lookup(self, supported_types):
        return {
            str(node_type).strip().lower(): self.infer_family(node_type)
            for node_type in supported_types
        }

    def infer_family(self, node_type):
        normalized = str(node_type or "").strip().lower()
        if normalized in {"marketdata", "market_data", "data_input", "market", "alternativedata", "alternative_data"}:
            return "data"
        if normalized in {
            "fundamental",
            "momentum",
            "meanreversion",
            "mean_reversion",
            "feature",
            "feature_engineering",
            "label",
            "split",
        }:
            return "feature"
        if normalized in {"linear", "random_forest", "rf", "xgboost", "xgb", "lightgbm", "lstm", "train_model"}:
            return "model"
        if normalized in {"signal", "predict", "signal_to_order", "signaltoorder", "scoresignal"}:
            return "signal"
        if normalized in {
            "risk",
            "risk_control",
            "risk_guard",
            "riskguard",
            "portfolio",
            "portfolio_build",
            "account_snapshot",
            "accountsnapshot",
            "position_manager",
            "positionmanager",
        }:
            return "portfolio"
        if normalized in {"order_executor", "orderexecutor"}:
            return "execution"
        if normalized in {
            "paper_trade",
            "papertrade",
            "paper_account",
            "paperaccount",
            "paper_executor",
            "paperexecutor",
            "trade_log",
            "tradelog",
        }:
            return "paper"
        if normalized in {"backtest", "backtest_report"}:
            return "backtest"
        return "generic"
