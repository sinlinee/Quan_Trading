"""Model catalog, training, and prediction endpoints."""

from flask import Blueprint, current_app, jsonify, request


model_bp = Blueprint("model", __name__)


@model_bp.get("/api/algorithms")
def algorithms():
    """Return the list of currently supported algorithms."""
    algorithms_data = current_app.extensions["services"]["algorithms"].list_algorithms()
    return jsonify({"algorithms": algorithms_data})


@model_bp.post("/api/models/train")
def train_model():
    """Run a basic model-training task."""
    payload = request.get_json(silent=True) or {}
    task_service = current_app.extensions["services"]["tasks"]
    task = task_service.create_task(
        task_type="model_train",
        payload={
            "algorithm": payload.get("algorithm", "linear"),
            "symbol": payload.get("symbol"),
        },
    )

    try:
        result = current_app.extensions["services"]["models"].train_model(payload)
        task_service.complete_task(task["id"], result)
    except ValueError as exc:
        task_service.fail_task(task["id"], str(exc))
        return jsonify({"error": str(exc), "taskId": task["id"]}), 400
    except Exception as exc:
        task_service.fail_task(task["id"], str(exc))
        return jsonify({"error": str(exc), "taskId": task["id"]}), 500

    return jsonify({"taskId": task["id"], "result": result})


@model_bp.post("/api/models/predict")
@model_bp.post("/api/predict")
def predict_model():
    """Return a prediction result from graph payload or a trained model id."""
    payload = request.get_json(silent=True) or {}

    try:
        result = current_app.extensions["services"]["models"].predict(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(result)
