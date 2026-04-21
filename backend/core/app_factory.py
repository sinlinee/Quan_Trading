"""Create the Flask application and wire runtime services."""

from flask import Flask, jsonify
from flask_cors import CORS

from api import register_blueprints
from core.settings import load_runtime_config
from data.news import FinanceNewsService
from database.base import create_db_engine, create_session_factory
from database.bootstrap import init_database
from database.repositories import MarketDataRepository, PaperTradingRepository, TrainedModelRepository
from services.algorithm_service import AlgorithmService
from services.ai_service import AiService
from services.backtest_service import BacktestService
from services.graph_service import GraphService
from services.market_service import MarketService
from services.model_service import ModelService
from services.model_storage_service import ModelStorageService
from services.paper_service import PaperService
from services.snapshot_service import SnapshotService
from services.task_service import TaskService
from data.get_data import StockDataService


def create_app():
    """Create and initialize the Flask application."""
    runtime_config = load_runtime_config()
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    app.config["RUNTIME_CONFIG"] = runtime_config

    CORS(app)

    engine = create_db_engine(echo=runtime_config.sqlalchemy_echo)
    init_database(engine)
    session_factory = create_session_factory(engine)

    market_repository = MarketDataRepository(session_factory=session_factory)
    model_repository = TrainedModelRepository(session_factory=session_factory)
    paper_repository = PaperTradingRepository(session_factory=session_factory)
    stock_data_service = StockDataService(repository=market_repository)
    algorithm_service = AlgorithmService()
    market_service = MarketService(stock_data_service=stock_data_service)
    model_storage = ModelStorageService()
    task_service = TaskService()
    snapshot_service = SnapshotService()
    graph_service = GraphService(tasks=task_service, snapshot_service=snapshot_service)
    paper_service = PaperService(repository=paper_repository, market_service=market_service)
    news_service = FinanceNewsService()

    app.extensions["db_engine"] = engine
    app.extensions["db_session_factory"] = session_factory
    app.extensions["services"] = {
        "algorithms": algorithm_service,
        "market": market_service,
        "models": ModelService(
            algorithm_service=algorithm_service,
            market_service=market_service,
            model_repository=model_repository,
            model_storage=model_storage,
        ),
        "ai": AiService(news_service=news_service),
        "backtest": BacktestService(),
        "tasks": task_service,
        "graph": graph_service,
        "paper": paper_service,
        "snapshot": snapshot_service,
    }

    register_blueprints(app)

    @app.get("/")
    def index():
        return jsonify(
            {
                "service": "dag-quant-backend",
                "status": "ok",
                "message": "Backend is ready. Use the /api/* endpoints to interact with the service.",
            }
        )

    return app
