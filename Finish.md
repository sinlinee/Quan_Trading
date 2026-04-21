<style>
  .finish-wrap {
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    line-height: 1.75;
    color: #1f2937;
  }
  .finish-hero {
    padding: 20px 24px;
    border-radius: 16px;
    background: linear-gradient(135deg, #e0f2fe 0%, #f8fafc 55%, #dcfce7 100%);
    border: 1px solid #bfdbfe;
    margin-bottom: 20px;
  }
  .finish-note {
    padding: 12px 16px;
    border-left: 4px solid #0f766e;
    background: #f0fdfa;
    border-radius: 10px;
    margin: 14px 0 20px;l
  }
  .card {
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 16px 18px;
    margin: 14px 0;
    background: #ffffff;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
  }
  .card h4 {
    margin: 0 0 8px;
  }
  .tag {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    background: #eff6ff;
    color: #1d4ed8;
    font-size: 12px;
    margin-left: 6px;
  }
  .mini { hunhe
    color: #475569; 
    font-size: 14px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0;
  }
  th, td {
    border: 1px solid #e5e7eb;
    padding: 10px 12px;
    text-align: left;
    vertical-align: top;
  }
  th {
    background: #f8fafc;
  }
</style>

<div class="finish-wrap">

<div class="finish-hero">
  <h1>Finish.md</h1>
  <p><strong>更新时间：</strong>2026-04-20</p>
  <p><strong>文档范围：</strong>本文件只记录当前仓库里已经落地的后端能力，不再描述任何前端内容。</p>
</div>

<div class="finish-note">
  当前后端已经具备 <strong>Flask 应用工厂</strong>、<strong>行情拉取与落库</strong>、<strong>模型训练与预测</strong>、<strong>DAG 图校验与执行</strong>、<strong>AI 图分析/修复</strong>、<strong>任务状态查询</strong>、<strong>基础回测</strong>、<strong>Paper Trading</strong> 等能力。下面按目录先写文件职责，再写到每个文件中的函数、类、接口。
</div>

## 一、当前后端已完成的总体功能

1. 已完成 Flask 后端启动骨架，采用 app factory 方式装配配置、数据库、服务和蓝图。
2. 已完成市场数据链路，可以从 Eastmoney 拉取历史行情，并持久化到 PostgreSQL 或 SQLite 回退库。
3. 已完成模型目录、基础训练与预测能力，当前真实可训练算法为 `linear` 和 `random_forest`。
4. 已完成 DAG 图结构标准化、结构校验、语义校验、拓扑排序、节点执行和运行快照保存。
5. 已完成 AI 辅助模块，支持生成基础策略图、校验图、修图、分析图。
6. 已完成基础回测、任务查询、模拟交易账户与订单撮合接口。

## 二、按目录与文件说明

### 2.1 启动入口与核心配置

<div class="card">
  <h4><code>backend/main.py</code><span class="tag">启动入口</span></h4>
  <p><strong>文件功能：</strong>作为后端服务主入口，创建 Flask 应用并在本地启动服务。</p>
  <ul>
    <li><code>app = create_app()</code>：在模块加载时创建 Flask 应用实例。</li>
    <li><code>if __name__ == "__main__"</code>：读取 <code>RUNTIME_CONFIG</code> 中的 host/port/debug 并启动服务。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/core/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明 <code>core</code> 为后端核心模块包，承载应用工厂和运行配置模块。</p>
  <p class="mini">该文件没有业务函数，主要用于目录组织。</p>
</div>

<div class="card">
  <h4><code>backend/core/settings.py</code><span class="tag">运行配置</span></h4>
  <p><strong>文件功能：</strong>统一读取环境变量并生成后端运行时配置对象。</p>
  <ul>
    <li><code>_env_bool(name, default=False)</code>：把环境变量解析成布尔值。</li>
    <li><code>RuntimeConfig</code>：运行配置数据类，包含 <code>host</code>、<code>port</code>、<code>debug</code>、<code>postgres_table</code>、<code>sqlalchemy_echo</code>。</li>
    <li><code>load_runtime_config()</code>：从环境变量装配 <code>RuntimeConfig</code>。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/core/app_factory.py</code><span class="tag">应用装配</span></h4>
  <p><strong>文件功能：</strong>集中创建 Flask 应用、初始化数据库、实例化服务对象、注册蓝图，并把服务挂到 <code>app.extensions</code>。</p>
  <ul>
    <li><code>create_app()</code>：核心工厂函数。内部完成：
      1. 加载运行配置；
      2. 初始化 CORS；
      3. 创建数据库引擎和 SessionFactory；
      4. 创建仓储与服务实例；
      5. 注册全部 API 蓝图；
      6. 注册根路由 <code>GET /</code> 返回后端就绪状态。
    </li>
  </ul>
</div>

### 2.2 API 路由层

<div class="card">
  <h4><code>backend/api/__init__.py</code><span class="tag">蓝图注册</span></h4>
  <p><strong>文件功能：</strong>汇总所有 API blueprint，并统一挂载到 Flask 应用。</p>
  <ul>
    <li><code>register_blueprints(app)</code>：注册 <code>health</code>、<code>market</code>、<code>data</code>、<code>model</code>、<code>graph</code>、<code>ai</code>、<code>backtest</code>、<code>paper</code>、<code>tasks</code> 这些蓝图。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/health.py</code><span class="tag">健康检查</span></h4>
  <p><strong>文件功能：</strong>提供服务状态、数据库模式、行情上游连通性、Paper Trading 开关状态。</p>
  <ul>
    <li><code>GET /api/health - health()</code>：返回服务状态、数据库驱动、运行配置、Eastmoney 健康检查结果、Paper Trading 是否启用。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/market.py</code><span class="tag">行情接口</span></h4>
  <p><strong>文件功能：</strong>提供历史行情查询接口，参数校验后委托给市场数据服务。</p>
  <ul>
    <li><code>GET /api/market-data - market_data()</code>：按 <code>symbol/start_date/end_date/limit/period/adjust</code> 查询历史行情，返回标准化后的数据集。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/data.py</code><span class="tag">节点数据解析</span></h4>
  <p><strong>文件功能：</strong>服务于图节点调试和数据预览，把节点式 payload 解析为行情请求。</p>
  <ul>
    <li><code>POST /api/data/market/resolve - resolve_market_data()</code>：从节点参数中提取 <code>symbol</code>、时间范围、窗口期等信息，返回行情及 <code>preview</code> 预览。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/model.py</code><span class="tag">模型接口</span></h4>
  <p><strong>文件功能：</strong>提供算法目录查询、模型训练、模型预测接口，并与任务系统联动。</p>
  <ul>
    <li><code>GET /api/algorithms - algorithms()</code>：返回当前后端登记的算法列表。</li>
    <li><code>POST /api/models/train - train_model()</code>：创建训练任务，调用模型服务训练模型并返回 <code>taskId</code> 与训练结果。</li>
    <li><code>POST /api/models/predict - predict_model()</code>：使用模型服务执行预测。</li>
    <li><code>POST /api/predict - predict_model()</code>：与上一接口共用同一实现，兼容旧调用路径。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/graph.py</code><span class="tag">DAG 接口</span></h4>
  <p><strong>文件功能：</strong>负责图结构校验、整图执行、运行结果查询。</p>
  <ul>
    <li><code>POST /api/graph/validate - validate_graph()</code>：返回图结构是否合法、执行顺序、错误和警告。</li>
    <li><code>POST /api/graph/run - run_graph()</code>：执行通过校验的 DAG，返回 <code>taskId</code>、<code>runId</code>、步骤结果和快照信息。</li>
    <li><code>GET /api/runs/&lt;run_id&gt; - get_run(run_id)</code>：读取历史运行记录。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/ai.py</code><span class="tag">AI 辅助接口</span></h4>
  <p><strong>文件功能：</strong>面向 AI 分析面板，提供图生成、图校验、自动修复、图分析接口。</p>
  <ul>
    <li><code>POST /api/ai/graph/generate - generate_graph()</code>：根据自然语言提示生成基础策略图。</li>
    <li><code>POST /api/ai/graph/validate - validate_ai_graph()</code>：执行结构和语义联合校验。</li>
    <li><code>POST /api/ai/graph/repair - repair_ai_graph()</code>：尝试自动修复图边定义问题。</li>
    <li><code>POST /api/ai/analyze - analyze_graph()</code>：输出结构化分析表、摘要和后续 Agent 钩子建议。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/backtest.py</code><span class="tag">回测接口</span></h4>
  <p><strong>文件功能：</strong>对外暴露基础回测调用入口，并接入任务系统。</p>
  <ul>
    <li><code>POST /api/backtest/run - run_backtest()</code>：创建回测任务，返回回测摘要指标。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/paper.py</code><span class="tag">模拟交易接口</span></h4>
  <p><strong>文件功能：</strong>提供 Paper Trading 会话、账户、订单、成交、策略执行相关接口。</p>
  <ul>
    <li><code>POST /api/paper/start - start_paper_session()</code>：启动新的模拟交易会话。</li>
    <li><code>POST /api/paper/stop - stop_paper_session()</code>：停止当前会话。</li>
    <li><code>POST /api/paper/account/reset - reset_paper_account()</code>：重置账户资金和持仓。</li>
    <li><code>GET /api/paper/account - get_paper_account()</code>：读取账户资金快照。</li>
    <li><code>GET /api/paper/positions - get_paper_positions()</code>：读取当前持仓。</li>
    <li><code>GET /api/paper/orders - get_paper_orders()</code>：读取订单列表。</li>
    <li><code>GET /api/paper/trades - get_paper_trades()</code>：读取成交列表。</li>
    <li><code>POST /api/paper/order - submit_paper_order()</code>：提交并立即撮合一笔简化市价单。</li>
    <li><code>POST /api/paper/run - run_paper_strategy()</code>：把策略信号转换成模拟下单行为。</li>
    <li><code>GET /api/paper/session/&lt;session_id&gt; - get_paper_session(session_id)</code>：读取指定会话详情。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/api/tasks.py</code><span class="tag">任务查询</span></h4>
  <p><strong>文件功能：</strong>用于查询训练、回测、图执行等内存任务状态。</p>
  <ul>
    <li><code>GET /api/tasks/&lt;task_id&gt; - get_task(task_id)</code>：返回任务状态、结果和错误信息。</li>
  </ul>
</div>

### 2.3 服务层

<div class="card">
  <h4><code>backend/services/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明服务层目录，用于组织市场、模型、图执行、AI、任务、回测、模拟交易等服务。</p>
</div>

<div class="card">
  <h4><code>backend/services/algorithm_service.py</code><span class="tag">算法目录</span></h4>
  <p><strong>文件功能：</strong>维护算法元数据、算法别名和算法合法性校验。</p>
  <ul>
    <li><code>AlgorithmService.__init__()</code>：初始化算法清单与别名映射。</li>
    <li><code>normalize_algorithm_id(algorithm_id)</code>：把 <code>rf</code>、<code>xgb</code> 等别名转换为标准 ID。</li>
    <li><code>list_algorithms()</code>：返回算法列表副本。</li>
    <li><code>get_algorithm(algorithm_id)</code>：读取单个算法元数据。</li>
    <li><code>require_algorithm(algorithm_id)</code>：算法不存在时抛出异常。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/market_service.py</code><span class="tag">市场数据服务</span></h4>
  <p><strong>文件功能：</strong>包装行情抓取服务，对外输出统一格式的市场数据响应。</p>
  <ul>
    <li><code>MarketService.__init__(stock_data_service)</code>：注入底层行情同步服务。</li>
    <li><code>healthcheck()</code>：返回 Eastmoney 可用性探针结果。</li>
    <li><code>get_market_data(...)</code>：拉取、落库并返回数据库读出的标准化行情结果。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/model_storage_service.py</code><span class="tag">模型落盘</span></h4>
  <p><strong>文件功能：</strong>负责训练后模型 artifact 的本地磁盘存取。</p>
  <ul>
    <li><code>ModelStorageService.__init__(base_dir=None)</code>：初始化模型存储目录 <code>backend/artifacts/models</code>。</li>
    <li><code>build_artifact_path(model_id)</code>：生成模型 artifact 路径。</li>
    <li><code>save(model_id, artifact)</code>：使用 <code>joblib</code> 保存模型。</li>
    <li><code>load(artifact_path)</code>：加载已保存的模型 artifact。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/model_service.py</code><span class="tag">训练与预测核心</span></h4>
  <p><strong>文件功能：</strong>负责真实训练、特征构造、指标计算、模型元数据落库、基于模型或启发式的预测输出。</p>
  <ul>
    <li><code>ModelService.DEFAULT_FEATURE_COLUMNS</code>：默认训练特征列。</li>
    <li><code>ModelService.__init__(algorithm_service, market_service, model_repository, model_storage)</code>：注入算法、行情、仓储和模型存储依赖。</li>
    <li><code>train_model(payload)</code>：训练模型。完成算法校验、行情读取、特征构造、<code>scikit-learn</code> 训练、指标计算、artifact 落盘、数据库写入。</li>
    <li><code>predict(payload)</code>：两种模式：
      1. 有 <code>modelId</code> 时加载已训练模型做真实预测；
      2. 无 <code>modelId</code> 时基于图结构返回启发式预测。
    </li>
    <li><code>_require_trainable_algorithm(algorithm_id)</code>：限制当前可训练算法为 <code>linear</code> 和 <code>random_forest</code>。</li>
    <li><code>_build_estimator(algorithm_id, payload)</code>：创建具体 sklearn 模型实例。</li>
    <li><code>_extract_model_params(algorithm_id, payload)</code>：提取需要持久化的训练参数。</li>
    <li><code>_build_training_dataset(rows, feature_columns, target_days)</code>：从行情行构造监督学习数据集。</li>
    <li><code>_build_latest_feature_vector(rows, feature_columns)</code>：从最新行情生成单条预测特征向量。</li>
    <li><code>_confidence_from_metrics(metrics)</code>：根据历史指标估算预测置信度。</li>
    <li><code>_signal_from_return(predicted_return)</code>：把预测收益率转换为 <code>BUY/HOLD/SELL</code>。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/backtest_service.py</code><span class="tag">基础回测</span></h4>
  <p><strong>文件功能：</strong>根据图规模和输入参数生成稳定的回测摘要指标，用于接口和节点输出。</p>
  <ul>
    <li><code>BacktestService.run_backtest(payload)</code>：返回 <code>annualReturn</code>、<code>sharpe</code>、<code>maxDrawdown</code>、<code>winRate</code>、<code>turnover</code>、<code>signalCount</code> 等结果。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/task_service.py</code><span class="tag">任务与运行记录</span></h4>
  <p><strong>文件功能：</strong>提供线程安全的内存任务仓库和图运行记录仓库。</p>
  <ul>
    <li><code>_utc_now_iso()</code>：统一生成 UTC 时间字符串。</li>
    <li><code>TaskService.__init__()</code>：初始化任务表、运行表和锁。</li>
    <li><code>create_task(task_type, payload=None)</code>：创建运行中任务。</li>
    <li><code>complete_task(task_id, result)</code>：标记任务完成并保存结果。</li>
    <li><code>fail_task(task_id, error)</code>：标记任务失败并保存错误。</li>
    <li><code>get_task(task_id)</code>：读取任务详情。</li>
    <li><code>save_run(run_id, run_payload)</code>：保存一次图运行结果。</li>
    <li><code>get_run(run_id)</code>：读取运行记录。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/graph_service.py</code><span class="tag">图服务入口</span></h4>
  <p><strong>文件功能：</strong>把图校验、图执行、任务记录、快照保存串成一条完整后端链路。</p>
  <ul>
    <li><code>GraphService.__init__(tasks, snapshot_service=None)</code>：初始化注册表、结构校验器、语义校验器、执行引擎和快照服务。</li>
    <li><code>validate_graph(payload)</code>：先做结构校验，再做语义校验，输出统一校验结果。</li>
    <li><code>run_graph(payload)</code>：校验通过后创建任务，执行整图，保存快照和运行记录，返回最终运行结果。</li>
    <li><code>get_run(run_id)</code>：读取指定运行记录。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/ai_service.py</code><span class="tag">AI 服务</span></h4>
  <p><strong>文件功能：</strong>提供启发式 AI 分析、图生成、图修复，以及兼容 OpenAI 风格接口的扩展入口。</p>
  <ul>
    <li><code>AiService.__init__(registry=None)</code>：初始化图校验器、修复器和三个轻量 Agent。</li>
    <li><code>analyze_graph(payload)</code>：分析图中是否缺少数据、特征、模型、信号、风控、回测节点，并输出表格化建议。</li>
    <li><code>generate_graph(payload)</code>：根据自然语言提示生成基础策略图，并附带 review、factor 建议、validation 结果。</li>
    <li><code>validate_graph(payload)</code>：执行结构+语义联合校验。</li>
    <li><code>repair_graph(payload)</code>：修复重复边、非法边、自环边，并返回修复前后校验结果。</li>
    <li><code>_try_llm_analysis(graph, prompt)</code>：若配置了兼容 OpenAI 的环境变量，则尝试调用真实 LLM 分析。</li>
    <li><code>_build_llm_prompt(graph, user_prompt)</code>：构造发给 LLM 的提示词。</li>
    <li><code>_parse_llm_json(content)</code>：解析 LLM 返回 JSON，兼容代码块包裹。</li>
    <li><code>_find_isolated_nodes(nodes, edges)</code>：查找孤立节点。</li>
    <li><code>_has_family(family_counter, keys)</code>：判断某类节点是否存在。</li>
    <li><code>_row(category, finding, recommendation, priority)</code>：统一构造分析表行。</li>
    <li><code>_build_summary(nodes, edges, table)</code>：汇总最终分析摘要。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/paper_service.py</code><span class="tag">模拟交易核心</span></h4>
  <p><strong>文件功能：</strong>维护单机会话级 Paper Trading 状态，包括账户、持仓、订单、成交、净值曲线。</p>
  <ul>
    <li><code>_utc_now_iso()</code>：生成 UTC 时间字符串。</li>
    <li><code>PaperService.__init__()</code>：初始化会话锁和当前活动会话。</li>
    <li><code>start_session(payload=None)</code>：创建或覆盖当前模拟交易会话。</li>
    <li><code>stop_session()</code>：将当前会话标记为停止。</li>
    <li><code>reset_account(payload=None)</code>：重置当前账户并尽量保留原会话标识。</li>
    <li><code>get_account()</code>：读取账户快照。</li>
    <li><code>get_positions()</code>：读取持仓列表。</li>
    <li><code>get_orders()</code>：读取订单列表。</li>
    <li><code>get_trades()</code>：读取成交列表。</li>
    <li><code>get_session(session_id=None)</code>：读取活动会话，必要时校验会话 ID。</li>
    <li><code>submit_order(payload)</code>：提交订单并立即按简化逻辑撮合，自动更新账户和持仓。</li>
    <li><code>run_strategy(payload)</code>：把策略信号转换成 BUY/SELL/HOLD 行为。</li>
    <li><code>_require_session()</code>：保证当前存在活动会话。</li>
    <li><code>_refresh_positions_locked(session)</code>：重算持仓市值、浮盈亏、总权益、收益率。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/services/snapshot_service.py</code><span class="tag">运行快照</span></h4>
  <p><strong>文件功能：</strong>把图执行结果保存到本地目录，形成可回放的 JSON 快照。</p>
  <ul>
    <li><code>SnapshotService.__init__(base_dir=None)</code>：初始化快照目录 <code>backend/artifacts/runs</code>。</li>
    <li><code>build_run_dir(run_id)</code>：为某次运行创建目录。</li>
    <li><code>save_graph_run(run_id, graph, validation, execution_result)</code>：写出 <code>graph.json</code>、<code>params.json</code>、<code>metrics.json</code>、<code>result.json</code>。</li>
    <li><code>_write_json(path, payload)</code>：底层 JSON 文件写入工具。</li>
  </ul>
</div>

### 2.4 DAG 层

<div class="card">
  <h4><code>backend/dag/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明 DAG 相关模块目录，用于放图结构标准化、注册表和执行引擎。</p>
</div>

<div class="card">
  <h4><code>backend/dag/schemas.py</code><span class="tag">图结构规则</span></h4>
  <p><strong>文件功能：</strong>负责图结构标准化、拓扑排序和完整结构校验，是整个 DAG 系统的底层规则入口。</p>
  <ul>
    <li><code>GraphValidationError</code>：图结构非法时使用的异常类型。</li>
    <li><code>_as_graph_payload(payload)</code>：兼容原始 graph 和带 <code>graph</code> 键的请求体。</li>
    <li><code>normalize_graph(payload)</code>：统一节点和边的字段格式，输出标准图结构。</li>
    <li><code>build_execution_order(graph)</code>：基于入度统计做拓扑排序。</li>
    <li><code>validate_graph_payload(payload, registry)</code>：执行完整的结构校验，输出 <code>valid/errors/warnings/graph/executionOrder/summary</code>。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/dag/registry.py</code><span class="tag">节点注册表</span></h4>
  <p><strong>文件功能：</strong>维护节点类型到执行器实例的映射关系。</p>
  <ul>
    <li><code>NodeRegistry.__init__()</code>：初始化执行器映射表。</li>
    <li><code>register(node_type, handler)</code>：注册节点执行器。</li>
    <li><code>supports(node_type)</code>：判断节点类型是否已支持。</li>
    <li><code>get(node_type)</code>：读取对应执行器，不存在时抛错。</li>
    <li><code>supported_types()</code>：返回所有已注册节点类型。</li>
    <li><code>build_default_registry()</code>：创建默认注册表，挂入市场、特征、训练、预测、风控、回测、Paper 节点执行器。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/dag/engine.py</code><span class="tag">执行引擎</span></h4>
  <p><strong>文件功能：</strong>按拓扑顺序执行每个节点，收集每一步输出和整图摘要。</p>
  <ul>
    <li><code>GraphExecutionEngine.__init__(registry)</code>：注入节点注册表。</li>
    <li><code>run(graph, execution_order)</code>：创建 <code>runId</code>、组装上下文、按顺序执行节点、记录每一步输出、返回整图运行结果。</li>
  </ul>
</div>

### 2.5 节点执行器层

<div class="card">
  <h4><code>backend/nodes/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明节点执行器目录，承载各类节点处理逻辑。</p>
</div>

<div class="card">
  <h4><code>backend/nodes/base.py</code><span class="tag">节点基类</span></h4>
  <p><strong>文件功能：</strong>定义节点执行上下文和所有节点处理器的统一抽象。</p>
  <ul>
    <li><code>NodeContext</code>：封装 <code>run_id</code>、执行顺序、图摘要。</li>
    <li><code>BaseNodeHandler.execute(node, inputs, context)</code>：节点执行统一入口，子类必须实现。</li>
    <li><code>BaseNodeHandler._stable_seed(*parts)</code>：根据节点信息生成稳定种子，保证演示输出稳定。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/data_nodes.py</code><span class="tag">数据节点</span></h4>
  <p><strong>文件功能：</strong>实现市场数据输入节点的执行逻辑，返回预览行和摘要。</p>
  <ul>
    <li><code>MarketDataNode.execute(node, inputs, context)</code>：根据 symbol/window/period/adjust 生成市场数据预览输出。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/feature_nodes.py</code><span class="tag">特征节点</span></h4>
  <p><strong>文件功能：</strong>实现特征工程、标签处理类节点的基础执行输出。</p>
  <ul>
    <li><code>FeatureEngineeringNode.execute(node, inputs, context)</code>：输出特征数量、IC 均值、覆盖率和摘要。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/train_nodes.py</code><span class="tag">训练节点</span></h4>
  <p><strong>文件功能：</strong>实现模型训练节点的占位执行输出。</p>
  <ul>
    <li><code>ModelTrainingNode.execute(node, inputs, context)</code>：输出模型 ID、训练行数、特征数、验证分数、loss 等信息。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/predict_nodes.py</code><span class="tag">预测与信号节点</span></h4>
  <p><strong>文件功能：</strong>实现预测、信号、订单转换类节点的基础执行结果。</p>
  <ul>
    <li><code>PredictionNode.execute(node, inputs, context)</code>：生成 <code>signal</code>、<code>predictedReturn</code>、<code>confidence</code>、<code>holdings</code>。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/backtest_nodes.py</code><span class="tag">回测节点</span></h4>
  <p><strong>文件功能：</strong>实现回测节点输出，返回年化收益、夏普、最大回撤、胜率等指标。</p>
  <ul>
    <li><code>BacktestNode.execute(node, inputs, context)</code>：根据稳定种子生成回测指标摘要。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/risk_nodes.py</code><span class="tag">风控节点</span></h4>
  <p><strong>文件功能：</strong>实现组合和风险控制类节点的基础执行结果。</p>
  <ul>
    <li><code>RiskControlNode.execute(node, inputs, context)</code>：输出 <code>maxPositionPct</code>、<code>riskScore</code> 和摘要。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/nodes/paper_nodes.py</code><span class="tag">模拟交易节点</span></h4>
  <p><strong>文件功能：</strong>在 DAG 执行链中提供 Paper Trading 风格的节点输出。</p>
  <ul>
    <li><code>PaperTradeNode.execute(node, inputs, context)</code>：返回会话 ID、权益、订单数等模拟交易摘要。</li>
  </ul>
</div>

### 2.6 图校验与修复辅助层

<div class="card">
  <h4><code>backend/graph_guard/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明图校验、语义校验、修复辅助模块目录。</p>
</div>

<div class="card">
  <h4><code>backend/graph_guard/validator.py</code><span class="tag">结构校验包装</span></h4>
  <p><strong>文件功能：</strong>对 DAG 结构校验逻辑做轻量封装。</p>
  <ul>
    <li><code>GraphValidator.__init__(registry)</code>：注入节点注册表。</li>
    <li><code>validate(payload)</code>：调用 <code>validate_graph_payload</code> 执行结构校验。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/graph_guard/semantic_validator.py</code><span class="tag">语义校验</span></h4>
  <p><strong>文件功能：</strong>在结构校验基础上补充“数据入口、特征、模型、信号、回测顺序”语义检查。</p>
  <ul>
    <li><code>SemanticValidator.validate(validation_result)</code>：输出语义级 <code>valid/errors/warnings</code>。</li>
    <li><code>SemanticValidator._infer_family(node_type)</code>：把节点类型归类到 data/feature/model/signal/risk/backtest/paper 等家族。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/graph_guard/repair_engine.py</code><span class="tag">图修复</span></h4>
  <p><strong>文件功能：</strong>对 AI 生成或手工编辑后的图做最小化修复，避免重写整张图。</p>
  <ul>
    <li><code>RepairEngine.repair(payload, validation)</code>：移除非法边、自环边、重复边、引用不存在节点的边，并返回修复摘要。</li>
  </ul>
</div>

### 2.7 数据库层

<div class="card">
  <h4><code>backend/database/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明数据库模块目录，承载 ORM、连接配置与仓储实现。</p>
</div>

<div class="card">
  <h4><code>backend/database/sql_pool.py</code><span class="tag">PostgreSQL 直连工具</span></h4>
  <p><strong>文件功能：</strong>封装 psycopg2 连接配置、游标上下文和数据库健康检查。</p>
  <ul>
    <li><code>_get_env(name, default=None, required=False)</code>：读取环境变量并处理必填项。</li>
    <li><code>is_database_configured()</code>：判断 PostgreSQL 关键配置是否存在。</li>
    <li><code>build_db_config()</code>：生成 psycopg2 连接配置。</li>
    <li><code>get_connection()</code>：创建数据库连接。</li>
    <li><code>get_dict_cursor(commit=False)</code>：提供 <code>RealDictCursor</code> 上下文。</li>
    <li><code>test_connection()</code>：执行最小 SQL 验证连通性。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/database/base.py</code><span class="tag">ORM 基础设施</span></h4>
  <p><strong>文件功能：</strong>定义 SQLAlchemy Base、数据库 URL 规则、引擎和会话工厂；优先 PostgreSQL，未配置时回退 SQLite。</p>
  <ul>
    <li><code>Base</code>：所有 ORM 模型的基类。</li>
    <li><code>build_database_url()</code>：生成数据库 URL。</li>
    <li><code>create_db_engine(echo=False)</code>：创建 SQLAlchemy 引擎。</li>
    <li><code>create_session_factory(engine=None)</code>：创建 SessionFactory。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/database/bootstrap.py</code><span class="tag">表初始化</span></h4>
  <p><strong>文件功能：</strong>负责根据 ORM 模型自动建表。</p>
  <ul>
    <li><code>init_database(engine)</code>：执行 <code>Base.metadata.create_all(engine)</code>。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/database/models.py</code><span class="tag">ORM 模型</span></h4>
  <p><strong>文件功能：</strong>定义行情表和训练模型表。</p>
  <ul>
    <li><code>StockPriceDaily</code>：保存日频 OHLCV 行情，带唯一约束 <code>symbol + trade_date + period + adjust</code>。</li>
    <li><code>TrainedModelRecord</code>：保存模型 ID、算法、标的、周期、特征列、样本量、指标、参数、artifact 路径等元数据。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/database/repositories.py</code><span class="tag">仓储层</span></h4>
  <p><strong>文件功能：</strong>封装行情数据和模型元数据的数据库读写。</p>
  <ul>
    <li><code>MarketDataRepository.__init__(session_factory)</code>：注入数据库会话工厂。</li>
    <li><code>MarketDataRepository.upsert_price_rows(rows, meta)</code>：按 symbol/period/adjust/date 执行行情 upsert。</li>
    <li><code>MarketDataRepository.get_price_rows(...)</code>：按条件读取行情数据并格式化返回。</li>
    <li><code>TrainedModelRepository.__init__(session_factory)</code>：注入会话工厂。</li>
    <li><code>TrainedModelRepository.save_model_record(payload)</code>：写入训练模型元数据。</li>
    <li><code>TrainedModelRepository.get_model_record(model_id)</code>：按模型 ID 查询模型记录。</li>
  </ul>
</div>

### 2.8 数据接入层

<div class="card">
  <h4><code>backend/data/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明数据接入目录，用于放行情抓取和其它数据脚本。</p>
</div>

<div class="card">
  <h4><code>backend/data/get_data.py</code><span class="tag">行情抓取与同步</span></h4>
  <p><strong>文件功能：</strong>实现 Eastmoney 行情抓取器和本地行情同步服务，是当前市场数据链路的核心。</p>
  <ul>
    <li><code>MarketDataError</code>：行情抓取、解析失败时的异常类型。</li>
    <li><code>EastmoneyFetcher.fetch_stock_data(...)</code>：向 Eastmoney 拉取历史 K 线并标准化为后端统一结构。</li>
    <li><code>EastmoneyFetcher.healthcheck()</code>：探测 Eastmoney 是否可用。</li>
    <li><code>EastmoneyFetcher._fetch_json(base_url, params)</code>：发送 HTTP 请求并解析 JSON。</li>
    <li><code>EastmoneyFetcher._normalize_symbol(symbol)</code>：规范化股票代码并推导市场、secid。</li>
    <li><code>EastmoneyFetcher._infer_market(code)</code>：在未显式给市场时根据代码推断 SH/SZ/BJ。</li>
    <li><code>EastmoneyFetcher._normalize_period(period)</code>：规范化周期参数。</li>
    <li><code>EastmoneyFetcher._normalize_adjust(adjust)</code>：规范化复权参数。</li>
    <li><code>EastmoneyFetcher._resolve_date_range(start_date=None, end_date=None, limit=200)</code>：推导请求日期范围。</li>
    <li><code>EastmoneyFetcher.normalize_date(value)</code>：对外暴露日期解析。</li>
    <li><code>EastmoneyFetcher._normalize_date(value)</code>：把输入字符串转为日期对象。</li>
    <li><code>EastmoneyFetcher._parse_kline_row(symbol, raw_line)</code>：解析单行 K 线数据。</li>
    <li><code>EastmoneyFetcher._to_number(value)</code>：把接口返回文本转成数值。</li>
    <li><code>EastmoneyFetcher._period_label(klt)</code>：把 Eastmoney 周期编码还原成人类可读标签。</li>
    <li><code>StockDataService.__init__(repository)</code>：注入行情仓储并创建抓取器。</li>
    <li><code>StockDataService.sync_stock_data(...)</code>：抓取 Eastmoney 数据并落库。</li>
    <li><code>StockDataService.get_stock_data(...)</code>：先同步，再从本地数据库读取最终结果。</li>
    <li><code>StockDataService.healthcheck()</code>：向上暴露抓取器健康检查结果。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/data/news.py</code><span class="tag">独立示例脚本</span></h4>
  <p><strong>文件功能：</strong>保留一个财经新闻接口调用示例，目前不是主后端运行链路的一部分。</p>
  <ul>
    <li>文件内直接构造请求参数并用 <code>requests.get()</code> 调用第三方接口，没有封装成 Flask 服务函数。</li>
  </ul>
</div>

### 2.9 AI Agent 辅助层

<div class="card">
  <h4><code>backend/agents/__init__.py</code><span class="tag">包说明</span></h4>
  <p><strong>文件功能：</strong>声明轻量 Agent 辅助模块目录。</p>
</div>

<div class="card">
  <h4><code>backend/agents/strategy_copilot.py</code><span class="tag">策略草图生成</span></h4>
  <p><strong>文件功能：</strong>根据自然语言提示生成一张基础策略流程图。</p>
  <ul>
    <li><code>StrategyCopilot.generate(prompt)</code>：识别 MACD、RSI、均值回归、XGBoost、LightGBM、Linear 等关键词，生成对应节点图。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/agents/strategy_reviewer.py</code><span class="tag">策略评审</span></h4>
  <p><strong>文件功能：</strong>对生成后的图返回简短评审意见。</p>
  <ul>
    <li><code>StrategyReviewer.review(graph)</code>：输出图摘要和建议，如补风控节点、补 Paper Trading 节点等。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/agents/factor_agent.py</code><span class="tag">因子建议</span></h4>
  <p><strong>文件功能：</strong>根据提示词推荐可用量化因子方向。</p>
  <ul>
    <li><code>FactorAgent.suggest(prompt=None)</code>：返回 <code>momentum</code>、<code>fundamental</code>、<code>mean_reversion</code> 等因子建议，并可识别 MACD/RSI。</li>
  </ul>
</div>

### 2.10 其他后端文件

<div class="card">
  <h4><code>backend/routes/ramdomforest.py</code><span class="tag">旧占位模块</span></h4>
  <p><strong>文件功能：</strong>保留旧目录中的随机森林占位模块，当前不在主运行链路中。</p>
  <ul>
    <li><code>QuantitativeModel.__init__(model_name="random_forest")</code>：初始化占位模型名。</li>
    <li><code>QuantitativeModel.describe()</code>：返回占位模块状态说明。</li>
  </ul>
</div>

<div class="card">
  <h4><code>backend/requirements.txt</code><span class="tag">依赖清单</span></h4>
  <p><strong>文件功能：</strong>定义当前后端运行所需核心依赖。</p>
  <ul>
    <li><code>Flask</code>：Web 服务框架。</li>
    <li><code>flask-cors</code>：跨域支持。</li>
    <li><code>psycopg2-binary</code>：PostgreSQL 驱动。</li>
    <li><code>SQLAlchemy</code>：ORM 与数据库抽象。</li>
    <li><code>scikit-learn</code>：模型训练与预测。</li>
  </ul>
</div>

## 三、当前后端已落地接口清单

| 方法 | 路径 | 对应文件 | 作用 |
| --- | --- | --- | --- |
| GET | `/` | `backend/core/app_factory.py` | 返回后端服务就绪状态 |
| GET | `/api/health` | `backend/api/health.py` | 健康检查 |
| GET | `/api/market-data` | `backend/api/market.py` | 查询历史行情 |
| POST | `/api/data/market/resolve` | `backend/api/data.py` | 节点数据解析与预览 |
| GET | `/api/algorithms` | `backend/api/model.py` | 查询算法列表 |
| POST | `/api/models/train` | `backend/api/model.py` | 训练模型 |
| POST | `/api/models/predict` | `backend/api/model.py` | 基于模型或图结构预测 |
| POST | `/api/predict` | `backend/api/model.py` | 兼容旧路径的预测接口 |
| POST | `/api/graph/validate` | `backend/api/graph.py` | 校验图 |
| POST | `/api/graph/run` | `backend/api/graph.py` | 执行图 |
| GET | `/api/runs/<run_id>` | `backend/api/graph.py` | 查询图运行记录 |
| POST | `/api/ai/graph/generate` | `backend/api/ai.py` | 自然语言生成图 |
| POST | `/api/ai/graph/validate` | `backend/api/ai.py` | 校验 AI 图 |
| POST | `/api/ai/graph/repair` | `backend/api/ai.py` | 修复图 |
| POST | `/api/ai/analyze` | `backend/api/ai.py` | 分析图 |
| POST | `/api/backtest/run` | `backend/api/backtest.py` | 执行基础回测 |
| POST | `/api/paper/start` | `backend/api/paper.py` | 启动模拟交易会话 |
| POST | `/api/paper/stop` | `backend/api/paper.py` | 停止模拟交易会话 |
| POST | `/api/paper/account/reset` | `backend/api/paper.py` | 重置模拟账户 |
| GET | `/api/paper/account` | `backend/api/paper.py` | 查询账户 |
| GET | `/api/paper/positions` | `backend/api/paper.py` | 查询持仓 |
| GET | `/api/paper/orders` | `backend/api/paper.py` | 查询订单 |
| GET | `/api/paper/trades` | `backend/api/paper.py` | 查询成交 |
| POST | `/api/paper/order` | `backend/api/paper.py` | 提交模拟订单 |
| POST | `/api/paper/run` | `backend/api/paper.py` | 运行模拟策略 |
| GET | `/api/paper/session/<session_id>` | `backend/api/paper.py` | 查询会话详情 |
| GET | `/api/tasks/<task_id>` | `backend/api/tasks.py` | 查询任务状态 |

## 四、当前后端完成状态总结

1. 后端主骨架已经完成，代码不是单文件脚本，而是按 `api / services / dag / nodes / database / data / agents` 分层组织。
2. 行情链路已经真实接入 Eastmoney，并支持落库、查询、健康探针。
3. 模型训练已经不是纯 mock，`linear` 和 `random_forest` 可以基于本地行情数据训练并落盘。
4. DAG 能力已经具备“标准化 + 校验 + 拓扑执行 + 运行记录 + 快照保存”的基本闭环。
5. AI、回测、Paper Trading 已经有可运行后端接口，其中回测和部分节点执行结果仍偏轻量化/启发式，但接口闭环已经存在。
6. `backend/data/news.py` 和 `backend/routes/ramdomforest.py` 目前属于保留/示例性质文件，不是主运行链路核心。

</div>
