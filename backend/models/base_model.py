"""Base abstraction for pluggable prediction models."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseModel(ABC):
    """Common interface for trainable model plugins."""

    algorithm_id = ""
    trainable = True

    def __init__(self, params=None, estimator=None):
        self._params = dict(params or {})
        self._estimator = estimator

    @classmethod
    def from_payload(cls, payload=None):
        return cls(params=cls.extract_params(payload or {}))

    @classmethod
    def extract_params(cls, payload):
        return {}

    def ensure_trainable(self):
        if not self.trainable:
            raise ValueError(
                f"Algorithm '{self.algorithm_id}' is listed but not trainable yet."
            )

    @abstractmethod
    def train(self, x_train, y_train):
        """Fit the underlying estimator."""

    def predict(self, features):
        if self._estimator is None:
            raise ValueError(f"Model '{self.algorithm_id}' has not been trained or loaded.")
        return self._estimator.predict(features)

    def save_payload(self):
        return {
            "params": self.get_params(),
            "estimator": self._estimator,
        }

    @classmethod
    def load_payload(cls, payload):
        return cls(
            params=payload.get("params", {}),
            estimator=payload.get("estimator"),
        )

    def get_params(self):
        return dict(self._params)
