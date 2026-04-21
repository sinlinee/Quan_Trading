"""作用：管理内存态任务与运行记录，支撑任务查询和运行回放。"""

from copy import deepcopy
from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4


def _utc_now_iso():
    """生成统一的 UTC 时间字符串。"""
    return datetime.now(timezone.utc).isoformat()


class TaskService:
    """提供线程安全的任务与运行记录存储。"""

    def __init__(self):
        self._tasks = {}
        self._runs = {}
        self._lock = Lock()

    def create_task(self, task_type, payload=None):
        """创建一个待执行的任务记录。"""
        task_id = f"task_{uuid4().hex[:12]}"
        task = {
            "id": task_id,
            "type": task_type,
            "status": "running",
            "createdAt": _utc_now_iso(),
            "updatedAt": _utc_now_iso(),
            "payload": deepcopy(payload or {}),
            "result": None,
            "error": None,
        }

        with self._lock:
            self._tasks[task_id] = task

        return deepcopy(task)

    def complete_task(self, task_id, result):
        """将任务状态更新为成功完成。"""
        with self._lock:
            task = self._tasks[task_id]
            task["status"] = "completed"
            task["updatedAt"] = _utc_now_iso()
            task["result"] = deepcopy(result)
        return deepcopy(task)

    def fail_task(self, task_id, error):
        """将任务状态更新为失败。"""
        with self._lock:
            task = self._tasks[task_id]
            task["status"] = "failed"
            task["updatedAt"] = _utc_now_iso()
            task["error"] = str(error)
        return deepcopy(task)

    def get_task(self, task_id):
        """读取任务详情。"""
        with self._lock:
            task = self._tasks.get(task_id)
        return deepcopy(task) if task else None

    def save_run(self, run_id, run_payload):
        """保存一次图执行结果。"""
        payload = deepcopy(run_payload)
        payload["savedAt"] = _utc_now_iso()
        with self._lock:
            self._runs[run_id] = payload
        return deepcopy(payload)

    def get_run(self, run_id):
        """读取一次图运行记录。"""
        with self._lock:
            run_record = self._runs.get(run_id)
        return deepcopy(run_record) if run_record else None
