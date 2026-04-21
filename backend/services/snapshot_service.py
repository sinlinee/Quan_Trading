"""Run snapshot persistence helpers for graph executions."""

from __future__ import annotations

from pathlib import Path
import json


class SnapshotService:
    """Persist graph execution snapshots under backend/artifacts/runs."""

    def __init__(self, base_dir=None):
        self._base_dir = Path(base_dir or Path(__file__).resolve().parents[1] / "artifacts" / "runs")
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def build_run_dir(self, run_id):
        """Return the local artifact directory for a run id."""
        run_dir = self._base_dir / str(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        return run_dir

    def save_graph_run(self, run_id, graph, validation, execution_result):
        """Write a minimal strategy snapshot to disk and return saved file paths."""
        run_dir = self.build_run_dir(run_id)

        graph_path = self._write_json(run_dir / "graph.json", graph)
        params_path = self._write_json(
            run_dir / "params.json",
            {
                "runId": run_id,
                "nodeCount": len(graph.get("nodes", [])),
                "edgeCount": len(graph.get("edges", [])),
                "executionOrder": validation.get("executionOrder", []),
            },
        )
        metrics_path = self._write_json(
            run_dir / "metrics.json",
            {
                "summary": execution_result.get("summary", {}),
                "timingMs": execution_result.get("timingMs"),
                "status": execution_result.get("status"),
            },
        )
        result_path = self._write_json(run_dir / "result.json", execution_result)

        return {
            "runDir": str(run_dir),
            "files": {
                "graph": graph_path,
                "params": params_path,
                "metrics": metrics_path,
                "result": result_path,
            },
        }

    def _write_json(self, path, payload):
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return str(path)
