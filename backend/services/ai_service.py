"""AI service for DAG generation, validation, and prediction review."""

from __future__ import annotations

from collections import Counter
import json
import os

from agents.factor_agent import FactorAgent
from agents.strategy_copilot import StrategyCopilot
from agents.strategy_reviewer import StrategyReviewer
from core.settings import ensure_runtime_env_loaded
from dag.registry import build_default_registry
from data.news import FinanceNewsService
from graph_guard.repair_engine import RepairEngine
from graph_guard.semantic_validator import SemanticValidator
from graph_guard.validator import GraphValidator


ensure_runtime_env_loaded()


class AiService:
    """Entry point for AI-related backend workflows."""

    _COMMON_NEWS_ALIASES = {
        "AAPL": ["Apple", "Apple Inc", "苹果", "苹果公司"],
        "MSFT": ["Microsoft", "微软", "微软公司"],
        "NVDA": ["NVIDIA", "英伟达"],
        "TSLA": ["Tesla", "特斯拉"],
        "AMZN": ["Amazon", "亚马逊"],
        "GOOGL": ["Google", "Alphabet", "谷歌"],
        "META": ["Meta", "Facebook", "脸书"],
        "SBUX": ["Starbucks", "星巴克"],
        "BABA": ["Alibaba", "阿里巴巴"],
        "PDD": ["PDD", "拼多多"],
        "JD": ["JD", "京东"],
        "BIDU": ["Baidu", "百度"],
        "NIO": ["NIO", "蔚来"],
        "600519.SH": ["贵州茅台", "茅台", "600519"],
        "000858.SZ": ["五粮液", "000858"],
        "300750.SZ": ["宁德时代", "300750", "CATL"],
        "002594.SZ": ["比亚迪", "002594", "BYD"],
        "000333.SZ": ["美的集团", "美的", "000333"],
        "601318.SH": ["中国平安", "平安", "601318"],
        "600036.SH": ["招商银行", "招行", "600036"],
        "601899.SH": ["紫金矿业", "601899"],
    }

    def __init__(self, registry=None, news_service=None):
        self._registry = registry or build_default_registry()
        self._graph_validator = GraphValidator(self._registry)
        self._semantic_validator = SemanticValidator()
        self._repair_engine = RepairEngine()
        self._copilot = StrategyCopilot()
        self._reviewer = StrategyReviewer()
        self._factor_agent = FactorAgent()
        self._news_service = news_service or FinanceNewsService()

    def analyze_graph(self, payload):
        graph = payload.get("graph") if isinstance(payload, dict) else None
        prompt = str(payload.get("prompt", "")).strip() if isinstance(payload, dict) else ""
        if not isinstance(graph, dict):
            raise ValueError("Request payload must include a 'graph' object.")

        validation = self.validate_graph({"graph": graph})
        normalized_graph = validation.get("graph", {"nodes": [], "edges": []})
        nodes = normalized_graph.get("nodes", [])
        edges = normalized_graph.get("edges", [])
        family_counter = Counter(
            str(node.get("family") or self._factor_agent.infer_family(node.get("type"))).strip().lower()
            for node in nodes
            if isinstance(node, dict)
        )

        table = []
        if not nodes:
            table.append(
                self._row(
                    "structure",
                    "The graph is empty.",
                    "Start with a market-data node, then add factor, model, signal, and backtest nodes.",
                    "high",
                )
            )
        else:
            if not self._has_family(family_counter, {"data"}):
                table.append(
                    self._row(
                        "data",
                        "The graph is missing a market-data entry node.",
                        "Add MarketData or AlternativeData as the upstream source.",
                        "high",
                    )
                )
            if not self._has_family(family_counter, {"feature"}):
                table.append(
                    self._row(
                        "feature",
                        "The graph is missing factor or feature engineering nodes.",
                        "Add Momentum, Fundamental, or MeanReversion before the model node.",
                        "high",
                    )
                )
            if not self._has_family(family_counter, {"model"}):
                table.append(
                    self._row(
                        "model",
                        "The graph has no model-training node.",
                        "Add Linear, Random_Forest, XGBoost, LightGBM, or LSTM.",
                        "high",
                    )
                )
            if not self._has_family(family_counter, {"signal"}):
                table.append(
                    self._row(
                        "signal",
                        "The graph has no signal conversion node.",
                        "Map model outputs into Signal or ScoreSignal.",
                        "medium",
                    )
                )
            if not self._has_family(family_counter, {"backtest"}):
                table.append(
                    self._row(
                        "backtest",
                        "The graph is missing a backtest node.",
                        "Add Backtest to close the research loop.",
                        "medium",
                    )
                )
            if validation.get("errors"):
                table.append(
                    self._row(
                        "validation",
                        "; ".join(validation["errors"]),
                        "Fix the invalid node types, ids, and edges before execution.",
                        "high",
                    )
                )
            elif validation.get("warnings"):
                table.append(
                    self._row(
                        "warnings",
                        "; ".join(validation["warnings"]),
                        "Resolve isolated nodes and semantic gaps before running the graph.",
                        "medium",
                    )
                )

        if not table:
            table.append(
                self._row(
                    "overall",
                    "The graph already forms a basic quant strategy loop.",
                    "Next step: refine node parameters and connect prediction output to paper trading or backtesting.",
                    "low",
                )
            )

        agent_hooks = [
            "Generate a first-pass DAG from a natural-language strategy requirement.",
            "Validate the generated DAG before sending it back to the frontend.",
            "Fuse model prediction output with recent finance news for a structured return estimate.",
        ]
        if prompt:
            agent_hooks.insert(0, f"Current user objective: {prompt}")

        return {
            "provider": "heuristic-analysis",
            "llmReady": self._llm_is_configured(),
            "summary": self._build_analysis_summary(nodes, edges, table),
            "table": table,
            "agentHooks": agent_hooks,
            "validation": validation,
        }

    def generate_graph(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Request payload must be a JSON object.")

        prompt = str(payload.get("prompt", "")).strip()
        if not prompt:
            raise ValueError("prompt is required")

        supported_types = self._registry.supported_types()
        node_catalog = self._factor_agent.build_node_catalog(supported_types)
        family_lookup = self._factor_agent.build_family_lookup(supported_types)
        llm_request = self._copilot.build_generation_request(prompt, node_catalog, supported_types)
        raw_response, provider = self._generate_llm_json(
            system_prompt=llm_request["systemPrompt"],
            user_prompt=llm_request["userPrompt"],
        )

        generated = self._copilot.normalize_graph_response(raw_response, family_lookup=family_lookup)
        validation = self.validate_graph({"graph": generated["graph"]})
        graph = self._enrich_graph_families(validation.get("graph", generated["graph"]), family_lookup)

        return {
            "provider": provider,
            "mode": "llm",
            "prompt": prompt,
            "llmRequest": llm_request,
            "graph": graph,
            "summary": generated.get("summary") or f"Generated graph with {len(graph['nodes'])} nodes.",
            "factorSuggestions": self._factor_agent.suggest(prompt)["factors"],
            "validation": {
                **validation,
                "graph": graph,
            },
            "valid": validation.get("valid", False),
        }

    def review_prediction_with_news(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Request payload must be a JSON object.")

        symbol = str(payload.get("symbol") or "").strip().upper()
        if not symbol:
            raise ValueError("symbol is required")

        prediction = self._extract_prediction_input(payload)
        news_limit = max(1, min(int(payload.get("newsLimit", 5)), 10))
        news_query_plan = self._build_news_query_plan(payload, symbol)
        news_search = self._news_service.search_recent_news(
            keywords=news_query_plan["queryCandidates"],
            limit=news_limit,
        )
        news_context = {
            "requestedQuery": news_query_plan["requestedQuery"],
            "queryCandidates": news_search["queryCandidates"],
            "matchedKeywords": news_search["matchedKeywords"],
            "matched": news_search["matched"],
            "totalFetched": news_search["totalFetched"],
        }
        news_items = news_search["items"]
        llm_request = self._reviewer.build_prediction_review_request(symbol, prediction, news_items, news_context)
        raw_response, provider = self._generate_llm_json(
            system_prompt=llm_request["systemPrompt"],
            user_prompt=llm_request["userPrompt"],
        )
        assessment = self._reviewer.normalize_prediction_review(raw_response, prediction)

        return {
            "provider": provider,
            "mode": "llm",
            "symbol": symbol,
            "llmRequest": llm_request,
            "predictionInput": prediction,
            "newsSearch": news_context,
            "news": news_items,
            "assessment": assessment,
            "value": assessment["predictedReturn"],
        }

    def get_symbol_news(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Request payload must be a JSON object.")

        symbol = str(payload.get("symbol") or "").strip().upper()
        if not symbol:
            raise ValueError("symbol is required")

        news_limit = max(1, min(int(payload.get("limit", 8)), 20))
        news_query_plan = self._build_news_query_plan(payload, symbol)
        news_search = self._news_service.search_recent_news(
            keywords=news_query_plan["queryCandidates"],
            limit=news_limit,
        )
        return {
            "symbol": symbol,
            "requestedQuery": news_query_plan["requestedQuery"],
            "queryCandidates": news_search["queryCandidates"],
            "matchedKeywords": news_search["matchedKeywords"],
            "matched": news_search["matched"],
            "totalFetched": news_search["totalFetched"],
            "news": news_search["items"],
        }

    def validate_graph(self, payload):
        structural = self._graph_validator.validate(payload)
        semantic = self._semantic_validator.validate(structural)
        merged_errors = list(structural.get("errors", [])) + list(semantic.get("errors", []))
        merged_warnings = list(structural.get("warnings", [])) + list(semantic.get("warnings", []))
        graph = self._enrich_graph_families(structural.get("graph", {"nodes": [], "edges": []}))
        return {
            **structural,
            "graph": graph,
            "valid": structural.get("valid", False) and semantic.get("valid", True),
            "errors": merged_errors,
            "warnings": merged_warnings,
            "semantic": semantic,
        }

    def repair_graph(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Request payload must be a JSON object.")

        validation = self.validate_graph(payload)
        repaired = self._repair_engine.repair(payload, validation)
        repaired_validation = self.validate_graph({"graph": repaired["graph"]})
        return {
            "provider": "repair-engine",
            "inputValidation": validation,
            "repaired": repaired,
            "validation": repaired_validation,
        }

    def healthcheck(self):
        """Return non-network status for AI-related dependencies."""
        provider = os.getenv("LLM_PROVIDER", "mock").strip().lower() or "mock"
        model = os.getenv("LLM_MODEL", "").strip()
        news_status = (
            self._news_service.healthcheck()
            if hasattr(self._news_service, "healthcheck")
            else {"provider": "unknown", "configured": False}
        )
        return {
            "provider": provider,
            "model": model,
            "llmConfigured": self._llm_is_configured(),
            "baseUrl": self._resolve_llm_base_url(provider) if provider in {"openai", "openai_compatible", "deepseek"} else None,
            "news": news_status,
        }

    def _extract_prediction_input(self, payload):
        prediction = payload.get("prediction") if isinstance(payload.get("prediction"), dict) else {}
        predicted_return = prediction.get("predictedReturn", payload.get("predictedReturn"))
        if predicted_return is None:
            raise ValueError("predictedReturn is required, either at the top level or inside 'prediction'.")

        confidence = prediction.get("confidence", payload.get("confidence", 0.5))
        signal = prediction.get("signal", payload.get("signal", "HOLD"))
        return {
            "predictedReturn": self._normalize_return_value(predicted_return),
            "confidence": round(max(0.0, min(1.0, float(confidence))), 4),
            "signal": str(signal or "HOLD").strip().upper(),
        }

    def _generate_llm_json(self, system_prompt, user_prompt):
        if not self._llm_is_configured():
            raise RuntimeError("LLM is not configured. Set provider, model, and API key before calling AI endpoints.")
        response_payload = self._call_llm_json(system_prompt=system_prompt, user_prompt=user_prompt)
        provider = os.getenv("LLM_PROVIDER", "openai").strip().lower() or "openai"
        return response_payload, provider

    def _llm_is_configured(self):
        provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()
        api_key = self._resolve_llm_api_key(provider)
        model = os.getenv("LLM_MODEL", "").strip()
        return provider in {"openai", "openai_compatible", "deepseek"} and bool(api_key) and bool(model)

    def _call_llm_json(self, system_prompt, user_prompt):
        provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()
        api_key = self._resolve_llm_api_key(provider)
        model = os.getenv("LLM_MODEL", "").strip()
        base_url = self._resolve_llm_base_url(provider)
        timeout_sec = max(5, int(os.getenv("LLM_TIMEOUT_SEC", "30")))
        openai_client = self._build_openai_client(api_key=api_key, base_url=base_url, timeout_sec=timeout_sec)
        completion = openai_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            stream=False,
        )
        content = completion.choices[0].message.content
        return self._parse_llm_json(content)

    def _build_openai_client(self, api_key, base_url, timeout_sec):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "The OpenAI SDK is not installed. Install it with `pip install openai` in the runtime environment."
            ) from exc

        return OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_sec,
        )

    def _resolve_llm_api_key(self, provider):
        if provider == "deepseek":
            return os.getenv("DEEPSEEK_API_KEY", "").strip() or os.getenv("LLM_API_KEY", "").strip()
        return os.getenv("LLM_API_KEY", "").strip()

    def _resolve_llm_base_url(self, provider):
        if provider == "deepseek":
            return os.getenv("LLM_BASE_URL", "https://api.deepseek.com").rstrip("/")
        return os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")

    def _parse_llm_json(self, content):
        if isinstance(content, list):
            fragments = []
            for item in content:
                if isinstance(item, dict):
                    if "text" in item:
                        fragments.append(str(item["text"]))
                    elif item.get("type") == "text" and "text" in item:
                        fragments.append(str(item["text"]))
                else:
                    fragments.append(str(item))
            text = "".join(fragments).strip()
        else:
            text = str(content or "").strip()

        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) >= 3:
                text = "\n".join(lines[1:-1]).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                return json.loads(text[start:end + 1])
            raise

    def _enrich_graph_families(self, graph, family_lookup=None):
        if not isinstance(graph, dict):
            return {"nodes": [], "edges": []}

        family_lookup = family_lookup or self._factor_agent.build_family_lookup(self._registry.supported_types())
        nodes = []
        for node in graph.get("nodes", []):
            if not isinstance(node, dict):
                continue
            node_type = str(node.get("type") or "").strip()
            family = str(node.get("family") or family_lookup.get(node_type.lower(), "")).strip() or None
            nodes.append({**node, "family": family})
        return {
            "nodes": nodes,
            "edges": list(graph.get("edges", [])),
        }

    def _normalize_return_value(self, value):
        normalized = float(value)
        if abs(normalized) > 1:
            normalized = normalized / 100.0
        return round(normalized, 6)

    def _build_news_query_plan(self, payload, symbol):
        requested_query = str(payload.get("newsQuery") or "").strip()
        candidates = []
        seen = set()

        def add_candidate(value):
            text = str(value or "").strip()
            if not text:
                return
            lowered = text.lower()
            if lowered in seen:
                return
            seen.add(lowered)
            candidates.append(text)

        for value in self._expand_candidate_values(requested_query):
            add_candidate(value)

        for field in ("companyName", "stockName", "name"):
            for value in self._expand_candidate_values(payload.get(field)):
                add_candidate(value)

        for field in ("aliases", "companyAliases", "newsAliases"):
            for value in self._expand_candidate_values(payload.get(field)):
                add_candidate(value)

        for value in self._symbol_query_candidates(symbol):
            add_candidate(value)

        for value in self._builtin_news_aliases(symbol):
            add_candidate(value)

        return {
            "requestedQuery": requested_query or None,
            "queryCandidates": candidates,
        }

    def _expand_candidate_values(self, raw_value):
        if raw_value is None:
            return []
        if isinstance(raw_value, (list, tuple, set)):
            values = list(raw_value)
        else:
            values = [raw_value]

        expanded = []
        for value in values:
            text = str(value or "").strip()
            if not text:
                continue
            parts = [segment.strip() for segment in text.replace("，", ",").replace(";", ",").split(",")]
            expanded.extend(part for part in parts if part)
        return expanded

    def _symbol_query_candidates(self, symbol):
        normalized = str(symbol or "").strip().upper()
        if not normalized:
            return []

        candidates = [normalized]
        compact = normalized.replace(" ", "")
        if "." in compact:
            left, right = compact.split(".", 1)
            if left in {"SH", "SZ", "BJ"} and right:
                candidates.append(right)
            elif right in {"SH", "SZ", "BJ"} and left:
                candidates.append(left)
        elif compact[:2] in {"SH", "SZ", "BJ"} and len(compact) > 2:
            candidates.append(compact[2:])
        return candidates

    def _builtin_news_aliases(self, symbol):
        normalized = str(symbol or "").strip().upper()
        candidates = []
        aliases = self._COMMON_NEWS_ALIASES.get(normalized, [])
        if aliases:
            candidates.extend(aliases)

        compact = normalized.replace(" ", "")
        if compact[:2] in {"SH", "SZ", "BJ"} and len(compact) > 2:
            aliases = self._COMMON_NEWS_ALIASES.get(f"{compact[2:]}.{compact[:2]}", [])
            candidates.extend(aliases)
        elif "." in compact:
            left, right = compact.split(".", 1)
            if left in {"SH", "SZ", "BJ"}:
                aliases = self._COMMON_NEWS_ALIASES.get(f"{right}.{left}", [])
                candidates.extend(aliases)
        elif compact.isdigit():
            for key, values in self._COMMON_NEWS_ALIASES.items():
                if key.startswith(f"{compact}."):
                    candidates.extend(values)
        return candidates

    def _has_family(self, family_counter, keys):
        return any(family_counter.get(key, 0) > 0 for key in keys)

    def _row(self, category, finding, recommendation, priority):
        return {
            "category": category,
            "finding": finding,
            "recommendation": recommendation,
            "priority": priority,
        }

    def _build_analysis_summary(self, nodes, edges, table):
        priority_counter = Counter(str(row.get("priority") or "").lower() for row in table)
        return (
            f"Graph has {len(nodes)} nodes and {len(edges)} edges. "
            f"High priority findings: {priority_counter.get('high', 0)}. "
            f"Medium priority findings: {priority_counter.get('medium', 0)}."
        )
