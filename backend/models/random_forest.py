"""Random forest model plugin."""

from __future__ import annotations

from sklearn.ensemble import RandomForestRegressor

from models.base_model import BaseModel


class RandomForestModel(BaseModel):
    """Train and run a random forest regression model."""

    algorithm_id = "random_forest"

    @classmethod
    def extract_params(cls, payload):
        return {
            "nEstimators": max(50, min(int(payload.get("nEstimators", 200)), 500)),
            "maxDepth": max(2, min(int(payload.get("maxDepth", 6)), 20)),
        }

    def train(self, x_train, y_train):
        self._estimator = RandomForestRegressor(
            n_estimators=self._params["nEstimators"],
            max_depth=self._params["maxDepth"],
            random_state=42,
        )
        self._estimator.fit(x_train, y_train)
        return self
