"""Health endpoints for service and market-data provider status."""

from flask import Blueprint, current_app, jsonify


health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health():
    """Return service runtime and market-data provider status."""
    services = current_app.extensions["services"]
    runtime_config = current_app.config["RUNTIME_CONFIG"]
    provider_status = services["market"].healthcheck()
    ai_status = services["ai"].healthcheck() if "ai" in services else {"llmConfigured": False}
    paper_status = services["paper"].healthcheck() if "paper" in services else {"enabled": False}
    database_engine = current_app.extensions["db_engine"]
    database_driver = database_engine.url.drivername
    database_status = "ok"
    if database_driver.startswith("sqlite"):
        database_status = "sqlite_fallback"

    degraded_conditions = [
        not provider_status.get("connected", False),
        not ai_status.get("llmConfigured", False),
        not ai_status.get("news", {}).get("configured", False),
    ]
    status = "ok" if not any(degraded_conditions) else "degraded"
    return jsonify(
        {
            "status": status,
            "service": "dag-quant-backend",
            "database": {
                "status": database_status,
                "driver": database_driver,
            },
            "runtime": {
                "host": runtime_config.host,
                "port": runtime_config.port,
                "debug": runtime_config.debug,
            },
            "marketData": provider_status,
            "ai": ai_status,
            "paperTrading": paper_status,
        }
    )
