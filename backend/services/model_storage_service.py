"""Backward-compatible wrapper around storage.model_storage.ModelStorage."""

from __future__ import annotations

from storage.model_storage import ModelStorage


class ModelStorageService(ModelStorage):
    """Compatibility alias for the new storage layer."""
