"""作用：维护模型算法目录，并提供算法别名与元数据查询。"""


class AlgorithmService:
    """集中管理当前后端支持的算法列表。"""

    def __init__(self):
        self._aliases = {
            "xgb": "xgboost",
            "rf": "random_forest",
        }
        self._algorithms = [
            {
                "id": "linear",
                "name": "Linear Regression",
                "family": "ml",
                "description": "线性基线模型，适合作为量化预测起点。",
            },
            {
                "id": "random_forest",
                "name": "Random Forest",
                "family": "tree",
                "description": "适合非线性特征关系建模的树模型。",
            },
            {
                "id": "xgboost",
                "name": "XGBoost",
                "family": "boosting",
                "description": "适合做结构化特征评分与收益预测。",
            },
            {
                "id": "lightgbm",
                "name": "LightGBM",
                "family": "boosting",
                "description": "训练效率较高，适合快速实验迭代。",
            },
            {
                "id": "lstm",
                "name": "LSTM",
                "family": "deep-learning",
                "description": "适合后续扩展时序深度学习能力。",
            },
        ]
        self._algorithm_map = {algorithm["id"]: algorithm for algorithm in self._algorithms}

    def normalize_algorithm_id(self, algorithm_id):
        """将别名统一映射为标准算法 ID。"""
        raw_id = str(algorithm_id or "linear").strip().lower()
        return self._aliases.get(raw_id, raw_id)

    def list_algorithms(self):
        """返回算法清单副本，避免外部修改内部状态。"""
        return [dict(algorithm) for algorithm in self._algorithms]

    def get_algorithm(self, algorithm_id):
        """根据算法 ID 或别名返回算法元数据。"""
        normalized_id = self.normalize_algorithm_id(algorithm_id)
        algorithm = self._algorithm_map.get(normalized_id)
        return dict(algorithm) if algorithm else None

    def require_algorithm(self, algorithm_id):
        """在算法不存在时抛出明确异常。"""
        algorithm = self.get_algorithm(algorithm_id)
        if not algorithm:
            raise ValueError(f"Unsupported algorithm: {algorithm_id}")
        return algorithm
