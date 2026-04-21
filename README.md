# DAG Quantitative Trading

面向桌面的量化预测与策略编排应用。目标是使用 `Electron + Vue + Flask` 构建一个类似 ComfyUI 的节点式工作台，让研究、特征工程、模型训练、预测推理、回测评估和风控流程都能在同一张 DAG 画布中完成。

## 项目定位

这个项目不是单纯的“量化看板”，而是一个本地优先的量化研究与预测执行平台：

- 用节点拖拽替代大量重复脚本，降低策略试验成本。
- 把数据获取、因子构建、标签生成、模型训练、预测输出、回测评估、风险控制串成可复用流程。
- 支持保存、复盘、复用整套策略图，而不是只保存一段模型代码。
- 优先服务单机研究场景，后续再考虑多人协作、远程执行和任务调度。

## 当前仓库状态

当前仓库已经有一个可运行的原型，但还没有完成 Electron 和 Vue 迁移。

- `frontend/`
  - 目前是原生 `HTML/CSS/JS` 的 DAG 画布 demo。
  - 已支持节点拖拽、连线、节点检查面板、策略卡片触发预测。
- `backend/`
  - 目前是 `Flask` 原型服务。
  - 已提供健康检查、算法列表、行情读取、预测接口。
- `backend/database/`
  - 已封装 PostgreSQL 连接与游标。
- `backend/data/`
  - 已有股票行情读取服务。

换句话说，仓库当前更接近“量化节点流程原型”，下一阶段目标是升级成真正的桌面应用。

## 目标形态

### 1. 产品形态

- 桌面端壳：`Electron`
- 前端交互层：`Vue 3 + Vite`
- 本地服务层：`Flask`
- 数据层：`PostgreSQL + 本地文件缓存（CSV/Parquet）`
- 模型层：`scikit-learn / XGBoost / LightGBM / PyTorch`
- 图编排核心：DAG 执行引擎

### 2. 核心价值

- 可视化搭建量化流程
- 节点级调试与结果预览
- 同一策略图支持“训练 / 预测 / 回测”多种运行模式
- 支持策略模板复用、参数保存、实验记录追踪

## 推荐架构

```text
Electron Main Process
  |- Window lifecycle
  |- Flask 子进程管理
  |- 本地文件读写
  |- 应用配置、日志、导入导出
  |- 安全 IPC

Vue Renderer
  |- 节点画布
  |- 参数面板
  |- 数据预览
  |- K 线 / 因子 / 回测图表
  |- 任务中心
  |- 运行日志与报错提示

Flask API
  |- Graph validate
  |- Graph run
  |- Market data
  |- Feature engineering
  |- Model train / predict
  |- Backtest / metrics
  |- Task progress

Execution Engine
  |- DAG 拓扑排序
  |- 节点输入输出校验
  |- 缓存复用
  |- 中间产物存储
  |- 失败节点定位

Storage
  |- PostgreSQL: 行情、因子、运行记录
  |- Parquet/CSV: 本地缓存数据
  |- models/: 模型权重与元数据
  |- runs/: 回测结果、图快照、日志
```

## 为什么采用 Electron + Vue + Flask

### Electron

- 适合本地桌面工具，便于访问文件系统、模型文件、日志与导入导出。
- 方便把 Flask 作为本地服务进程随应用一起启动。
- 后续支持自动更新、离线使用、本地工作区管理。

### Vue

- 适合复杂交互界面，尤其是画布、参数表单、运行状态联动。
- 建议直接使用 `Vue 3 + Pinia + Vue Router`。
- 节点画布建议优先评估 `Vue Flow`，因为它与 Vue 集成更自然，能显著减少自研连线/缩放/选区成本。

### Flask

- 当前仓库已经在用 Flask，迁移成本最低。
- 适合先把数据读取、因子计算、模型训练和预测封装成 API。
- 如果后续要做节点级实时进度推送，建议在 Flask 之上增加 `Flask-SocketIO`，而不是过早拆成复杂微服务。

## 节点系统设计

### 节点分类

建议把节点体系拆成以下几类：

| 类别 | 示例节点 | 输出类型 |
| --- | --- | --- |
| 数据输入 | 股票行情、财务数据、指数成分、宏观数据、新闻情绪 | DataFrame |
| 数据处理 | 缺失值处理、复权、去极值、标准化、对齐频率 | DataFrame |
| 特征工程 | MA、RSI、MACD、波动率、收益率分层、横截面排名、自定义 Alpha 因子 | FeatureFrame |
| 标签工程 | 未来 N 日收益、涨跌方向、超额收益 | LabelFrame |
| 数据切分 | Train/Valid/Test、滚动窗口、Walk-forward | DatasetSplit |
| 模型训练 | Linear、RandomForest、XGBoost、LightGBM、LSTM | ModelArtifact |
| 预测推理 | Batch Predict、Rolling Predict | PredictionFrame |
| 信号生成 | 多空阈值、分位数分组、规则混合 | SignalFrame |
| 风险控制 | 仓位上限、行业中性、止损、波动率目标、回撤限制 | RiskAdjustedSignal |
| 组合构建 | 等权、风险平价、均值方差优化 | PortfolioFrame |
| 回测评估 | 收益曲线、Sharpe、Sortino、最大回撤、胜率、换手率 | BacktestReport |
| 解释分析 | Feature importance、SHAP、误差分析、因子 IC | AnalysisReport |

### 节点基本结构

每个节点建议统一成以下结构：

```json
{
  "id": "node_12",
  "type": "xgboost_train",
  "label": "XGBoost 训练",
  "inputs": {
    "features": "node_8.output.features",
    "labels": "node_9.output.labels"
  },
  "params": {
    "max_depth": 6,
    "n_estimators": 300,
    "learning_rate": 0.05
  },
  "ui": {
    "x": 860,
    "y": 420
  }
}
```

### 执行规则

- 整个流程必须是 DAG，不允许出现环。
- 节点输入输出必须强类型，避免把 `DataFrame` 错接到 `ModelArtifact`。
- 每个节点都应支持参数校验、默认值、错误提示和 schema 描述。
- 支持“运行全图”和“从选中节点向下游执行”两种模式。
- 支持中间结果预览，至少能查看表格、统计摘要和图表。

## 类似 ComfyUI 的交互设计

节点拖拽只是基础，真正可用的关键在于“可调试”和“可复盘”。

建议优先实现这些能力：

- 节点搜索与节点模板面板
- 缩放、平移、框选、多选、复制粘贴
- 自动布局和吸附对齐
- 小地图和大图导航
- 连线高亮与上下游追踪
- 右侧 Inspector 参数编辑
- 每个节点的输入预览、输出预览、日志输出
- 运行时高亮当前节点、显示耗时和状态
- 图自动保存
- 撤销/重做
- 策略模板导入导出

如果只实现拖拽连线，而没有节点预览、参数持久化和运行状态反馈，这个产品会很快停留在“演示层”。

## 量化预测应用的核心流程

推荐把第一版 MVP 聚焦在一条清晰链路上：

```text
行情数据 -> 数据清洗 -> 技术因子/基础因子 -> 标签生成
-> 训练集切分 -> 模型训练 -> 预测输出 -> 信号生成
-> 风控处理 -> 回测评估 -> 结果展示
```

### MVP 推荐策略

第一阶段不要同时做太多模型和数据源，建议先打通下面这条链：

- 标的范围：A 股或美股二选一
- 数据频率：日线
- 模型选择：`RandomForest + XGBoost + LightGBM`
- 因子范围：收益率、均线、波动率、成交量、换手率、估值指标
- 标签形式：未来 5 日收益率或未来 1 日涨跌方向
- 回测模式：日频、固定调仓、简单手续费

这样更容易先验证产品闭环，而不是陷入模型堆砌。

## 后端设计建议

### 1. Flask API 分层

建议把 Flask 从“单文件原型”拆成清晰模块：

```text
backend/
  main.py
  api/
    health.py
    market.py
    graph.py
    model.py
    backtest.py
  services/
    market_service.py
    feature_service.py
    model_service.py
    backtest_service.py
  dag/
    engine.py
    registry.py
    schemas.py
  nodes/
    data_nodes.py
    feature_nodes.py
    train_nodes.py
    predict_nodes.py
    backtest_nodes.py
  database/
  data/
```

### 2. 建议新增的核心接口

- `GET /api/health`
- `GET /api/algorithms`
- `GET /api/market-data`
- `POST /api/graph/validate`
- `POST /api/graph/run`
- `GET /api/tasks/<task_id>`
- `POST /api/models/train`
- `POST /api/models/predict`
- `POST /api/backtest/run`
- `GET /api/runs/<run_id>`

### 3. 执行引擎建议

执行引擎是这个项目的核心，不建议把所有逻辑都堆在 Flask route 里。

建议实现：

- 图校验：检查缺失输入、类型不匹配、循环依赖、重复节点
- 拓扑排序：保证节点顺序稳定
- 缓存机制：同参数、同上游输入的节点结果直接复用
- 节点注册中心：根据 `type` 映射到具体执行器
- 统一运行上下文：管理数据版本、日志、artifact 路径、随机种子
- 节点异常捕获：报错时返回具体节点 ID、节点类型、异常堆栈摘要

### 4. 并发与耗时任务

训练和回测通常比接口请求更重，建议这样做：

- MVP 阶段：`ProcessPoolExecutor` 即可
- 需要实时进度：`Flask-SocketIO`
- 需要批量排队任务：再考虑 `Celery/RQ`

不要一开始就引入过重的分布式架构，单机桌面应用的第一目标是稳定和可调试。

## 前端设计建议

### 1. 页面结构

推荐采用三栏布局：

- 左侧：节点库、模板库、数据源面板
- 中间：DAG 画布、缩放导航、运行状态
- 右侧：节点参数、数据预览、回测结果、日志

### 2. Vue 端模块划分

```text
renderer/
  src/
    app/
    pages/
    components/
      graph/
      inspector/
      charts/
      runs/
    stores/
    services/
    schemas/
```

### 3. 推荐前端能力

- `Pinia` 管理图状态、任务状态、结果缓存
- `Vue Flow` 管理节点与连线
- `ECharts` 或 `Lightweight Charts` 负责 K 线与回测曲线
- 表格预览支持分页和列筛选
- 结果面板支持“表格 / 图表 / 指标卡片”多视图切换

## 数据与模型层建议

### 数据层

- 原始行情数据和运行结果建议分层存储，不要混在同一张表。
- 历史行情适合落 PostgreSQL 或本地 Parquet 缓存。
- 高频读取的数据建议加本地缓存，避免每次拖动运行都全量查库。
- 明确数据版本，避免“同一策略图在不同时点复现不一致”。

### 模型层

第一阶段建议优先传统机器学习模型，因为它们更适合快速验证流程：

- `Linear Regression`
- `RandomForest`
- `XGBoost`
- `LightGBM`

后续再扩展：

- `LSTM`
- `Temporal Convolution`
- `Transformer for Time Series`

不要在产品早期就把主要精力花在深度学习界面适配上，先把图执行、数据链路和回测闭环打通。

## 优化方案

### 1. 交互优化

- 节点参数修改后只重算受影响的下游节点，而不是整张图全跑。
- 节点输出支持缓存命中提示，减少重复计算。
- 结果面板支持钉住对比，方便比较不同参数实验。
- 支持图模板和节点收藏，减少重复搭建。

### 2. 计算优化

- 使用参数哈希 + 上游输入哈希做节点缓存键。
- 大表传输避免直接走 JSON，优先保存成本地 artifact，再回传摘要和路径。
- 对回测、训练、批量预测采用后台任务模型，前端只轮询或订阅进度。
- 对中间结果做采样预览，避免一次性把大表全部传到前端。

### 3. 工程优化

- 前后端共享一套 graph schema，减少字段命名漂移。
- 所有节点类型必须注册化，避免散落在各处的 if/else。
- 每次运行都生成 run_id，保存图快照、参数快照、日志、输出摘要。
- 引入基础单元测试和最小集成测试，优先覆盖 DAG 校验与节点执行。

### 4. 量化方法优化

- 把“预测”与“回测”严格区分，避免界面上混成一个概念。
- 标签构建必须防止未来函数。
- 数据切分优先用时间序列切分，不用随机切分。
- 回测默认计入手续费、滑点和停牌约束。
- 策略评估不要只显示收益率，至少同时显示 Sharpe、回撤、换手率和胜率。

## 建议的里程碑

### Milestone 1: 应用壳与画布升级

- 引入 `Electron`
- 前端从原生 JS 迁移到 `Vue 3 + Vite`
- 使用 `Vue Flow` 替换当前手写画布
- 保留现有 Flask 接口，先跑通桌面端调用

### Milestone 2: 图协议与执行引擎

- 定义 graph JSON schema
- 增加 `validate/run/task` 三类核心接口
- 实现 DAG 拓扑排序、节点注册、缓存机制

### Milestone 3: 真实量化闭环

- 接入真实行情数据查询
- 加入基础因子节点、标签节点、训练节点、预测节点
- 增加回测节点与指标输出

### Milestone 4: 产品可用性提升

- 增加图模板、自动保存、导入导出
- 增加运行日志、节点调试、错误定位
- 增加实验记录与结果对比

### Milestone 5: 桌面化发布

- 打包 Windows 桌面应用
- 自动启动本地 Flask 服务
- 统一日志目录、模型目录、工作区目录

## 当前已存在的后端接口

目前仓库中已经实现或预留了这些接口能力：

- `GET /api/health`
- `GET /api/algorithms`
- `GET /api/market-data`
- `POST /api/predict`

其中：

- `/api/market-data` 依赖 PostgreSQL 中的股票行情表
- `/api/predict` 当前还是演示性质的 mock 预测逻辑

## 当前原型启动方式

### 1. 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

$env:POSTGRES_DB="your_db"
$env:POSTGRES_USER="your_user"
$env:POSTGRES_PASSWORD="your_password"
$env:POSTGRES_HOST="127.0.0.1"
$env:POSTGRES_PORT="5432"

python main.py
```

默认监听：`http://127.0.0.1:5000`

### 2. 启动前端原型

```powershell
cd frontend
python -m http.server 8000
```

打开：`http://127.0.0.1:8000`

如果后端地址不是默认值，可以用查询参数指定：

```text
http://127.0.0.1:8000/?api=http://127.0.0.1:5000
```

## 下一步最值得先做的事

如果按投入产出比排序，最建议优先完成下面四件事：

1. 把前端迁移到 `Vue 3 + Vue Flow`。
2. 设计统一的 graph schema 和节点注册机制。
3. 把 Flask 从 demo route 拆成 `graph/data/model/backtest` 四层服务。
4. 打通一条真实的“数据 -> 因子 -> 训练 -> 预测 -> 回测”最小闭环。

完成这四步之后，这个项目才会从“节点演示”进入“可持续迭代的量化桌面应用”阶段。
