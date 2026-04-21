"""Feature builder for training datasets and inference feature vectors."""

from __future__ import annotations

from statistics import mean


class FeatureBuilder:
    """Build model-ready feature matrices from market rows."""

    DEFAULT_FEATURE_COLUMNS = ["return_1d", "range_pct", "volume_change_1d", "ma5_gap", "ma10_gap"]

    def resolve_feature_columns(self, feature_columns=None):
        if feature_columns:
            return [str(column).strip() for column in feature_columns if str(column).strip()]
        return list(self.DEFAULT_FEATURE_COLUMNS)

    def build_training_dataset(self, rows, feature_columns=None, target_days=1):
        feature_columns = self.resolve_feature_columns(feature_columns)
        closes = [float(row["close"]) for row in rows if row.get("close") is not None]
        volumes = [float(row.get("volume") or 0) for row in rows]
        if len(closes) < max(30, target_days + 15):
            raise ValueError("Not enough market data to build training features.")

        feature_rows = []
        targets = []
        window = max(10, target_days + 10)

        for index in range(window, len(rows) - target_days):
            feature_map = self._build_feature_map(rows, closes, volumes, index)
            current_close = float(rows[index]["close"])
            future_close = float(rows[index + target_days]["close"])
            feature_rows.append([float(feature_map[column]) for column in feature_columns])
            targets.append((future_close - current_close) / current_close)

        return {
            "X": feature_rows,
            "y": targets,
            "sampleCount": len(feature_rows),
            "featureColumns": feature_columns,
        }

    def build_latest_feature_vector(self, rows, feature_columns=None):
        feature_columns = self.resolve_feature_columns(feature_columns)
        if len(rows) < 12:
            raise ValueError("Not enough rows to compute prediction features.")

        closes = [float(row["close"]) for row in rows]
        volumes = [float(row.get("volume") or 0) for row in rows]
        feature_map = self._build_feature_map(rows, closes, volumes, len(rows) - 1)
        return [float(feature_map[column]) for column in feature_columns]

    def _build_feature_map(self, rows, closes, volumes, index):
        current_close = float(rows[index]["close"])
        prev_close = float(rows[index - 1]["close"])
        ma5 = mean(closes[index - 4:index + 1])
        ma10 = mean(closes[index - 9:index + 1])
        high = float(rows[index]["high"])
        low = float(rows[index]["low"])
        volume = max(1.0, volumes[index])
        prev_volume = max(1.0, volumes[index - 1])

        return {
            "return_1d": (current_close - prev_close) / prev_close,
            "range_pct": (high - low) / current_close if current_close else 0.0,
            "volume_change_1d": (volume - prev_volume) / prev_volume,
            "ma5_gap": (current_close - ma5) / ma5 if ma5 else 0.0,
            "ma10_gap": (current_close - ma10) / ma10 if ma10 else 0.0,
        }
