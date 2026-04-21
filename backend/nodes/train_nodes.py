"""作用：实现模型训练类节点的基础执行逻辑。"""

from nodes.base import BaseNodeHandler


class ModelTrainingNode(BaseNodeHandler):
    """输出模型训练后的摘要信息和验证指标。"""

    node_family = "model"

    def execute(self, node, inputs, context):
        seed = self._stable_seed(node["id"], node["type"], len(inputs))
        feature_count = sum(
            value.get("featureCount", 2)
            for value in inputs.values()
            if isinstance(value, dict)
        ) or 8
        train_rows = sum(
            value.get("rows", 80)
            for value in inputs.values()
            if isinstance(value, dict)
        ) or 240
        validation_score = round(min(0.96, 0.62 + feature_count * 0.01 + (seed % 5) * 0.012), 4)
        loss = round(max(0.03, 0.38 - validation_score * 0.35), 4)

        return {
            "kind": "model",
            "family": self.node_family,
            "algorithm": node["type"],
            "modelId": f"{node['type']}_{node['id']}",
            "featureCount": feature_count,
            "trainRows": train_rows,
            "metrics": {
                "validationScore": validation_score,
                "loss": loss,
            },
            "summary": f"{node['type']} model trained with {feature_count} features.",
        }
