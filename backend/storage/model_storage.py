"""Persistence helpers for trained model artifacts."""

from __future__ import annotations

from pathlib import Path

import joblib


class ModelStorage:
    """Save and load trained model artifacts on local disk."""

    def __init__(self, base_dir=None):
        self._base_dir = Path(base_dir or Path(__file__).resolve().parents[1] / "artifacts" / "models")
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def build_artifact_path(self, model_id):
        return self._base_dir / f"{model_id}.joblib"

    def save(self, model_id, artifact):
        path = self.build_artifact_path(model_id)
        joblib.dump(artifact, path)
        return str(path)

    def load(self, artifact_path):
        return joblib.load(artifact_path)
