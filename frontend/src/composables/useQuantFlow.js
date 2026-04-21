import { computed, reactive, ref, watch } from "vue";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000"
).replace(/\/$/, "");

const DEFAULT_WATCHLIST = [
  { symbol: "000001.SZ", name: "平安银行" },
  { symbol: "600519.SH", name: "贵州茅台" },
  { symbol: "300750.SZ", name: "宁德时代" },
  { symbol: "601318.SH", name: "中国平安" },
  { symbol: "000333.SZ", name: "美的集团" },
];

export const familyOrder = [
  "data",
  "feature",
  "model",
  "signal",
  "portfolio",
  "execution",
  "backtest",
];

export const familyMeta = {
  all: { label: "全部", short: "全部" },
  data: { label: "数据", short: "数据" },
  feature: { label: "因子", short: "因子" },
  model: { label: "模型", short: "模型" },
  signal: { label: "信号", short: "信号" },
  portfolio: { label: "组合", short: "组合" },
  execution: { label: "执行", short: "执行" },
  backtest: { label: "回测", short: "回测" },
  generic: { label: "其他", short: "其他" },
};

const NODE_TEMPLATES = [
  {
    type: "marketdata",
    label: "行情数据",
    family: "data",
    description: "读取股票历史行情，作为整条策略链的起点。",
    meta: "行情输入",
    defaultParams: { period: "day", adjust: "none" },
  },
  {
    type: "alternativedata",
    label: "扩展数据",
    family: "data",
    description: "接入补充数据源，为策略提供额外信息。",
    meta: "外部数据",
    defaultParams: {},
  },
  {
    type: "momentum",
    label: "动量因子",
    family: "feature",
    description: "构造动量类因子，适合趋势型策略。",
    meta: "趋势因子",
    defaultParams: { window: 20 },
  },
  {
    type: "fundamental",
    label: "基本面因子",
    family: "feature",
    description: "整理基本面相关特征，适合稳健策略。",
    meta: "基本面",
    defaultParams: {},
  },
  {
    type: "mean_reversion",
    label: "均值回归",
    family: "feature",
    description: "构造均值回归因子，适合震荡市场。",
    meta: "回归因子",
    defaultParams: { window: 10 },
  },
  {
    type: "feature_engineering",
    label: "特征工程",
    family: "feature",
    description: "统一做特征清洗、拼接和衍生处理。",
    meta: "特征处理",
    defaultParams: {},
  },
  {
    type: "linear",
    label: "线性回归",
    family: "model",
    description: "基线模型，训练快，便于解释。",
    meta: "基线模型",
    defaultParams: {},
  },
  {
    type: "random_forest",
    label: "随机森林",
    family: "model",
    description: "树模型，适合快速做非线性拟合。",
    meta: "树模型",
    defaultParams: { nEstimators: 200 },
  },
  {
    type: "xgboost",
    label: "XGBoost",
    family: "model",
    description: "推荐的结构化数据模型，适合行情预测。",
    meta: "推荐模型",
    defaultParams: {},
  },
  {
    type: "lightgbm",
    label: "LightGBM",
    family: "model",
    description: "高效梯度提升树，适合更大样本量。",
    meta: "高效训练",
    defaultParams: {},
  },
  {
    type: "lstm",
    label: "LSTM",
    family: "model",
    description: "时序神经网络模型，适合长短期模式学习。",
    meta: "时序网络",
    defaultParams: {},
  },
  {
    type: "signal",
    label: "信号输出",
    family: "signal",
    description: "把模型输出转成买卖方向或持有建议。",
    meta: "决策输出",
    defaultParams: {},
  },
  {
    type: "predict",
    label: "预测输出",
    family: "signal",
    description: "执行预测节点，产出最终结果值。",
    meta: "预测节点",
    defaultParams: {},
  },
  {
    type: "signal_to_order",
    label: "信号转订单",
    family: "execution",
    description: "将信号转换成订单意图或执行指令。",
    meta: "执行转换",
    defaultParams: {},
  },
  {
    type: "order_executor",
    label: "订单执行",
    family: "execution",
    description: "对接执行层，形成可交易动作。",
    meta: "执行落地",
    defaultParams: {},
  },
  {
    type: "risk_control",
    label: "风险控制",
    family: "portfolio",
    description: "限制仓位、回撤和单笔风险暴露。",
    meta: "风险管理",
    defaultParams: {},
  },
  {
    type: "portfolio",
    label: "组合构建",
    family: "portfolio",
    description: "组织组合权重和持仓约束。",
    meta: "组合管理",
    defaultParams: {},
  },
  {
    type: "backtest",
    label: "回测",
    family: "backtest",
    description: "用于检验策略闭环和历史表现。",
    meta: "结果验证",
    defaultParams: {},
  },
];

const MODEL_TYPES = new Set([
  "linear",
  "random_forest",
  "rf",
  "xgboost",
  "xgb",
  "lightgbm",
  "lstm",
  "train_model",
]);

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function nowTime() {
  return new Date().toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function normalizeNodeType(type) {
  return String(type || "").trim().toLowerCase();
}

function normalizeAlgorithm(type) {
  const normalized = normalizeNodeType(type);
  if (normalized === "rf") return "random_forest";
  if (normalized === "xgb") return "xgboost";
  if (normalized === "train_model") return "xgboost";
  return normalized || "xgboost";
}

function inferFamily(type) {
  const normalized = normalizeNodeType(type);
  const template = NODE_TEMPLATES.find((item) => item.type === normalized);
  return template?.family || "generic";
}

function ensureNumber(value, fallback = 0) {
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : fallback;
}

function formatSignedPercent(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "--";
  return `${numeric >= 0 ? "+" : ""}${numeric.toFixed(2)}%`;
}

function formatSymbolAlias(symbol) {
  const text = String(symbol || "").trim().toUpperCase();
  if (!text) return [];
  const aliases = [text];
  if (text.includes(".")) {
    const [left, right] = text.split(".");
    aliases.push(left);
    aliases.push(`${right}${left}`);
  }
  return Array.from(new Set(aliases.filter(Boolean)));
}

function toNodePosition(node, index) {
  const ui = node?.ui && typeof node.ui === "object" ? node.ui : {};
  const x = ensureNumber(ui.x, 120 + index * 240);
  const y = ensureNumber(ui.y, 160);
  return { x, y };
}

function normalizeLayout(nodes) {
  if (!nodes.length) return nodes;

  const yValues = nodes.map((node) => ensureNumber(node.y, 0));
  const minY = Math.min(...yValues);
  const maxY = Math.max(...yValues);
  if (maxY - minY > 24) {
    return nodes;
  }

  return nodes.map((node, index) => ({
    ...node,
    y: node.y + (index % 3) * 96,
  }));
}

async function requestJson(path, options = {}) {
  const { allowNonOk = false, ...fetchOptions } = options;
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(fetchOptions.headers || {}),
    },
    ...fetchOptions,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok && !allowNonOk) {
    throw new Error(data.error || `请求失败：${response.status}`);
  }

  return {
    ...data,
    __httpOk: response.ok,
    __httpStatus: response.status,
  };
}

export function useQuantFlow() {
  const status = ref("等待加载");
  const statusLog = ref([]);
  const backendHealth = ref(null);
  const graphValidation = ref(null);

  const drawerOpen = ref(false);
  const activeFamily = ref("all");
  const searchText = ref("");
  const naturalLanguagePrompt = ref("");

  const watchlist = ref(DEFAULT_WATCHLIST.map((item) => ({ ...item })));
  const selectedSymbol = ref(DEFAULT_WATCHLIST[0].symbol);
  const marketState = reactive({});
  const newsState = reactive({});

  const nodes = ref([]);
  const edges = ref([]);
  const selectedNodeId = ref(null);
  const wiringFrom = ref(null);

  const graphLoading = ref(false);
  const validationLoading = ref(false);
  const predictionLoading = ref(false);
  const paperLoading = ref(false);

  const rightPanelMode = ref("news");
  const predictionResult = ref(null);

  const paperState = reactive({
    enabled: false,
    hasSession: false,
    sessionId: null,
    status: "idle",
    autoRefresh: {
      running: false,
      intervalSec: 60,
      lastRunAt: null,
      lastSuccessAt: null,
      lastError: null,
    },
    account: null,
    positions: [],
    orders: [],
    trades: [],
    equityCurve: [],
  });

  function pushStatus(message) {
    status.value = message;
    statusLog.value.unshift({
      id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      text: message,
      time: nowTime(),
    });
    statusLog.value = statusLog.value.slice(0, 14);
  }

  function buildGraphPayload() {
    return {
      graph: {
        nodes: nodes.value.map((node) => ({
          id: String(node.id),
          type: node.type,
          label: node.label,
          family: node.family,
          params: clone(node.params || {}),
          ui: {
            x: Math.round(ensureNumber(node.x)),
            y: Math.round(ensureNumber(node.y)),
          },
        })),
        edges: edges.value.map((edge) => ({
          id: edge.id,
          source: String(edge.source),
          target: String(edge.target),
        })),
      },
    };
  }

  function getTemplate(type) {
    return NODE_TEMPLATES.find((item) => item.type === normalizeNodeType(type)) || null;
  }

  function createNodeFromTemplate(template, x = 140, y = 160) {
    const suffix = nodes.value.length + 1;
    return {
      id: `node_${Date.now().toString(36)}_${suffix}`,
      type: template.type,
      label: template.label,
      family: template.family,
      meta: template.meta,
      params: {
        ...(template.defaultParams || {}),
        ...(template.family === "data" ? { symbol: selectedSymbol.value } : {}),
      },
      x,
      y,
    };
  }

  function addNode(type, x = 140, y = 160) {
    const template = getTemplate(type);
    if (!template) return;
    const node = createNodeFromTemplate(template, x, y);
    nodes.value = [...nodes.value, node];
    selectedNodeId.value = node.id;
    pushStatus(`已添加节点：${node.label}`);
  }

  function removeNode(nodeId) {
    nodes.value = nodes.value.filter((node) => node.id !== nodeId);
    edges.value = edges.value.filter(
      (edge) => edge.source !== nodeId && edge.target !== nodeId
    );
    if (selectedNodeId.value === nodeId) {
      selectedNodeId.value = null;
    }
    if (wiringFrom.value === nodeId) {
      wiringFrom.value = null;
    }
    pushStatus("已删除节点");
  }

  function moveNode(nodeId, x, y) {
    nodes.value = nodes.value.map((node) =>
      node.id === nodeId ? { ...node, x, y } : node
    );
  }

  function selectNode(nodeId) {
    selectedNodeId.value = nodeId;
  }

  function toggleWireStart(nodeId) {
    wiringFrom.value = wiringFrom.value === nodeId ? null : nodeId;
  }

  function cancelWire() {
    wiringFrom.value = null;
  }

  function connectWire(targetId) {
    if (!wiringFrom.value || wiringFrom.value === targetId) {
      wiringFrom.value = null;
      return;
    }

    const sourceId = wiringFrom.value;
    const exists = edges.value.some(
      (edge) => edge.source === sourceId && edge.target === targetId
    );
    if (exists) {
      wiringFrom.value = null;
      pushStatus("该连线已存在");
      return;
    }

    edges.value = [
      ...edges.value,
      {
        id: `edge_${Date.now().toString(36)}_${edges.value.length + 1}`,
        source: sourceId,
        target: targetId,
      },
    ];
    wiringFrom.value = null;
    pushStatus("已连接节点");
  }

  function applyGraph(graph) {
    const nextNodes = Array.isArray(graph?.nodes) ? graph.nodes : [];
    const nextEdges = Array.isArray(graph?.edges) ? graph.edges : [];

    nodes.value = normalizeLayout(
      nextNodes.map((node, index) => {
        const position = toNodePosition(node, index);
        return {
          id: String(node.id),
          type: normalizeNodeType(node.type),
          label: String(node.label || node.type || "节点"),
          family: node.family || inferFamily(node.type),
          meta: getTemplate(node.type)?.meta || "策略节点",
          params: clone(node.params || {}),
          x: position.x,
          y: position.y,
        };
      })
    );

    edges.value = nextEdges.map((edge, index) => ({
      id: String(edge.id || `edge_${index + 1}`),
      source: String(edge.source || edge.from),
      target: String(edge.target || edge.to),
    }));

    selectedNodeId.value = null;
    wiringFrom.value = null;
  }

  function autoLayout() {
    if (!nodes.value.length) return;
    const grouped = {};
    for (const node of nodes.value) {
      const family = node.family || "generic";
      if (!grouped[family]) grouped[family] = [];
      grouped[family].push(node);
    }

    let colIndex = 0;
    const next = [];
    for (const family of [...familyOrder, "generic"]) {
      const items = grouped[family] || [];
      if (!items.length) continue;
      items.forEach((node, rowIndex) => {
        next.push({
          ...node,
          x: 140 + colIndex * 250,
          y: 120 + rowIndex * 170,
        });
      });
      colIndex += 1;
    }
    nodes.value = next;
    pushStatus("已自动排布节点");
  }

  function clearGraph() {
    nodes.value = [];
    edges.value = [];
    graphValidation.value = null;
    selectedNodeId.value = null;
    predictionResult.value = null;
    rightPanelMode.value = "news";
    pushStatus("已清空画布");
  }

  async function checkHealth() {
    backendHealth.value = await requestJson("/api/health");
    paperState.enabled = Boolean(backendHealth.value?.paperTrading?.enabled);
    pushStatus(
      backendHealth.value.status === "ok"
        ? "后端健康检查通过"
        : "后端处于降级状态"
    );
    return backendHealth.value;
  }

  async function loadMarketData(symbol = selectedSymbol.value, limit = 80) {
    if (!symbol) return null;
    marketState[symbol] = {
      ...(marketState[symbol] || {}),
      loading: true,
      error: null,
      rows: marketState[symbol]?.rows || [],
    };

    try {
      const result = await requestJson(
        `/api/market-data?symbol=${encodeURIComponent(symbol)}&limit=${limit}`
      );
      marketState[symbol] = {
        loading: false,
        error: null,
        rows: Array.isArray(result.data) ? result.data : [],
        meta: result,
      };
      return result;
    } catch (error) {
      marketState[symbol] = {
        loading: false,
        error: error.message,
        rows: [],
        meta: null,
      };
      pushStatus(`行情加载失败：${error.message}`);
      throw error;
    }
  }

  async function loadNews(symbol = selectedSymbol.value) {
    const stock = watchlist.value.find((item) => item.symbol === symbol);
    newsState[symbol] = {
      ...(newsState[symbol] || {}),
      loading: true,
      error: null,
      items: newsState[symbol]?.items || [],
    };

    try {
      const result = await requestJson("/api/ai/news", {
        method: "POST",
        body: JSON.stringify({
          symbol,
          companyName: stock?.name,
          aliases: [...formatSymbolAlias(symbol), stock?.name].filter(Boolean),
          limit: 8,
        }),
      });
      newsState[symbol] = {
        loading: false,
        error: null,
        items: Array.isArray(result.news) ? result.news : [],
        meta: result,
      };
      return result;
    } catch (error) {
      newsState[symbol] = {
        loading: false,
        error: error.message,
        items: [],
        meta: null,
      };
      pushStatus(`新闻加载失败：${error.message}`);
      throw error;
    }
  }

  async function refreshPaperState() {
    const health = backendHealth.value || (await checkHealth());
    const paperHealth = health?.paperTrading || {};
    paperState.hasSession = Boolean(paperHealth.hasSession);
    paperState.sessionId = paperHealth.sessionId || null;
    paperState.status = paperHealth.status || "idle";
    paperState.autoRefresh = clone(
      paperHealth.autoRefresh || paperState.autoRefresh || {}
    );

    if (!paperHealth.hasSession || !paperHealth.sessionId) {
      paperState.account = null;
      paperState.positions = [];
      paperState.orders = [];
      paperState.trades = [];
      paperState.equityCurve = [];
      return paperState;
    }

    const session = await requestJson(
      `/api/paper/session/${encodeURIComponent(paperHealth.sessionId)}`
    );
    const autoRefresh = await requestJson("/api/paper/auto-refresh");

    paperState.hasSession = true;
    paperState.sessionId = session.sessionId || paperHealth.sessionId;
    paperState.status = session.status || "running";
    paperState.account = session.account || null;
    paperState.positions = Array.isArray(session.positions) ? session.positions : [];
    paperState.orders = Array.isArray(session.orders) ? session.orders : [];
    paperState.trades = Array.isArray(session.trades) ? session.trades : [];
    paperState.equityCurve = Array.isArray(session.equity_curve)
      ? session.equity_curve
      : [];
    paperState.autoRefresh = autoRefresh || paperState.autoRefresh;
    return paperState;
  }

  async function setPaperTradingEnabled(enabled) {
    if (!paperState.enabled) {
      pushStatus("后端未启用模拟交易");
      return;
    }

    paperLoading.value = true;
    try {
      if (enabled) {
        await requestJson("/api/paper/start", {
          method: "POST",
          body: JSON.stringify({ initialCash: 1000000 }),
        });
        await requestJson("/api/paper/auto-refresh/start", {
          method: "POST",
          body: JSON.stringify({
            intervalSec: 60,
            tradingHoursOnly: true,
            markets: ["CN"],
          }),
        });
        pushStatus("模拟交易已启动");
      } else {
        try {
          await requestJson("/api/paper/auto-refresh/stop", { method: "POST" });
        } catch (error) {
          // noop
        }
        await requestJson("/api/paper/stop", { method: "POST" });
        pushStatus("模拟交易已停止");
      }
      await checkHealth();
      await refreshPaperState();
    } finally {
      paperLoading.value = false;
    }
  }

  async function resetPaperTrading() {
    paperLoading.value = true;
    try {
      await requestJson("/api/paper/account/reset", {
        method: "POST",
        body: JSON.stringify({ initialCash: 1000000 }),
      });
      await refreshPaperState();
      pushStatus("模拟账户已重置");
    } finally {
      paperLoading.value = false;
    }
  }

  async function markToMarket() {
    if (!paperState.hasSession) return;
    paperLoading.value = true;
    try {
      await requestJson("/api/paper/mark-to-market", {
        method: "POST",
        body: JSON.stringify({ appendEquityPoint: true }),
      });
      await refreshPaperState();
      pushStatus("已刷新模拟持仓市值");
    } finally {
      paperLoading.value = false;
    }
  }

  async function generateGraphFromPrompt() {
    const prompt = naturalLanguagePrompt.value.trim();
    if (!prompt) {
      pushStatus("请输入策略描述");
      return null;
    }

    graphLoading.value = true;
    try {
      const result = await requestJson("/api/ai/graph/generate", {
        method: "POST",
        allowNonOk: true,
        body: JSON.stringify({ prompt }),
      });
      applyGraph(result.graph || result.validation?.graph || { nodes: [], edges: [] });
      graphValidation.value = result.validation || null;
      rightPanelMode.value = "news";
      predictionResult.value = null;
      pushStatus(result.valid ? "已根据自然语言生成 DAG" : "DAG 已生成，但仍需修正");
      return result;
    } catch (error) {
      pushStatus(`生成失败：${error.message}`);
      throw error;
    } finally {
      graphLoading.value = false;
    }
  }

  async function validateGraph() {
    if (!nodes.value.length) {
      throw new Error("画布为空，无法校验。");
    }

    validationLoading.value = true;
    try {
      const result = await requestJson("/api/graph/validate", {
        method: "POST",
        allowNonOk: true,
        body: JSON.stringify(buildGraphPayload()),
      });
      graphValidation.value = result;
      pushStatus(result.valid ? "DAG 校验通过" : "DAG 校验未通过");
      return result;
    } catch (error) {
      if (error.message) {
        pushStatus(`校验失败：${error.message}`);
      }
      throw error;
    } finally {
      validationLoading.value = false;
    }
  }

  function inferAlgorithmFromGraph() {
    const modelNode = nodes.value.find((node) => MODEL_TYPES.has(node.type));
    return normalizeAlgorithm(modelNode?.type || "xgboost");
  }

  async function runPrediction() {
    const symbol = selectedSymbol.value;
    if (!symbol) {
      throw new Error("请先选择股票。");
    }
    if (!nodes.value.length) {
      throw new Error("请先构建或生成 DAG。");
    }

    predictionLoading.value = true;
    try {
      const validation = await validateGraph();
      if (!validation.valid) {
        throw new Error(validation.errors?.join("；") || "DAG 校验失败。");
      }

      const algorithm = inferAlgorithmFromGraph();
      const stock = selectedStock.value;

      const train = await requestJson("/api/models/train", {
        method: "POST",
        body: JSON.stringify({
          algorithm,
          symbol,
          targetDays: 1,
          limit: 240,
        }),
      });

      const prediction = await requestJson("/api/predict", {
        method: "POST",
        body: JSON.stringify({
          algorithm,
          modelId: train.result?.modelId,
          symbol,
          limit: 120,
        }),
      });

      const review = await requestJson("/api/ai/prediction/news-review", {
        method: "POST",
        body: JSON.stringify({
          symbol,
          companyName: stock?.name,
          aliases: [...formatSymbolAlias(symbol), stock?.name].filter(Boolean),
          prediction: prediction.prediction,
          newsLimit: 6,
        }),
      });

      predictionResult.value = {
        symbol,
        stockName: stock?.name || symbol,
        algorithm,
        train: train.result || null,
        prediction,
        review,
      };
      rightPanelMode.value = "prediction";
      pushStatus("预测完成，右侧已切换到预测结果");
      return predictionResult.value;
    } catch (error) {
      pushStatus(`预测失败：${error.message}`);
      throw error;
    } finally {
      predictionLoading.value = false;
    }
  }

  async function initialize() {
    await checkHealth();
    await Promise.allSettled([
      loadMarketData(selectedSymbol.value),
      loadNews(selectedSymbol.value),
      refreshPaperState(),
    ]);
  }

  watch(selectedSymbol, async (symbol, previousSymbol) => {
    if (!symbol || symbol === previousSymbol) return;
    rightPanelMode.value = "news";
    predictionResult.value = null;
    await Promise.allSettled([loadMarketData(symbol), loadNews(symbol)]);
  });

  const visibleTemplates = computed(() => {
    const keyword = searchText.value.trim().toLowerCase();
    return NODE_TEMPLATES.filter((template) => {
      const familyOk =
        activeFamily.value === "all" || template.family === activeFamily.value;
      if (!familyOk) return false;
      if (!keyword) return true;
      return [template.label, template.type, template.description, template.meta]
        .join(" ")
        .toLowerCase()
        .includes(keyword);
    });
  });

  const selectedNode = computed(
    () => nodes.value.find((node) => node.id === selectedNodeId.value) || null
  );

  const selectedStock = computed(
    () => watchlist.value.find((item) => item.symbol === selectedSymbol.value) || null
  );

  const selectedMarketRows = computed(
    () => marketState[selectedSymbol.value]?.rows || []
  );

  const selectedQuote = computed(() => {
    const rows = selectedMarketRows.value;
    if (!rows.length) return null;
    const latest = rows[rows.length - 1];
    const previous = rows[rows.length - 2] || latest;
    const change = ensureNumber(latest.close) - ensureNumber(previous.close);
    const changePercent = previous.close
      ? (change / ensureNumber(previous.close, 1)) * 100
      : 0;
    return {
      latest,
      previous,
      price: ensureNumber(latest.close),
      change,
      changePercent,
    };
  });

  const selectedNews = computed(
    () =>
      newsState[selectedSymbol.value] || {
        loading: false,
        error: null,
        items: [],
        meta: null,
      }
  );

  const stockCards = computed(() =>
    watchlist.value.map((stock) => {
      const rows = marketState[stock.symbol]?.rows || [];
      const latest = rows[rows.length - 1];
      const previous = rows[rows.length - 2] || latest;
      const price = ensureNumber(latest?.close, 0);
      const base = ensureNumber(previous?.close, price || 1);
      const changePercent = base ? ((price - base) / base) * 100 : 0;
      return {
        ...stock,
        price,
        changePercent,
      };
    })
  );

  const graphStats = computed(() => ({
    nodeCount: nodes.value.length,
    edgeCount: edges.value.length,
    valid: graphValidation.value?.valid ?? null,
  }));

  const topStatus = computed(() => [
    {
      key: "backend",
      label: "后端",
      value: backendHealth.value?.status || "--",
      tone: backendHealth.value?.status === "ok" ? "positive" : "warning",
    },
    {
      key: "llm",
      label: "大模型",
      value: backendHealth.value?.ai?.llmConfigured ? "可用" : "离线",
      tone: backendHealth.value?.ai?.llmConfigured ? "positive" : "warning",
    },
    {
      key: "paper",
      label: "模拟交易",
      value:
        paperState.status === "running"
          ? "运行中"
          : paperState.status === "idle"
            ? "未启动"
            : paperState.status,
      tone: paperState.status === "running" ? "positive" : "neutral",
    },
    {
      key: "graph",
      label: "图状态",
      value:
        graphValidation.value == null
          ? "未校验"
          : graphValidation.value.valid
            ? "有效"
            : "无效",
      tone:
        graphValidation.value == null
          ? "neutral"
          : graphValidation.value.valid
            ? "positive"
            : "danger",
    },
  ]);

  const stockHeadline = computed(() => {
    const quote = selectedQuote.value;
    if (!quote) return null;
    return {
      symbol: selectedSymbol.value,
      name: selectedStock.value?.name || selectedSymbol.value,
      price: quote.price,
      changePercent: quote.changePercent,
      changeLabel: formatSignedPercent(quote.changePercent),
    };
  });

  return {
    apiBaseUrl: API_BASE_URL,
    familyMeta,
    familyOrder,
    status,
    statusLog,
    topStatus,
    graphStats,
    drawerOpen,
    activeFamily,
    searchText,
    naturalLanguagePrompt,
    watchlist,
    stockCards,
    selectedSymbol,
    selectedStock,
    selectedQuote,
    stockHeadline,
    selectedMarketRows,
    selectedNews,
    nodes,
    edges,
    selectedNodeId,
    selectedNode,
    wiringFrom,
    graphValidation,
    graphLoading,
    validationLoading,
    predictionLoading,
    rightPanelMode,
    predictionResult,
    paperState,
    paperLoading,
    visibleTemplates,
    initialize,
    addNode,
    removeNode,
    moveNode,
    selectNode,
    toggleWireStart,
    cancelWire,
    connectWire,
    autoLayout,
    clearGraph,
    getTemplate,
    setPaperTradingEnabled,
    resetPaperTrading,
    markToMarket,
    checkHealth,
    refreshPaperState,
    loadMarketData,
    loadNews,
    generateGraphFromPrompt,
    validateGraph,
    runPrediction,
  };
}
