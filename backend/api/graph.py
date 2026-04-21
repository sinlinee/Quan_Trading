"""作用：提供 DAG 图校验、执行与运行记录查询接口。"""

from flask import Blueprint, current_app, jsonify, request


graph_bp = Blueprint("graph", __name__)


@graph_bp.post("/api/graph/validate")
def validate_graph():
    """校验图结构是否合法并返回执行顺序。"""
    payload = request.get_json(silent=True) or {}
    result = current_app.extensions["services"]["graph"].validate_graph(payload)
    status_code = 200 if result["valid"] else 400
    return jsonify(result), status_code


@graph_bp.post("/api/graph/run")
def run_graph():
    """按 DAG 顺序执行图中的节点。"""
    payload = request.get_json(silent=True) or {}
    result = current_app.extensions["services"]["graph"].run_graph(payload)
    status_code = 200 if result["ok"] else 400
    return jsonify(result), status_code


@graph_bp.get("/api/runs/<run_id>")
def get_run(run_id):
    """根据运行 ID 返回历史执行结果。"""
    run_record = current_app.extensions["services"]["graph"].get_run(run_id)
    if not run_record:
        return jsonify({"error": f"Run '{run_id}' not found"}), 404
    return jsonify(run_record)
