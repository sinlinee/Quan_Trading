"""Risk and portfolio node handlers."""

from nodes.base import BaseNodeHandler


class RiskControlNode(BaseNodeHandler):
    """Produce a lightweight risk-adjusted signal summary."""

    node_family = "risk"

    def execute(self, node, inputs, context):
        seed = self._stable_seed(node["id"], node["type"], len(inputs))
        max_position_pct = round(0.15 + (seed % 5) * 0.05, 4)
        risk_score = round(0.45 + (seed % 6) * 0.08, 4)
        return {
            "kind": "risk",
            "family": self.node_family,
            "metrics": {
                "maxPositionPct": max_position_pct,
                "riskScore": risk_score,
            },
            "summary": f"{node['label']} applied risk controls with score {risk_score}.",
        }
