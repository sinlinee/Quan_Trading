"""Register all Flask blueprints."""

from api.ai import ai_bp
from api.backtest import backtest_bp
from api.data import data_bp
from api.graph import graph_bp
from api.health import health_bp
from api.market import market_bp
from api.model import model_bp
from api.paper import paper_bp
from api.tasks import tasks_bp


def register_blueprints(app):
    """Attach all API blueprints to the Flask app instance."""
    for blueprint in (
        health_bp,
        market_bp,
        data_bp,
        model_bp,
        graph_bp,
        ai_bp,
        backtest_bp,
        paper_bp,
        tasks_bp,
    ):
        app.register_blueprint(blueprint)
