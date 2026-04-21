"""XGBoost model plugin."""

from __future__ import annotations

from models.base_model import BaseModel


class XGBoostModel(BaseModel):
    """Train and run an XGBoost regression model."""

    algorithm_id = "xgboost"

    @classmethod
    def extract_params(cls, payload):
        return {
            "nEstimators": max(50, min(int(payload.get("nEstimators", 200)), 1000)),
            "maxDepth": max(2, min(int(payload.get("maxDepth", 6)), 20)),
            "learningRate": max(0.001, min(float(payload.get("learningRate", 0.05)), 1.0)),
            "subsample": max(0.1, min(float(payload.get("subsample", 0.9)), 1.0)),
            "colsampleByTree": max(0.1, min(float(payload.get("colsampleByTree", 0.9)), 1.0)),
        }

    def train(self, x_train, y_train):
        xgb_regressor = self._require_xgboost()
        self._estimator = xgb_regressor(
            n_estimators=self._params["nEstimators"],
            max_depth=self._params["maxDepth"],
            learning_rate=self._params["learningRate"],
            subsample=self._params["subsample"],
            colsample_bytree=self._params["colsampleByTree"],
            objective="reg:squarederror",
            random_state=42,
            n_jobs=1,
        )
        self._estimator.fit(x_train, y_train)
        return self

    def _require_xgboost(self):
        try:
            from xgboost import XGBRegressor
        except ImportError as exc:
            raise ValueError(
                "xgboost is not installed in the current environment. Install the 'xgboost' package first."
            ) from exc
        return XGBRegressor
