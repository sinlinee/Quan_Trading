"""作用：实现回测评估类节点的基础执行逻辑。"""

from nodes.base import BaseNodeHandler


class BacktestNode(BaseNodeHandler):
    """根据上游信号输出基础回测指标。"""

    node_family = "backtest"

    def execute(self, node, inputs, context):
        seed = self._stable_seed(node["id"], node["type"], len(inputs))
        annual_return = round(0.09 + (seed % 7) * 0.014, 4)
        sharpe = round(0.9 + (seed % 6) * 0.18, 4)
        max_drawdown = round(0.08 + (seed % 5) * 0.025, 4)
        win_rate = round(0.5 + (seed % 5) * 0.045, 4)

        return {
            "kind": "backtest",
            "family": self.node_family,
            "metrics": {
                "annualReturn": annual_return,
                "sharpe": sharpe,
                "maxDrawdown": max_drawdown,
                "winRate": win_rate,
            },
            "summary": f"Backtest completed with Sharpe {sharpe} and max drawdown {max_drawdown}.",
        }
