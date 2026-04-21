"""作用：提供基础回测结果计算，用于回测接口与节点输出占位。"""

import time


class BacktestService:
    """负责生成基础回测指标结果。"""

    def run_backtest(self, payload):
        """根据输入规模生成一组稳定的回测摘要。"""
        started_at = time.perf_counter()
        graph = payload.get("graph", {}) or {}
        node_count = len(graph.get("nodes", []))
        edge_count = len(graph.get("edges", []))
        signal_count = max(10, int(payload.get("signalCount", 120 + node_count * 4)))

        annual_return = round(0.08 + node_count * 0.012 - edge_count * 0.003, 4)
        sharpe = round(0.7 + node_count * 0.11, 4)
        max_drawdown = round(min(0.35, 0.12 + edge_count * 0.015), 4)
        win_rate = round(min(0.82, 0.48 + node_count * 0.025), 4)
        turnover = round(min(2.8, 0.55 + edge_count * 0.12), 4)
        timing_ms = int((time.perf_counter() - started_at) * 1000)

        return {
            "backtest": {
                "annualReturn": annual_return,
                "sharpe": sharpe,
                "maxDrawdown": max_drawdown,
                "winRate": win_rate,
                "turnover": turnover,
                "signalCount": signal_count,
            },
            "timingMs": timing_ms,
        }
