"""Structural graph validation wrapper."""

from dag.schemas import validate_graph_payload


class GraphValidator:
    """Wrap the existing DAG structural validation logic."""

    def __init__(self, registry):
        self._registry = registry

    def validate(self, payload):
        return validate_graph_payload(payload, self._registry)
