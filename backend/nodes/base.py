"""作用：定义 DAG 节点执行器通用上下文、基类与稳定数值工具。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeContext:
    """描述一次图执行过程中的全局上下文。"""

    run_id: str
    execution_order: list
    graph_summary: dict


class BaseNodeHandler:
    """所有节点执行器的统一基类。"""

    node_family = "generic"

    def execute(self, node, inputs, context):
        """执行节点逻辑并返回节点输出。"""
        raise NotImplementedError

    def _stable_seed(self, *parts):
        """根据节点信息生成稳定种子，避免使用随机数。"""
        text = "|".join(str(part) for part in parts)
        return sum((index + 1) * ord(char) for index, char in enumerate(text))
