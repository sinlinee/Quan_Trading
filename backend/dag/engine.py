"""作用：按照 DAG 顺序执行节点，并汇总每个节点的输出结果。"""

from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from nodes.base import NodeContext


class GraphExecutionEngine:
    """执行已通过校验的图结构。"""

    def __init__(self, registry):
        self._registry = registry

    def run(self, graph, execution_order):
        """按拓扑顺序执行整张图并返回运行摘要。"""
        started_at = perf_counter()
        run_id = f"run_{uuid4().hex[:12]}"
        graph_summary = {
            "nodeCount": len(graph["nodes"]),
            "edgeCount": len(graph["edges"]),
        }
        context = NodeContext(
            run_id=run_id,
            execution_order=list(execution_order),
            graph_summary=graph_summary,
        )

        nodes_by_id = {node["id"]: node for node in graph["nodes"]}
        incoming_edges = {}
        for edge in graph["edges"]:
            incoming_edges.setdefault(edge["target"], []).append(edge)

        outputs = {}
        steps = []

        for node_id in execution_order:
            node = nodes_by_id[node_id]
            handler = self._registry.get(node["type"])
            node_started_at = perf_counter()
            input_payload = {}

            for index, edge in enumerate(
                sorted(
                    incoming_edges.get(node_id, []),
                    key=lambda item: (item["source"], item.get("input") or ""),
                ),
                start=1,
            ):
                input_key = edge.get("input") or f"input_{index}"
                input_payload[input_key] = outputs[edge["source"]]

            output = handler.execute(node=node, inputs=input_payload, context=context)
            outputs[node_id] = output
            steps.append(
                {
                    "nodeId": node_id,
                    "nodeType": node["type"],
                    "label": node["label"],
                    "timingMs": int((perf_counter() - node_started_at) * 1000),
                    "output": output,
                }
            )

        timing_ms = int((perf_counter() - started_at) * 1000)
        return {
            "runId": run_id,
            "status": "completed",
            "startedAt": datetime.now(timezone.utc).isoformat(),
            "timingMs": timing_ms,
            "executionOrder": execution_order,
            "summary": graph_summary,
            "steps": steps,
            "outputs": outputs,
        }
