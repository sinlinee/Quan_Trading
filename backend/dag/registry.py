"""作用：维护 DAG 节点类型到执行器实例的注册关系。"""

from nodes.backtest_nodes import BacktestNode
from nodes.data_nodes import MarketDataNode
from nodes.feature_nodes import FeatureEngineeringNode
from nodes.paper_nodes import PaperTradeNode
from nodes.predict_nodes import PredictionNode
from nodes.risk_nodes import RiskControlNode
from nodes.train_nodes import ModelTrainingNode


class NodeRegistry:
    """负责注册、查询和校验节点执行器。"""

    def __init__(self):
        self._handlers = {}

    def register(self, node_type, handler):
        """为某个节点类型注册执行器。"""
        self._handlers[str(node_type).strip().lower()] = handler

    def supports(self, node_type):
        """判断某个节点类型是否已注册。"""
        return str(node_type).strip().lower() in self._handlers

    def get(self, node_type):
        """根据节点类型读取执行器。"""
        normalized_type = str(node_type).strip().lower()
        handler = self._handlers.get(normalized_type)
        if not handler:
            raise KeyError(f"No handler registered for node type: {node_type}")
        return handler

    def supported_types(self):
        """返回所有可用节点类型。"""
        return sorted(self._handlers.keys())


def build_default_registry():
    """构建适用于当前基础后端的默认节点注册表。"""
    registry = NodeRegistry()

    market_data_node = MarketDataNode()
    feature_node = FeatureEngineeringNode()
    model_training_node = ModelTrainingNode()
    prediction_node = PredictionNode()
    risk_node = RiskControlNode()
    backtest_node = BacktestNode()
    paper_node = PaperTradeNode()

    for node_type in ("marketdata", "market_data", "data_input", "market", "alternativedata", "alternative_data"):
        registry.register(node_type, market_data_node)

    for node_type in (
        "fundamental",
        "momentum",
        "meanreversion",
        "mean_reversion",
        "feature",
        "feature_engineering",
        "label",
        "split",
    ):
        registry.register(node_type, feature_node)

    for node_type in (
        "linear",
        "random_forest",
        "rf",
        "xgboost",
        "xgb",
        "lightgbm",
        "lstm",
        "train_model",
    ):
        registry.register(node_type, model_training_node)

    for node_type in (
        "signal",
        "predict",
        "signal_to_order",
        "signaltoorder",
        "scoresignal",
        "order_executor",
        "orderexecutor",
    ):
        registry.register(node_type, prediction_node)

    for node_type in (
        "risk",
        "risk_control",
        "risk_guard",
        "riskguard",
        "portfolio",
        "portfolio_build",
        "account_snapshot",
        "accountsnapshot",
        "position_manager",
        "positionmanager",
    ):
        registry.register(node_type, risk_node)

    for node_type in ("backtest", "backtest_report"):
        registry.register(node_type, backtest_node)

    for node_type in (
        "paper_trade",
        "papertrade",
        "paper_account",
        "paperaccount",
        "paper_executor",
        "paperexecutor",
        "trade_log",
        "tradelog",
    ):
        registry.register(node_type, paper_node)

    return registry
