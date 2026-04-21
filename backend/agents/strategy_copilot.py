"""Prompt builder for natural-language strategy to DAG generation."""

from __future__ import annotations

from copy import deepcopy


class StrategyCopilot:
    """Build prompts and normalize structured DAG responses."""

    def build_generation_request(self, prompt, node_catalog, supported_types):
        text = str(prompt or "").strip()
        if not text:
            raise ValueError("prompt is required")

        catalog_lines = []
        for family, node_types in node_catalog.items():
            catalog_lines.append(f"- {family}: {', '.join(node_types)}")

        schema_text = (
            '{'
            '"graph":{'
            '"nodes":[{"id":"node_x","type":"MarketData","label":"Market Data","params":{},"ui":{"x":80,"y":120}}],'
            '"edges":[{"id":"edge_1","source":"node_a","target":"node_b"}]'
            '},'
            '"summary":"one sentence"'
            '}'
        )
        system_prompt = (
            "You are a quantitative trading workflow planner. "
            "Convert the user's natural-language strategy request into a strict DAG JSON object. "
            "Return JSON only. Do not wrap the answer in markdown."
        )
        user_prompt = (
            "Build a directed acyclic graph for the strategy request below.\n"
            "Hard rules:\n"
            "1. Output must follow this JSON schema exactly:\n"
            f"{schema_text}\n"
            "2. Use only the supported node types listed below.\n"
            "3. Graph must be a valid DAG with unique node ids and valid edges.\n"
            "4. Include at least one data node and one model-related or signal-related path.\n"
            "5. Keep node labels concise.\n"
            "6. Use left-to-right UI coordinates with increasing x values.\n"
            "Supported node types by family:\n"
            f"{chr(10).join(catalog_lines)}\n"
            f"Flat supported type list: {', '.join(supported_types)}\n"
            f"User strategy request: {text}"
        )
        return {
            "prompt": text,
            "systemPrompt": system_prompt,
            "userPrompt": user_prompt,
        }

    def normalize_graph_response(self, payload, family_lookup=None):
        if not isinstance(payload, dict):
            raise ValueError("LLM response must be a JSON object.")

        graph = payload.get("graph") if isinstance(payload.get("graph"), dict) else payload
        if not isinstance(graph, dict):
            raise ValueError("LLM response must include a 'graph' object.")

        raw_nodes = graph.get("nodes", [])
        raw_edges = graph.get("edges", [])
        if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
            raise ValueError("'graph.nodes' and 'graph.edges' must both be arrays.")

        family_lookup = family_lookup or {}
        normalized_nodes = []
        for index, node in enumerate(raw_nodes, start=1):
            if not isinstance(node, dict):
                raise ValueError("Each graph node must be an object.")

            node_type = str(node.get("type") or "").strip()
            node_id = str(node.get("id") or f"node_{index}").strip()
            if not node_type:
                raise ValueError(f"Node '{node_id or index}' is missing 'type'.")

            family = str(node.get("family") or family_lookup.get(node_type.lower(), "")).strip()
            normalized_nodes.append(
                {
                    "id": node_id,
                    "type": node_type,
                    "label": str(node.get("label") or node_type).strip(),
                    "family": family or None,
                    "params": node.get("params") if isinstance(node.get("params"), dict) else {},
                    "ui": node.get("ui") if isinstance(node.get("ui"), dict) else {},
                }
            )

        normalized_edges = []
        for index, edge in enumerate(raw_edges, start=1):
            if not isinstance(edge, dict):
                raise ValueError("Each graph edge must be an object.")

            source = str(edge.get("source", edge.get("from", ""))).strip()
            target = str(edge.get("target", edge.get("to", ""))).strip()
            if not source or not target:
                raise ValueError("Each edge must contain both source and target node ids.")

            normalized_edges.append(
                {
                    "id": str(edge.get("id") or f"edge_{index}").strip(),
                    "source": source,
                    "target": target,
                }
            )

        return {
            "graph": {
                "nodes": normalized_nodes,
                "edges": normalized_edges,
            },
            "summary": str(payload.get("summary") or "").strip(),
        }

    def build_mock_response(self, prompt, family_lookup=None):
        text = str(prompt or "").strip()
        lower_text = text.lower()

        feature_type = "Momentum"
        feature_label = "Momentum Factor"
        if "macd" in lower_text:
            feature_label = "MACD Factor"
        elif "rsi" in lower_text:
            feature_label = "RSI Factor"
        elif "mean reversion" in lower_text or "pair" in lower_text:
            feature_type = "MeanReversion"
            feature_label = "Mean Reversion"

        model_type = "Random_Forest"
        if "xgboost" in lower_text or "xgb" in lower_text:
            model_type = "XGBoost"
        elif "lightgbm" in lower_text:
            model_type = "LightGBM"
        elif "linear" in lower_text:
            model_type = "Linear"
        elif "lstm" in lower_text:
            model_type = "LSTM"

        graph = {
            "nodes": [
                {"id": "node_market", "type": "MarketData", "label": "Market Data", "params": {}, "ui": {"x": 80, "y": 160}},
                {"id": "node_feature", "type": feature_type, "label": feature_label, "params": {}, "ui": {"x": 300, "y": 160}},
                {"id": "node_model", "type": model_type, "label": model_type.replace("_", " "), "params": {}, "ui": {"x": 520, "y": 160}},
                {"id": "node_signal", "type": "Signal", "label": "Signal", "params": {}, "ui": {"x": 740, "y": 160}},
                {"id": "node_backtest", "type": "Backtest", "label": "Backtest", "params": {}, "ui": {"x": 960, "y": 160}},
            ],
            "edges": [
                {"id": "edge_1", "source": "node_market", "target": "node_feature"},
                {"id": "edge_2", "source": "node_feature", "target": "node_model"},
                {"id": "edge_3", "source": "node_model", "target": "node_signal"},
                {"id": "edge_4", "source": "node_signal", "target": "node_backtest"},
            ],
        }
        normalized = self.normalize_graph_response({"graph": graph}, family_lookup=family_lookup)
        return {
            "graph": deepcopy(normalized["graph"]),
            "summary": f"Fallback mock graph generated for: {text or 'strategy request'}",
        }
