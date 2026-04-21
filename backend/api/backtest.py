"""作用：提供基础回测执行接口。"""

from flask import Blueprint, current_app, jsonify, request


backtest_bp = Blueprint("backtest", __name__)


@backtest_bp.post("/api/backtest/run")
def run_backtest():
    """执行一次基础回测并返回关键指标。"""
    payload = request.get_json(silent=True) or {}
    task_service = current_app.extensions["services"]["tasks"]
    task = task_service.create_task(task_type="backtest_run", payload={})

    try:
        result = current_app.extensions["services"]["backtest"].run_backtest(payload)
        task_service.complete_task(task["id"], result)
    except ValueError as exc:
        task_service.fail_task(task["id"], str(exc))
        return jsonify({"error": str(exc), "taskId": task["id"]}), 400
    except Exception as exc:
        task_service.fail_task(task["id"], str(exc))
        return jsonify({"error": str(exc), "taskId": task["id"]}), 500

    return jsonify({"taskId": task["id"], "result": result})
