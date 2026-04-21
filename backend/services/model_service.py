"""Model orchestration service backed by persisted market data."""

from __future__ import annotations

from datetime import datetime
import math
import time

from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from features.feature_builder import FeatureBuilder
from models.registry import ModelRegistry


class ModelService:
    """Coordinate training, persistence, and prediction workflows."""

    def __init__(
        self,
        algorithm_service,
        market_service,
        model_repository,
        model_storage,
        model_registry=None,
        feature_builder=None,
    ):
        self._algorithm_service = algorithm_service
        self._market_service = market_service
        self._model_repository = model_repository
        self._model_storage = model_storage
        self._model_registry = model_registry or ModelRegistry()
        self._feature_builder = feature_builder or FeatureBuilder()

    def train_model(self, payload):
        started_at = time.perf_counter()
        algorithm = self._algorithm_service.require_algorithm(payload.get("algorithm", "linear"))
        algorithm_id = algorithm["id"]
        model_plugin = self._model_registry.create(algorithm_id, payload)
        model_plugin.ensure_trainable()

        symbol = str(payload.get("symbol") or "").strip()
        if not symbol:
            raise ValueError("symbol is required for model training")

        period = str(payload.get("period", "day")).strip().lower() or "day"
        adjust = str(payload.get("adjust", "none")).strip().lower() or "none"
        limit = max(120, min(int(payload.get("limit", 240)), 5000))
        target_days = max(1, min(int(payload.get("targetDays", 1)), 20))
        feature_columns = self._feature_builder.resolve_feature_columns(payload.get("featureColumns"))

        market_response = self._market_service.get_market_data(
            symbol=symbol,
            start_date=payload.get("startDate"),
            end_date=payload.get("endDate"),
            limit=limit,
            period=period,
            adjust=adjust,
        )
        dataset = self._feature_builder.build_training_dataset(
            rows=market_response["data"],
            feature_columns=feature_columns,
            target_days=target_days,
        )
        if dataset["sampleCount"] < 30:
            raise ValueError("Not enough rows to build a training dataset. Increase limit or widen the date range.")

        x_train, x_test, y_train, y_test = train_test_split(
            dataset["X"], dataset["y"], test_size=0.2, random_state=42, shuffle=False
        )
        model_plugin.train(x_train, y_train)
        predictions = model_plugin.predict(x_test) if len(x_test) else []

        mse = float(mean_squared_error(y_test, predictions)) if len(predictions) else 0.0
        rmse = float(math.sqrt(mse))
        r2 = float(r2_score(y_test, predictions)) if len(predictions) > 1 else 0.0
        validation_score = max(0.0, min(0.9999, 1 - rmse))

        model_id = f"model_{algorithm_id}_{market_response['symbol']}_{int(time.time())}"
        artifact_payload = {
            "algorithm": algorithm_id,
            "modelPayload": model_plugin.save_payload(),
            "featureColumns": feature_columns,
            "targetDays": target_days,
            "symbol": market_response["symbol"],
            "period": market_response["period"],
            "adjust": market_response["adjust"],
            "trainedAt": datetime.utcnow().isoformat(),
        }
        artifact_path = self._model_storage.save(model_id=model_id, artifact=artifact_payload)
        metrics = {
            "validationScore": round(validation_score, 4),
            "rmse": round(rmse, 6),
            "r2": round(r2, 6),
        }

        self._model_repository.save_model_record(
            {
                "model_id": model_id,
                "algorithm": algorithm_id,
                "symbol": market_response["symbol"],
                "period": market_response["period"],
                "adjust": market_response["adjust"],
                "target_days": target_days,
                "feature_columns": feature_columns,
                "sample_count": dataset["sampleCount"],
                "metrics": metrics,
                "params": model_plugin.get_params(),
                "artifact_path": artifact_path,
            }
        )

        timing_ms = int((time.perf_counter() - started_at) * 1000)
        return {
            "algorithm": algorithm,
            "modelId": model_id,
            "symbol": market_response["symbol"],
            "dataset": {
                "sampleCount": dataset["sampleCount"],
                "featureCount": len(feature_columns),
                "featureColumns": feature_columns,
                "targetDays": target_days,
                "period": market_response["period"],
                "adjust": market_response["adjust"],
            },
            "metrics": metrics,
            "artifactPath": artifact_path,
            "timingMs": timing_ms,
        }

    def predict(self, payload):
        started_at = time.perf_counter()
        algorithm = self._algorithm_service.require_algorithm(payload.get("algorithm", "linear"))
        model_id = str(payload.get("modelId") or "").strip()
        symbol = str(payload.get("symbol") or "").strip()

        if model_id:
            record = self._model_repository.get_model_record(model_id)
            if not record:
                raise ValueError(f"Model '{model_id}' not found")

            artifact = self._model_storage.load(record.artifact_path)
            market_response = self._market_service.get_market_data(
                symbol=symbol or record.symbol,
                start_date=payload.get("startDate"),
                end_date=payload.get("endDate"),
                limit=max(60, min(int(payload.get("limit", 120)), 5000)),
                period=record.period,
                adjust=record.adjust,
            )
            latest_features = self._feature_builder.build_latest_feature_vector(
                rows=market_response["data"],
                feature_columns=list(record.feature_columns),
            )
            predicted_return = self._predict_from_artifact(
                artifact=artifact,
                algorithm_id=record.algorithm,
                latest_features=latest_features,
            )
            latest_close = float(market_response["data"][-1]["close"])
            predicted_price = round(latest_close * (1 + predicted_return), 4)
            confidence = self._confidence_from_metrics(record.metrics)
            signal = self._signal_from_return(predicted_return)
            timing_ms = int((time.perf_counter() - started_at) * 1000)

            return {
                "algorithm": record.algorithm,
                "algorithmMeta": algorithm,
                "modelId": model_id,
                "symbol": market_response["symbol"],
                "prediction": {
                    "signal": signal,
                    "predictedReturn": round(predicted_return, 6),
                    "predictedPrice": predicted_price,
                    "confidence": confidence,
                },
                "latestClose": latest_close,
                "timingMs": timing_ms,
            }

        graph = payload.get("graph", {}) or {}
        focus_node_id = payload.get("focusNodeId")
        node_count = len(graph.get("nodes", []))
        edge_count = len(graph.get("edges", []))
        base_price = 100 + node_count * 1.2 + edge_count * 0.8
        drift = {
            "linear": 0.0030,
            "random_forest": 0.0042,
            "xgboost": 0.0060,
            "lightgbm": 0.0055,
            "lstm": 0.0048,
        }.get(algorithm["id"], 0.0025)
        predicted_return = round(drift + node_count * 0.0005 - edge_count * 0.0002, 6)
        predicted_price = round(base_price * (1 + predicted_return), 4)
        confidence = max(0.35, min(0.95, 0.55 + node_count * 0.03))
        signal = self._signal_from_return(predicted_return)
        timing_ms = int((time.perf_counter() - started_at) * 1000)

        return {
            "algorithm": algorithm["id"],
            "algorithmMeta": algorithm,
            "focusNodeId": focus_node_id,
            "prediction": {
                "signal": signal,
                "predictedReturn": predicted_return,
                "predictedPrice": predicted_price,
                "confidence": round(confidence, 4),
            },
            "timingMs": timing_ms,
        }

    def _predict_from_artifact(self, artifact, algorithm_id, latest_features):
        if isinstance(artifact, dict) and "modelPayload" in artifact:
            loaded_model = self._model_registry.load(
                artifact.get("algorithm", algorithm_id),
                artifact["modelPayload"],
            )
            return float(loaded_model.predict([latest_features])[0])

        if isinstance(artifact, dict) and "model" in artifact:
            return float(artifact["model"].predict([latest_features])[0])

        raise ValueError("Unsupported model artifact format.")

    def _confidence_from_metrics(self, metrics):
        validation_score = float(metrics.get("validationScore", 0.5))
        r2 = float(metrics.get("r2", 0.0))
        return round(max(0.35, min(0.95, (validation_score + max(0.0, r2)) / 2)), 4)

    def _signal_from_return(self, predicted_return):
        if predicted_return > 0.01:
            return "BUY"
        if predicted_return < -0.01:
            return "SELL"
        return "HOLD"
