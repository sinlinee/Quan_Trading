"""Implement data-input node execution using market-data parameters."""

from datetime import date, timedelta

from nodes.base import BaseNodeHandler


class MarketDataNode(BaseNodeHandler):
    """Generate preview output for market-data input nodes."""

    node_family = "data"

    def execute(self, node, inputs, context):
        params = node.get("params", {})
        symbol = str(params.get("symbol") or node.get("label") or "000001.SZ")
        window = max(20, min(int(params.get("window", 60)), 365))
        period = str(params.get("period") or "day").strip().lower()
        adjust = str(params.get("adjust") or "none").strip().lower()
        seed = self._stable_seed(node["id"], node["type"], symbol)
        today = date.today()

        preview = []
        for index in range(5):
            trade_date = today - timedelta(days=5 - index)
            close_price = round(60 + (seed % 25) + index * 0.7, 2)
            preview.append(
                {
                    "trade_date": trade_date.isoformat(),
                    "symbol": symbol,
                    "close": close_price,
                    "volume": 1000000 + index * 15000 + seed % 50000,
                }
            )

        return {
            "kind": "dataframe",
            "family": self.node_family,
            "symbol": symbol,
            "period": period,
            "adjust": adjust,
            "rows": window,
            "columns": ["trade_date", "symbol", "close", "volume"],
            "preview": preview,
            "summary": f"{symbol} market data prepared with {window} rows ({period}, {adjust}).",
        }
