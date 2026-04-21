"""Best-effort graph repair helpers for AI-generated strategies."""

from copy import deepcopy


class RepairEngine:
    """Apply safe, minimal graph repairs without rewriting the whole graph."""

    def repair(self, payload, validation):
        graph = deepcopy(validation.get("graph") or payload.get("graph") or payload)
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        known_ids = {str(node.get("id")) for node in nodes if isinstance(node, dict)}

        repaired_edges = []
        seen_pairs = set()
        removed_edges = []

        for edge in edges:
            source = str(edge.get("source", edge.get("from", ""))).strip()
            target = str(edge.get("target", edge.get("to", ""))).strip()
            if not source or not target or source == target:
                removed_edges.append(edge)
                continue
            if source not in known_ids or target not in known_ids:
                removed_edges.append(edge)
                continue
            pair = (source, target)
            if pair in seen_pairs:
                removed_edges.append(edge)
                continue
            seen_pairs.add(pair)
            repaired_edges.append(
                {
                    "id": str(edge.get("id") or f"{source}->{target}"),
                    "source": source,
                    "target": target,
                    "input": edge.get("input"),
                }
            )

        graph["edges"] = repaired_edges
        return {
            "graph": graph,
            "removedEdges": removed_edges,
            "summary": {
                "removedEdgeCount": len(removed_edges),
                "nodeCount": len(nodes),
                "edgeCount": len(repaired_edges),
            },
        }
