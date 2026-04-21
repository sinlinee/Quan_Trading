"""Paper-trading node handlers."""

from nodes.base import BaseNodeHandler


class PaperTradeNode(BaseNodeHandler):
    """Produce a local paper-trade style output for DAG execution."""

    node_family = "paper"

    def execute(self, node, inputs, context):
        seed = self._stable_seed(node["id"], node["type"], len(inputs))
        equity = round(1_000_000 + (seed % 200_000), 2)
        orders = 1 + seed % 3
        return {
            "kind": "paper",
            "family": self.node_family,
            "sessionId": f"paper_{context.run_id}",
            "metrics": {
                "equity": equity,
                "orderCount": orders,
            },
            "summary": f"{node['label']} simulated {orders} paper-trading actions.",
        }
