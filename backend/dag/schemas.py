"""作用：定义图结构的标准化、校验和执行顺序推导逻辑。"""

from collections import Counter, deque


class GraphValidationError(ValueError):
    """表示图结构不合法的异常。"""


def _as_graph_payload(payload):
    """兼容接收 raw graph 或带 graph 字段的请求体。"""
    if isinstance(payload, dict) and "graph" in payload and isinstance(payload["graph"], dict):
        return payload["graph"]
    if isinstance(payload, dict):
        return payload
    raise GraphValidationError("Graph payload must be a JSON object.")


def normalize_graph(payload):
    """将前端图结构统一整理为标准格式。"""
    raw_graph = _as_graph_payload(payload)
    raw_nodes = raw_graph.get("nodes", [])
    raw_edges = raw_graph.get("edges", [])

    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        raise GraphValidationError("'nodes' and 'edges' must both be arrays.")

    nodes = []
    for item in raw_nodes:
        if not isinstance(item, dict):
            raise GraphValidationError("Each node must be an object.")
        node_id = str(item.get("id", "")).strip()
        node_type = str(item.get("type", "")).strip()
        if not node_id:
            raise GraphValidationError("Every node must contain a non-empty 'id'.")
        if not node_type:
            raise GraphValidationError(f"Node '{node_id}' is missing 'type'.")
        nodes.append(
            {
                "id": node_id,
                "type": node_type,
                "label": str(item.get("label") or node_type).strip(),
                "family": str(item.get("family") or "").strip() or None,
                "params": item.get("params") if isinstance(item.get("params"), dict) else {},
                "ui": item.get("ui") if isinstance(item.get("ui"), dict) else {},
            }
        )

    edges = []
    for item in raw_edges:
        if not isinstance(item, dict):
            raise GraphValidationError("Each edge must be an object.")
        source = str(item.get("source", item.get("from", ""))).strip()
        target = str(item.get("target", item.get("to", ""))).strip()
        if not source or not target:
            raise GraphValidationError("Each edge must contain both source and target node ids.")
        edges.append(
            {
                "id": str(item.get("id") or f"{source}->{target}"),
                "source": source,
                "target": target,
                "input": str(item.get("input", item.get("targetHandle", ""))).strip() or None,
            }
        )

    return {"nodes": nodes, "edges": edges}


def build_execution_order(graph):
    """根据边关系生成 DAG 拓扑排序结果。"""
    adjacency = {node["id"]: [] for node in graph["nodes"]}
    indegree = {node["id"]: 0 for node in graph["nodes"]}

    for edge in graph["edges"]:
        adjacency[edge["source"]].append(edge["target"])
        indegree[edge["target"]] += 1

    queue = deque(sorted(node_id for node_id, degree in indegree.items() if degree == 0))
    execution_order = []

    while queue:
        node_id = queue.popleft()
        execution_order.append(node_id)
        for target in sorted(adjacency[node_id]):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)

    if len(execution_order) != len(graph["nodes"]):
        raise GraphValidationError("Graph contains a cycle and cannot be executed as a DAG.")

    return execution_order


def validate_graph_payload(payload, registry):
    """对图结构做完整校验，并返回标准化结果与执行顺序。"""
    errors = []
    warnings = []
    execution_order = []

    try:
        graph = normalize_graph(payload)
    except GraphValidationError as exc:
        return {
            "valid": False,
            "errors": [str(exc)],
            "warnings": [],
            "graph": {"nodes": [], "edges": []},
            "executionOrder": [],
            "summary": {"nodeCount": 0, "edgeCount": 0, "nodeTypes": []},
        }

    nodes = graph["nodes"]
    edges = graph["edges"]
    node_ids = [node["id"] for node in nodes]
    node_type_counter = Counter(node["type"] for node in nodes)

    if not nodes:
        errors.append("Graph must contain at least one node.")

    duplicate_nodes = [node_id for node_id, count in Counter(node_ids).items() if count > 1]
    if duplicate_nodes:
        errors.append(f"Duplicate node ids found: {', '.join(sorted(duplicate_nodes))}")

    known_node_ids = set(node_ids)
    for node in nodes:
        if not registry.supports(node["type"]):
            errors.append(f"Unsupported node type: {node['type']}")

    for edge in edges:
        if edge["source"] not in known_node_ids:
            errors.append(f"Edge source '{edge['source']}' does not exist.")
        if edge["target"] not in known_node_ids:
            errors.append(f"Edge target '{edge['target']}' does not exist.")
        if edge["source"] == edge["target"]:
            errors.append(f"Node '{edge['source']}' cannot connect to itself.")

    if not errors:
        try:
            execution_order = build_execution_order(graph)
        except GraphValidationError as exc:
            errors.append(str(exc))

    incoming = Counter(edge["target"] for edge in edges)
    outgoing = Counter(edge["source"] for edge in edges)
    isolated_nodes = [
        node["id"]
        for node in nodes
        if incoming[node["id"]] == 0 and outgoing[node["id"]] == 0
    ]

    if len(nodes) > 1 and isolated_nodes:
        warnings.append(
            "Isolated nodes found and will execute independently: "
            + ", ".join(sorted(isolated_nodes))
        )

    summary = {
        "nodeCount": len(nodes),
        "edgeCount": len(edges),
        "nodeTypes": sorted(node_type_counter.keys()),
    }

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "graph": graph,
        "executionOrder": execution_order,
        "summary": summary,
    }
