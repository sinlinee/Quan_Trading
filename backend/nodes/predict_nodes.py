"""作用：实现信号、风控和组合构建类节点的基础执行逻辑。"""

from nodes.base import BaseNodeHandler


class PredictionNode(BaseNodeHandler):
    """生成信号评分、置信度和组合侧结果摘要。"""

    node_family = "prediction"

    def execute(self, node, inputs, context):
        seed = self._stable_seed(node["id"], node["type"], len(inputs))
        avg_validation = 0.68

        if inputs:
            scores = [
                value.get("metrics", {}).get("validationScore", 0.68)
                for value in inputs.values()
                if isinstance(value, dict)
            ]
            if scores:
                avg_validation = sum(scores) / len(scores)

        confidence = round(min(0.95, max(0.35, avg_validation + (seed % 4) * 0.03)), 4)
        predicted_return = round(0.002 + confidence * 0.008 - (seed % 3) * 0.0008, 6)

        if predicted_return > 0.004:
            signal = "BUY"
        elif predicted_return < -0.001:
            signal = "SELL"
        else:
            signal = "HOLD"

        holdings = max(5, 12 + seed % 8)

        return {
            "kind": "prediction",
            "family": self.node_family,
            "signal": signal,
            "predictedReturn": predicted_return,
            "confidence": confidence,
            "holdings": holdings,
            "summary": f"{node['label']} produced a {signal} signal with {confidence:.2%} confidence.",
        }
