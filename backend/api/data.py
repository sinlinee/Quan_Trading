"""Data-oriented endpoints used by graph nodes and inspectors."""

from flask import Blueprint, current_app, jsonify, request

from data.get_data import MarketDataError


data_bp = Blueprint("data", __name__)


@data_bp.post("/api/data/market/resolve")
def resolve_market_data():
    """Resolve market data for a node-style payload and return preview rows."""
    payload = request.get_json(silent=True) or {}
    params = payload.get("params") if isinstance(payload, dict) else None
    params = params if isinstance(params, dict) else {}

    symbol = str(params.get("symbol") or payload.get("symbol") or "").strip()
    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    try:
        result = current_app.extensions["services"]["market"].get_market_data(
            symbol=symbol,
            start_date=params.get("startDate") or payload.get("startDate"),
            end_date=params.get("endDate") or payload.get("endDate"),
            limit=params.get("window") or payload.get("limit", 120),
            period=params.get("period") or payload.get("period", "day"),
            adjust=params.get("adjust") or payload.get("adjust", "none"),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MarketDataError as exc:
        return jsonify({"error": str(exc)}), 502
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(
        {
            **result,
            "preview": result["data"][-20:],
        }
    )
