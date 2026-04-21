"""作用：串联图校验、执行和运行记录保存，是 DAG 接口的服务入口。"""

from dag.engine import GraphExecutionEngine
from dag.registry import build_default_registry
from graph_guard.semantic_validator import SemanticValidator
from graph_guard.validator import GraphValidator


class GraphService:
    """负责图结构相关的校验、执行和结果查询。"""

    def __init__(self, tasks, snapshot_service=None):
        self._tasks = tasks
        self._registry = build_default_registry()
        self._validator = GraphValidator(self._registry)
        self._semantic_validator = SemanticValidator()
        self._engine = GraphExecutionEngine(self._registry)
        self._snapshot_service = snapshot_service

    def validate_graph(self, payload):
        """校验图结构是否可执行。"""
        structural = self._validator.validate(payload)
        semantic = self._semantic_validator.validate(structural)
        structural["semantic"] = semantic
        structural["warnings"] = list(structural.get("warnings", [])) + list(semantic.get("warnings", []))
        structural["errors"] = list(structural.get("errors", [])) + list(semantic.get("errors", []))
        structural["valid"] = structural.get("valid", False) and semantic.get("valid", True)
        return structural

    def run_graph(self, payload):
        """执行一张通过校验的策略图。"""
        validation = self.validate_graph(payload)
        if not validation["valid"]:
            return {
                "ok": False,
                "error": "Graph validation failed",
                "validation": validation,
            }

        task = self._tasks.create_task(
            task_type="graph_run",
            payload=validation["summary"],
        )

        try:
            execution_result = self._engine.run(
                graph=validation["graph"],
                execution_order=validation["executionOrder"],
            )
            snapshot = None
            if self._snapshot_service is not None:
                snapshot = self._snapshot_service.save_graph_run(
                    run_id=execution_result["runId"],
                    graph=validation["graph"],
                    validation=validation,
                    execution_result=execution_result,
                )
            self._tasks.complete_task(
                task["id"],
                {
                    "runId": execution_result["runId"],
                    "summary": execution_result["summary"],
                },
            )
            self._tasks.save_run(
                execution_result["runId"],
                {
                    "runId": execution_result["runId"],
                    "validation": validation,
                    "result": execution_result,
                    "snapshot": snapshot,
                },
            )
            return {
                "ok": True,
                "taskId": task["id"],
                "runId": execution_result["runId"],
                "validation": validation,
                "result": execution_result,
                "snapshot": snapshot,
            }
        except Exception as exc:
            self._tasks.fail_task(task["id"], str(exc))
            return {
                "ok": False,
                "taskId": task["id"],
                "error": str(exc),
                "validation": validation,
            }

    def get_run(self, run_id):
        """查询某次图运行记录。"""
        return self._tasks.get_run(run_id)
