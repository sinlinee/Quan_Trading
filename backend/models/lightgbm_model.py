"""LightGBM model plugin placeholder."""

from __future__ import annotations

from models.base_model import BaseModel


class LightGBMModel(BaseModel):
    """Placeholder for future LightGBM integration."""

    algorithm_id = "lightgbm"
    trainable = False

    def train(self, x_train, y_train):
        self.ensure_trainable()
        return self
