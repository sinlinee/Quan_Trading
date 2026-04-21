"""Market-data API endpoints."""

from flask import Blueprint, current_app, jsonify, request

from data.get_data import MarketDataError


market_bp = Blueprint("market", __name__)


@market_bp.get("/api/market-data")
def market_data():
    """Return historical market data for a symbol and optional date range."""
    symbol = request.args.get("symbol", "").strip()
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    limit = request.args.get("limit", 200)
    period = request.args.get("period", "day")
    adjust = request.args.get("adjust", "none")

    if not symbol:
        return jsonify({"error": "Query parameter 'symbol' is required"}), 400

    try:
        result = current_app.extensions["services"]["market"].get_market_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            period=period,
            adjust=adjust,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MarketDataError as exc:
        return jsonify({"error": str(exc)}), 502
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)
