# Backend Postman 测试说明

本文档说明当前后端各个接口如何用 Postman 测试，以及预计返回什么。

适用目录：`E:\Repository\Quan_Trading`

## 1. 启动后端

### 1.1 安装依赖

在仓库根目录或 `backend` 目录执行：

```powershell
cd E:\Repository\Quan_Trading\backend
python -m pip install -r requirements.txt
```

当前 `requirements.txt` 至少包含：

- `Flask`
- `flask-cors`
- `SQLAlchemy`
- `psycopg2-binary`
- `scikit-learn`

### 1.2 数据库说明

当前后端支持两种模式：

- 已配置 PostgreSQL 环境变量时，优先使用 PostgreSQL
- 未配置 PostgreSQL 时，自动回退到本地 SQLite

如果你只是本地演示，直接启动即可，不一定要先配 PostgreSQL。

### 1.3 启动服务

```powershell
cd E:\Repository\Quan_Trading\backend
python main.py
```

默认地址通常是：

```text
http://127.0.0.1:5000
```

## 2. Postman 通用配置

### 2.1 Base URL

建议在 Postman 里建一个环境变量：

- `base_url = http://127.0.0.1:5000`

后续请求都写成：

```text
{{base_url}}/api/...
```

### 2.2 Headers

对所有 `POST` 请求，建议加：

```text
Content-Type: application/json
```

### 2.3 判定成功的基本标准

- HTTP 状态码是 `200`
- 或者接口约定的成功结构里有：
  - `status = ok`
  - `ok = true`
  - `taskId`
  - `result`

## 3. Health

### 3.1 GET `/api/health`

### Postman 配置

- Method: `GET`
- URL: `{{base_url}}/api/health`

### 预计成功返回

```json
{
  "status": "ok",
  "service": "dag-quant-backend",
  "database": {
    "status": "sqlite_fallback",
    "driver": "sqlite"
  },
  "runtime": {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": true
  },
  "marketData": {
    "configured": true,
    "connected": true,
    "provider": "eastmoney",
    "mode": "external_http",
    "symbolProbe": "000001.SZ"
  },
  "paperTrading": {
    "enabled": true
  }
}
```

### 说明

- `database.status` 可能是：
  - `ok`
  - `sqlite_fallback`
- `marketData.connected` 如果网络或上游不可达，可能是 `false`
- 即使上游不可达，接口本身也可能返回 `200`

## 4. Market Data

### 4.1 GET `/api/market-data`

### Postman 配置

- Method: `GET`
- URL:

```text
{{base_url}}/api/market-data?symbol=000001.SZ&limit=30&period=day&adjust=none
```

### 关键参数

- `symbol` 必填，例如：
  - `000001.SZ`
  - `600519.SH`
  - `AAPL` 不一定适配当前东方财富逻辑，建议先测 A 股代码
- `start_date` 可选，格式 `YYYY-MM-DD`
- `end_date` 可选，格式 `YYYY-MM-DD`
- `limit` 可选
- `period` 可选，建议先用 `day`
- `adjust` 可选，建议先用 `none`

### 预计成功返回

```json
{
  "symbol": "000001.SZ",
  "name": "平安银行",
  "count": 30,
  "source": "database",
  "upstream": "eastmoney",
  "period": "day",
  "adjust": "none",
  "secid": "0.000001",
  "savedRows": 30,
  "data": [
    {
      "trade_date": "2026-04-01",
      "symbol": "000001.SZ",
      "open": 10.1,
      "high": 10.3,
      "low": 10.0,
      "close": 10.2,
      "volume": 1234567,
      "amount": 12345678,
      "amplitude": 2.1,
      "change_pct": 1.5,
      "change": 0.15,
      "turnover_rate": 0.8
    }
  ]
}
```

### 常见失败返回

缺少 `symbol`：

```json
{
  "error": "Query parameter 'symbol' is required"
}
```

上游数据源失败：

```json
{
  "error": "Eastmoney request failed ..."
}
```

## 5. Data Resolve

### 5.1 POST `/api/data/market/resolve`

这个接口适合模拟节点面板里的数据预览。

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/data/market/resolve`
- Body -> raw -> JSON

```json
{
  "params": {
    "symbol": "000001.SZ",
    "window": 60,
    "period": "day",
    "adjust": "none"
  }
}
```

### 预计成功返回

```json
{
  "symbol": "000001.SZ",
  "name": "平安银行",
  "count": 60,
  "source": "database",
  "upstream": "eastmoney",
  "period": "day",
  "adjust": "none",
  "secid": "0.000001",
  "savedRows": 60,
  "data": [...],
  "preview": [...]
}
```

### 说明

- `preview` 一般是最后 20 条数据
- 如果只需要做节点预览，先测这个接口最方便

## 6. Algorithm Catalog

### 6.1 GET `/api/algorithms`

### Postman 配置

- Method: `GET`
- URL: `{{base_url}}/api/algorithms`

### 预计成功返回

```json
{
  "algorithms": [
    {
      "id": "linear",
      "name": "Linear Regression",
      "family": "ml",
      "description": "线性基线模型，适合作为量化预测起点。"
    },
    {
      "id": "random_forest",
      "name": "Random Forest",
      "family": "tree",
      "description": "适合非线性特征关系建模的树模型。"
    }
  ]
}
```

## 7. Model Train

### 7.1 POST `/api/models/train`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/models/train`
- Body -> raw -> JSON

最小可用示例：

```json
{
  "symbol": "000001.SZ",
  "algorithm": "linear",
  "limit": 240,
  "targetDays": 1,
  "period": "day",
  "adjust": "none"
}
```

随机森林示例：

```json
{
  "symbol": "000001.SZ",
  "algorithm": "random_forest",
  "limit": 240,
  "targetDays": 1,
  "nEstimators": 200,
  "maxDepth": 6
}
```

### 预计成功返回

```json
{
  "taskId": "task_xxx",
  "result": {
    "algorithm": {
      "id": "linear",
      "name": "Linear Regression",
      "family": "ml",
      "description": "线性基线模型，适合作为量化预测起点。"
    },
    "modelId": "model_linear_000001.SZ_1710000000",
    "symbol": "000001.SZ",
    "dataset": {
      "sampleCount": 100,
      "featureCount": 5,
      "featureColumns": [
        "return_1d",
        "range_pct",
        "volume_change_1d",
        "ma5_gap",
        "ma10_gap"
      ],
      "targetDays": 1,
      "period": "day",
      "adjust": "none"
    },
    "metrics": {
      "validationScore": 0.8,
      "rmse": 0.02,
      "r2": 0.1
    },
    "artifactPath": "E:\\...\\backend\\artifacts\\models\\xxx.joblib",
    "timingMs": 123
  }
}
```

### 常见失败返回

缺少 symbol：

```json
{
  "error": "symbol is required for model training",
  "taskId": "task_xxx"
}
```

用暂不支持训练的算法：

```json
{
  "error": "Algorithm 'xgboost' is listed but not trainable yet. Use 'linear' or 'random_forest'.",
  "taskId": "task_xxx"
}
```

## 8. Model Predict

### 8.1 POST `/api/models/predict`

### 方式 A：基于已训练模型预测

先调用一次 `/api/models/train`，拿到 `modelId`。

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/models/predict`
- Body -> raw -> JSON

```json
{
  "modelId": "替换成训练返回的 modelId",
  "symbol": "000001.SZ",
  "limit": 120
}
```

### 预计成功返回

```json
{
  "algorithm": "linear",
  "algorithmMeta": {
    "id": "linear",
    "name": "Linear Regression",
    "family": "ml",
    "description": "线性基线模型，适合作为量化预测起点。"
  },
  "modelId": "model_linear_...",
  "symbol": "000001.SZ",
  "prediction": {
    "signal": "HOLD",
    "predictedReturn": 0.0012,
    "predictedPrice": 10.35,
    "confidence": 0.63
  },
  "latestClose": 10.33,
  "timingMs": 45
}
```

### 方式 B：不传 modelId，走启发式预测

### Postman 配置

```json
{
  "algorithm": "random_forest",
  "graph": {
    "nodes": [
      { "id": "n1", "type": "marketdata", "label": "行情输入" },
      { "id": "n2", "type": "momentum", "label": "动量因子" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" }
    ]
  },
  "focusNodeId": "n2"
}
```

### 预计成功返回

```json
{
  "algorithm": "random_forest",
  "algorithmMeta": {
    "id": "random_forest",
    "name": "Random Forest",
    "family": "tree",
    "description": "适合非线性特征关系建模的树模型。"
  },
  "focusNodeId": "n2",
  "prediction": {
    "signal": "BUY",
    "predictedReturn": 0.005,
    "predictedPrice": 103.5,
    "confidence": 0.61
  },
  "timingMs": 10
}
```

### 兼容接口

以下地址等价：

- `POST /api/models/predict`
- `POST /api/predict`

## 9. Graph Validate

### 9.1 POST `/api/graph/validate`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/graph/validate`
- Body -> raw -> JSON

```json
{
  "graph": {
    "nodes": [
      { "id": "n1", "type": "marketdata", "label": "行情输入" },
      { "id": "n2", "type": "momentum", "label": "动量因子" },
      { "id": "n3", "type": "random_forest", "label": "RF" },
      { "id": "n4", "type": "signal", "label": "交易信号" },
      { "id": "n5", "type": "backtest", "label": "回测" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" },
      { "source": "n2", "target": "n3" },
      { "source": "n3", "target": "n4" },
      { "source": "n4", "target": "n5" }
    ]
  }
}
```

### 预计成功返回

```json
{
  "valid": true,
  "errors": [],
  "warnings": [],
  "graph": {
    "nodes": [...],
    "edges": [...]
  },
  "executionOrder": ["n1", "n2", "n3", "n4", "n5"],
  "summary": {
    "nodeCount": 5,
    "edgeCount": 4,
    "nodeTypes": ["backtest", "marketdata", "momentum", "random_forest", "signal"]
  },
  "semantic": {
    "valid": true,
    "errors": [],
    "warnings": []
  }
}
```

### 预计失败返回

状态码一般是 `400`。

例如非法节点类型：

```json
{
  "valid": false,
  "errors": [
    "Unsupported node type: unknown_node"
  ],
  "warnings": [],
  "graph": {...},
  "executionOrder": [],
  "summary": {...}
}
```

## 10. Graph Run

### 10.1 POST `/api/graph/run`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/graph/run`
- Body 使用和 `/api/graph/validate` 一样

### 预计成功返回

```json
{
  "ok": true,
  "taskId": "task_xxx",
  "runId": "run_xxx",
  "validation": {
    "valid": true
  },
  "result": {
    "runId": "run_xxx",
    "status": "completed",
    "startedAt": "2026-04-20T00:00:00+00:00",
    "timingMs": 30,
    "executionOrder": ["n1", "n2", "n3", "n4", "n5"],
    "summary": {
      "nodeCount": 5,
      "edgeCount": 4
    },
    "steps": [
      {
        "nodeId": "n1",
        "nodeType": "marketdata",
        "label": "行情输入",
        "timingMs": 3,
        "output": {
          "kind": "dataframe",
          "summary": "..."
        }
      }
    ],
    "outputs": {
      "n1": {...}
    }
  },
  "snapshot": {
    "runDir": "E:\\...\\backend\\artifacts\\runs\\run_xxx",
    "files": {
      "graph": "E:\\...\\graph.json",
      "params": "E:\\...\\params.json",
      "metrics": "E:\\...\\metrics.json",
      "result": "E:\\...\\result.json"
    }
  }
}
```

### 预计失败返回

如果图校验不通过：

```json
{
  "ok": false,
  "error": "Graph validation failed",
  "validation": {
    "valid": false,
    "errors": [...]
  }
}
```

## 11. Run Query

### 11.1 GET `/api/runs/{run_id}`

先执行 `/api/graph/run`，拿到 `runId`。

### Postman 配置

- Method: `GET`
- URL: `{{base_url}}/api/runs/替换成runId`

### 预计成功返回

```json
{
  "runId": "run_xxx",
  "validation": {...},
  "result": {...},
  "snapshot": {...},
  "savedAt": "2026-04-20T00:00:00+00:00"
}
```

### 预计失败返回

```json
{
  "error": "Run 'run_xxx' not found"
}
```

## 12. AI Analyze

### 12.1 POST `/api/ai/analyze`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/ai/analyze`
- Body -> raw -> JSON

```json
{
  "prompt": "请检查当前策略是否具备训练-预测-回测闭环",
  "graph": {
    "nodes": [
      { "id": "n1", "type": "marketdata", "label": "行情输入" },
      { "id": "n2", "type": "momentum", "label": "动量因子" },
      { "id": "n3", "type": "random_forest", "label": "RF" },
      { "id": "n4", "type": "signal", "label": "交易信号" },
      { "id": "n5", "type": "backtest", "label": "回测" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" },
      { "source": "n2", "target": "n3" },
      { "source": "n3", "target": "n4" },
      { "source": "n4", "target": "n5" }
    ]
  }
}
```

### 预计成功返回

```json
{
  "provider": "mock-heuristic",
  "llmReady": true,
  "summary": "当前策略图包含 5 个节点、4 条边，其中高优先级建议 0 条，中优先级建议 1 条。",
  "table": [
    {
      "category": "风险控制",
      "finding": "图中还没有组合构建或风险控制节点。",
      "recommendation": "在信号节点后补风险控制或组合构建节点。",
      "priority": "中"
    }
  ],
  "agentHooks": [
    "当前分析目标：请检查当前策略是否具备训练-预测-回测闭环",
    "根据自然语言目标自动生成初始节点草图"
  ]
}
```ok，依照后端接口和设计更改前端节点流和画布等。现在的前端问题是太复杂。我们这么设计：左侧为股票，右侧为财经新闻，中间节点流画布。中下册为浮动的用于对接llm的 
  搜索栏（用于自然语言生成节点流）。（具体可查看根目录下的design.jpg，谷歌金融的设计）节点做成一个可隐藏式的抽屉，分类放不同节点（比如算法节点有xgboost/lstm  
  等）。点击预测后财经新闻淡出，换成预测结果（K线和明天的详细内容）。然后模拟交易不要做成节点，而是开关。去掉前后端的mock。

## 13. AI Graph Generate

### 13.1 POST `/api/ai/graph/generate`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/ai/graph/generate`
- Body -> raw -> JSON

```json
{
  "prompt": "生成MACD+RandomForest策略"
}
```

### 预计成功返回

```json
{
  "provider": "heuristic-copilot",
  "prompt": "生成MACD+RandomForest策略",
  "graph": {
    "nodes": [...],
    "edges": [...]
  },
  "summary": "已根据提示生成一张包含 5 个节点的基础策略图。",
  "review": {
    "summary": "策略图包含 5 个节点、4 条边。",
    "highlights": [
      "已生成基础研究闭环。"
    ]
  },
  "factorSuggestions": [
    "macd",
    "momentum",
    "fundamental"
  ],
  "validation": {
    "valid": true,
    "errors": [],
    "warnings": []
  }
}
```

## 14. AI Graph Validate

### 14.1 POST `/api/ai/graph/validate`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/ai/graph/validate`
- Body 和 `/api/graph/validate` 一样

### 预计成功返回

结构和 `/api/graph/validate` 类似，但更强调 AI 图的结构和语义问题：

```json
{
  "valid": true,
  "errors": [],
  "warnings": [],
  "graph": {...},
  "executionOrder": [...],
  "summary": {...},
  "semantic": {
    "valid": true,
    "errors": [],
    "warnings": []
  }
}
```

## 15. AI Graph Repair

### 15.1 POST `/api/ai/graph/repair`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/ai/graph/repair`
- Body -> raw -> JSON

示例，故意放一个错误边：

```json
{
  "graph": {
    "nodes": [
      { "id": "n1", "type": "marketdata", "label": "行情输入" },
      { "id": "n2", "type": "momentum", "label": "动量因子" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" },
      { "source": "n1", "target": "n1" }
    ]
  }
}
```

### 预计成功返回

```json
{
  "provider": "repair-engine",
  "inputValidation": {
    "valid": false,
    "errors": [...]
  },
  "repaired": {
    "graph": {
      "nodes": [...],
      "edges": [
        { "id": "n1->n2", "source": "n1", "target": "n2", "input": null }
      ]
    },
    "removedEdges": [
      { "source": "n1", "target": "n1" }
    ],
    "summary": {
      "removedEdgeCount": 1,
      "nodeCount": 2,
      "edgeCount": 1
    }
  },
  "validation": {
    "valid": true,
    "errors": [],
    "warnings": []
  }
}
```

## 16. Backtest

### 16.1 POST `/api/backtest/run`

### Postman 配置

- Method: `POST`
- URL: `{{base_url}}/api/backtest/run`
- Body -> raw -> JSON

```json
{
  "signalCount": 150,
  "graph": {
    "nodes": [
      { "id": "n1", "type": "marketdata" },
      { "id": "n2", "type": "momentum" },
      { "id": "n3", "type": "random_forest" },
      { "id": "n4", "type": "signal" },
      { "id": "n5", "type": "backtest" }
    ],
    "edges": [
      { "source": "n1", "target": "n2" },
      { "source": "n2", "target": "n3" },
      { "source": "n3", "target": "n4" },
      { "source": "n4", "target": "n5" }
    ]
  }
}
```

### 预计成功返回

```json
{
  "taskId": "task_xxx",
  "result": {
    "backtest": {
      "annualReturn": 0.128,
      "sharpe": 1.25,
      "maxDrawdown": 0.18,
      "winRate": 0.6,
      "turnover": 1.03,
      "signalCount": 150
    },
    "timingMs": 1
  }
}
```

## 17. Paper Trading

建议按下面顺序测：

1. `POST /api/paper/start`
2. `GET /api/paper/account`
3. `POST /api/paper/order`
4. `GET /api/paper/positions`
5. `GET /api/paper/orders`
6. `GET /api/paper/trades`
7. `POST /api/paper/stop`

### 17.1 POST `/api/paper/start`

```json
{
  "initialCash": 1000000
}
```

预计返回：

```json
{
  "sessionId": "paper_xxx",
  "account": {
    "account_id": "paper_default",
    "initial_cash": 1000000,
    "cash": 1000000,
    "market_value": 0,
    "total_equity": 1000000,
    "pnl": 0,
    "return_pct": 0
  },
  "positions": [],
  "orders": [],
  "trades": [],
  "equity_curve": [...],
  "status": "running",
  "createdAt": "...",
  "updatedAt": "..."
}
```

### 17.2 GET `/api/paper/account`

预计返回：

```json
{
  "account_id": "paper_default",
  "initial_cash": 1000000,
  "cash": 1000000,
  "market_value": 0,
  "total_equity": 1000000,
  "pnl": 0,
  "return_pct": 0
}
```

### 17.3 POST `/api/paper/order`

```json
{
  "symbol": "AAPL",
  "side": "BUY",
  "quantity": 10,
  "price": 100,
  "fee": 5
}
```

预计返回：

```json
{
  "sessionId": "paper_xxx",
  "order": {
    "order_id": "ord_xxx",
    "symbol": "AAPL",
    "side": "BUY",
    "order_type": "MARKET",
    "quantity": 10,
    "status": "FILLED",
    "price": 100,
    "created_at": "..."
  },
  "trade": {
    "trade_id": "trd_xxx",
    "order_id": "ord_xxx",
    "symbol": "AAPL",
    "side": "BUY",
    "price": 100,
    "quantity": 10,
    "fee": 5,
    "executed_at": "..."
  },
  "account": {
    "cash": 998995,
    "market_value": 1000,
    "total_equity": 999995
  },
  "positions": [
    {
      "symbol": "AAPL",
      "quantity": 10,
      "avg_cost": 100.5,
      "last_price": 100,
      "market_value": 1000,
      "unrealized_pnl": -5
    }
  ]
}
```

### 17.4 GET `/api/paper/positions`

预计返回：

```json
{
  "positions": [
    {
      "symbol": "AAPL",
      "quantity": 10,
      "avg_cost": 100.5,
      "last_price": 100,
      "market_value": 1000,
      "unrealized_pnl": -5
    }
  ]
}
```

### 17.5 GET `/api/paper/orders`

预计返回：

```json
{
  "orders": [
    {
      "order_id": "ord_xxx",
      "symbol": "AAPL",
      "side": "BUY",
      "order_type": "MARKET",
      "quantity": 10,
      "status": "FILLED",
      "price": 100,
      "created_at": "..."
    }
  ]
}
```

### 17.6 GET `/api/paper/trades`

预计返回：

```json
{
  "trades": [
    {
      "trade_id": "trd_xxx",
      "order_id": "ord_xxx",
      "symbol": "AAPL",
      "side": "BUY",
      "price": 100,
      "quantity": 10,
      "fee": 5,
      "executed_at": "..."
    }
  ]
}
```

### 17.7 POST `/api/paper/run`

这个接口适合把策略信号直接转成模拟下单。

```json
{
  "symbol": "AAPL",
  "signal": "BUY",
  "quantity": 10,
  "price": 100
}
```

预计返回：

```json
{
  "sessionId": "paper_xxx",
  "order": {...},
  "trade": {...},
  "account": {...},
  "positions": [...],
  "accepted": true
}
```

如果传 `HOLD`：

```json
{
  "sessionId": "paper_xxx",
  "accepted": true,
  "message": "Signal is HOLD; no order submitted."
}
```

### 17.8 POST `/api/paper/stop`

预计返回：

```json
{
  "sessionId": "paper_xxx",
  "status": "stopped",
  "account": {...},
  "positions": [...],
  "orders": [...],
  "trades": [...]
}
```

### 17.9 POST `/api/paper/account/reset`

```json
{
  "initialCash": 500000
}
```

预计返回：

```json
{
  "sessionId": "paper_xxx",
  "account": {
    "initial_cash": 500000,
    "cash": 500000,
    "market_value": 0,
    "total_equity": 500000,
    "pnl": 0,
    "return_pct": 0
  },
  "positions": [],
  "orders": [],
  "trades": [],
  "status": "running"
}
```

### 17.10 GET `/api/paper/session/{session_id}`

把 `paper/start` 返回的 `sessionId` 放进 URL。

预计返回完整 session：

```json
{
  "sessionId": "paper_xxx",
  "account": {...},
  "positions": [...],
  "orders": [...],
  "trades": [...],
  "equity_curve": [...],
  "status": "running",
  "createdAt": "...",
  "updatedAt": "..."
}
```

## 18. Task Query

### 18.1 GET `/api/tasks/{task_id}`

可用于查询这些接口返回的 `taskId`：

- `/api/models/train`
- `/api/backtest/run`
- `/api/graph/run`

### Postman 配置

- Method: `GET`
- URL: `{{base_url}}/api/tasks/替换成taskId`

### 预计成功返回

```json
{
  "id": "task_xxx",
  "type": "graph_run",
  "status": "completed",
  "createdAt": "...",
  "updatedAt": "...",
  "payload": {...},
  "result": {...},
  "error": null
}
```

### 预计失败返回

```json
{
  "error": "Task 'task_xxx' not found"
}
```

## 19. 推荐测试顺序

如果你是第一次联调，建议按下面顺序：

1. `GET /api/health`
2. `GET /api/algorithms`
3. `GET /api/market-data`
4. `POST /api/models/train`
5. `POST /api/models/predict`
6. `POST /api/graph/validate`
7. `POST /api/graph/run`
8. `GET /api/runs/{run_id}`
9. `POST /api/ai/graph/generate`
10. `POST /api/ai/analyze`
11. `POST /api/paper/start`
12. `POST /api/paper/order`
13. `GET /api/paper/account`
14. `GET /api/paper/positions`

## 20. 常见问题

### 20.1 启动时报 `No module named 'flask'`

说明依赖没装，执行：

```powershell
cd E:\Repository\Quan_Trading\backend
python -m pip install -r requirements.txt
```

### 20.2 市场数据接口报上游错误

可能是：

- 当前网络不可用
- 东方财富接口请求失败
- `symbol` 格式不对

建议先测试：

```text
000001.SZ
600519.SH
```

### 20.3 Paper 接口报 “session has not been started”

先调用：

```text
POST /api/paper/start
```

### 20.4 图接口报 Unsupported node type

请优先用当前后端已支持的类型：

- `marketdata`
- `momentum`
- `fundamental`
- `mean_reversion`
- `linear`
- `random_forest`
- `xgboost`
- `lightgbm`
- `lstm`
- `signal`
- `risk`
- `risk_guard`
- `portfolio`
- `backtest`
- `paper_trade`

