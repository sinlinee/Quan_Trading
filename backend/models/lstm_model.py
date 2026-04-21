"""LSTM model plugin placeholder."""

from __future__ import annotations

from models.base_model import BaseModel


class LSTMModel(BaseModel):
    """Placeholder for future LSTM integration."""

    algorithm_id = "lstm"
    trainable = False

    def train(self, x_train, y_train):
        self.ensure_trainable()
        return self
