"""Paper-trading endpoints for local simulated execution."""

from flask import Blueprint, current_app, jsonify, request


paper_bp = Blueprint("paper", __name__)


@paper_bp.post("/api/paper/start")
def start_paper_session():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].start_session(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/stop")
def stop_paper_session():
    try:
        result = current_app.extensions["services"]["paper"].stop_session()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/account/reset")
def reset_paper_account():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].reset_account(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.get("/api/paper/account")
def get_paper_account():
    try:
        result = current_app.extensions["services"]["paper"].get_account()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.get("/api/paper/positions")
def get_paper_positions():
    try:
        result = current_app.extensions["services"]["paper"].get_positions()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"positions": result})


@paper_bp.get("/api/paper/orders")
def get_paper_orders():
    try:
        result = current_app.extensions["services"]["paper"].get_orders()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"orders": result})


@paper_bp.get("/api/paper/trades")
def get_paper_trades():
    try:
        result = current_app.extensions["services"]["paper"].get_trades()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"trades": result})


@paper_bp.post("/api/paper/order")
def submit_paper_order():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].submit_order(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/run")
def run_paper_strategy():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].run_strategy(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/mark-to-market")
def mark_to_market():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].mark_to_market(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/auto-refresh/start")
def start_paper_auto_refresh():
    payload = request.get_json(silent=True) or {}
    try:
        result = current_app.extensions["services"]["paper"].start_auto_refresh(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.post("/api/paper/auto-refresh/stop")
def stop_paper_auto_refresh():
    try:
        result = current_app.extensions["services"]["paper"].stop_auto_refresh()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@paper_bp.get("/api/paper/auto-refresh")
def get_paper_auto_refresh():
    result = current_app.extensions["services"]["paper"].get_auto_refresh_status()
    return jsonify(result)


@paper_bp.get("/api/paper/session/<session_id>")
def get_paper_session(session_id):
    try:
        result = current_app.extensions["services"]["paper"].get_session(session_id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify(result)
