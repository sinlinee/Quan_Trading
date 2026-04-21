"""Linear regression model plugin."""

from __future__ import annotations

from sklearn.linear_model import LinearRegression

from models.base_model import BaseModel


class LinearModel(BaseModel):
    """Train and run a linear regression model."""

    algorithm_id = "linear"

    def train(self, x_train, y_train):
        self._estimator = LinearRegression()
        self._estimator.fit(x_train, y_train)
        return self
