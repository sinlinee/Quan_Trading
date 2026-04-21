"""AI endpoints for graph generation and prediction review."""

from flask import Blueprint, current_app, jsonify, request


ai_bp = Blueprint("ai", __name__)


@ai_bp.post("/api/ai/graph/generate")
def generate_graph():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].generate_graph(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    status_code = 200 if result.get("valid") else 400
    return jsonify(result), status_code


@ai_bp.post("/api/ai/graph/validate")
def validate_ai_graph():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].validate_graph(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    status_code = 200 if result.get("valid") else 400
    return jsonify(result), status_code


@ai_bp.post("/api/ai/graph/repair")
def repair_ai_graph():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].repair_graph(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)


@ai_bp.post("/api/ai/analyze")
def analyze_graph():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].analyze_graph(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)


@ai_bp.post("/api/ai/prediction/review")
@ai_bp.post("/api/ai/prediction/news-review")
def review_prediction_with_news():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].review_prediction_with_news(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)


@ai_bp.post("/api/ai/news")
def get_symbol_news():
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["ai"].get_symbol_news(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)
