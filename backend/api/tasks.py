"""作用：提供基础任务查询接口，方便前端轮询运行状态。"""

from flask import Blueprint, current_app, jsonify


tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.get("/api/tasks/<task_id>")
def get_task(task_id):
    """返回内存任务仓库中的任务状态。"""
    task = current_app.extensions["services"]["tasks"].get_task(task_id)
    if not task:
        return jsonify({"error": f"Task '{task_id}' not found"}), 404
    return jsonify(task)
