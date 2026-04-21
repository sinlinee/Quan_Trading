"""Registry for model plugin classes."""

from __future__ import annotations

from models.lightgbm_model import LightGBMModel
from models.lstm_model import LSTMModel
from models.linear_model import LinearModel
from models.random_forest import RandomForestModel
from models.xg_boost_model import XGBoostModel


class ModelRegistry:
    """Central registry for pluggable model implementations."""

    def __init__(self):
        self._model_classes = {
            "linear": LinearModel,
            "random_forest": RandomForestModel,
            "xgboost": XGBoostModel,
            "lightgbm": LightGBMModel,
            "lstm": LSTMModel,
        }

    def create(self, algorithm_id, payload=None):
        model_class = self.require(algorithm_id)
        return model_class.from_payload(payload or {})

    def load(self, algorithm_id, payload):
        model_class = self.require(algorithm_id)
        return model_class.load_payload(payload or {})

    def require(self, algorithm_id):
        normalized = str(algorithm_id or "").strip().lower()
        model_class = self._model_classes.get(normalized)
        if not model_class:
            raise ValueError(f"Unsupported model plugin: {algorithm_id}")
        return model_class
