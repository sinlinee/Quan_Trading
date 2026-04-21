"""Lightweight semantic checks layered on top of DAG structural validation."""

from collections import Counter


class SemanticValidator:
    """Perform minimal semantic validation for competition/demo mode."""

    def validate(self, validation_result):
        graph = validation_result.get("graph", {})
        nodes = graph.get("nodes", [])
        order = validation_result.get("executionOrder", [])
        if not nodes or not validation_result.get("valid", False):
            return {"valid": validation_result.get("valid", False), "errors": [], "warnings": []}

        families = [self._infer_family(node.get("type")) for node in nodes]
        family_counter = Counter(families)
        errors = []
        warnings = []

        if family_counter["data"] == 0:
            errors.append("Semantic validation: graph is missing a data-input node.")

        if family_counter["model"] > 0 and family_counter["feature"] == 0:
            warnings.append("Semantic validation: model nodes exist without explicit feature nodes.")

        if family_counter["backtest"] > 0 and family_counter["signal"] == 0:
            warnings.append("Semantic validation: backtest exists without a dedicated signal node.")

        if "label" in families and "model" in families:
            label_index = min(
                index for index, node_id in enumerate(order)
                if any(item["id"] == node_id and self._infer_family(item["type"]) == "label" for item in nodes)
            )
            model_index = min(
                index for index, node_id in enumerate(order)
                if any(item["id"] == node_id and self._infer_family(item["type"]) == "model" for item in nodes)
            )
            if label_index > model_index:
                warnings.append("Semantic validation: label nodes appear after model nodes; check for future leakage.")

        return {
            "valid": not errors,
            "errors": errors,
            "warnings": warnings,
        }

    def _infer_family(self, node_type):
        normalized = str(node_type or "").strip().lower()
        if normalized in {"marketdata", "market_data", "data_input", "market"}:
            return "data"
        if normalized in {"fundamental", "momentum", "meanreversion", "mean_reversion", "feature", "feature_engineering"}:
            return "feature"
        if normalized in {"label", "split"}:
            return "label"
        if normalized in {"linear", "random_forest", "rf", "xgboost", "xgb", "lightgbm", "lstm", "train_model"}:
            return "model"
        if normalized in {"signal", "predict"}:
            return "signal"
        if normalized in {"risk", "risk_control", "risk_guard", "portfolio", "portfolio_build"}:
            return "risk"
        if normalized in {"backtest", "backtest_report"}:
            return "backtest"
        if normalized in {"paper_trade", "papertrade", "paper_account", "paper_executor"}:
            return "paper"
        return "generic"
