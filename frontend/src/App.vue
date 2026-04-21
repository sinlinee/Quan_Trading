<script setup>
import { onBeforeUnmount, onMounted } from "vue";

import GraphCanvas from "./components/GraphCanvas.vue";
import NodeLibrary from "./components/NodeLibrary.vue";
import SidePanel from "./components/SidePanel.vue";
import { familyMeta, familyOrder, useQuantFlow } from "./composables/useQuantFlow";

const flow = useQuantFlow();

const {
  status,
  statusLog,
  topStatus,
  graphStats,
  drawerOpen,
  activeFamily,
  searchText,
  naturalLanguagePrompt,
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
  setPaperTradingEnabled,
  resetPaperTrading,
  markToMarket,
  generateGraphFromPrompt,
  validateGraph,
  runPrediction,
} = flow;

function handleQuickAdd(type) {
  addNode(type, 180 + nodes.value.length * 24, 180 + (nodes.value.length % 3) * 32);
  drawerOpen.value = true;
}

async function handleGenerateGraph() {
  try {
    await generateGraphFromPrompt();
  } catch (error) {
    // 状态提示已在 composable 中处理
  }
}

async function handleValidateGraph() {
  try {
    await validateGraph();
  } catch (error) {
    // 状态提示已在 composable 中处理
  }
}

async function handlePredict() {
  try {
    await runPrediction();
  } catch (error) {
    // 状态提示已在 composable 中处理
  }
}

async function handlePaperSwitch(event) {
  const enabled = event.target.checked;
  try {
    await setPaperTradingEnabled(enabled);
  } catch (error) {
    event.target.checked = !enabled;
  }
}

function onKeydown(event) {
  if (event.key === "Escape") {
    cancelWire();
    drawerOpen.value = false;
    return;
  }

  if ((event.key === "Delete" || event.key === "Backspace") && selectedNodeId.value) {
    const tagName = document.activeElement?.tagName;
    const isTyping = tagName === "INPUT" || tagName === "TEXTAREA";
    if (!isTyping) {
      removeNode(selectedNodeId.value);
    }
  }
}

onMounted(async () => {
  window.addEventListener("keydown", onKeydown);
  await initialize();
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <div class="appShell">
    <header class="appTopbar">
      <div class="brandBlock">
        <div class="brandMark">量</div>
        <div>
          <div class="brandTitle">量化策略工作台</div>
          <div class="brandSubtitle">
            左侧股票，中间节点流，右侧财经新闻与预测结果
          </div>
        </div>
      </div>

      <div class="statusRow">
        <div
          v-for="item in topStatus"
          :key="item.key"
          class="statusPill"
          :class="`statusPill--${item.tone}`"
        >
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
        </div>
      </div>

      <div class="toolbar">
        <button class="toolbarButton toolbarButton--ghost" type="button" @click="drawerOpen = !drawerOpen">
          {{ drawerOpen ? "隐藏节点" : "节点抽屉" }}
        </button>
        <button class="toolbarButton toolbarButton--ghost" type="button" @click="autoLayout">
          自动排布
        </button>
        <button
          class="toolbarButton toolbarButton--ghost"
          type="button"
          :disabled="validationLoading"
          @click="handleValidateGraph"
        >
          {{ validationLoading ? "校验中..." : "校验 DAG" }}
        </button>
        <button
          class="toolbarButton toolbarButton--primary"
          type="button"
          :disabled="predictionLoading"
          @click="handlePredict"
        >
          {{ predictionLoading ? "预测中..." : "开始预测" }}
        </button>
        <button class="toolbarButton toolbarButton--danger" type="button" @click="clearGraph">
          清空画布
        </button>
        <label class="switchField">
          <span>模拟交易</span>
          <input
            type="checkbox"
            :checked="paperState.status === 'running'"
            :disabled="paperLoading || !paperState.enabled"
            @change="handlePaperSwitch"
          />
          <span class="switchTrack"></span>
        </label>
      </div>
    </header>

    <main class="workspace">
      <aside class="stockRail">
        <section class="panel railHero">
          <div class="panelEyebrow">股票列表</div>
          <h1 class="railTitle">A 股观察</h1>
          <div v-if="stockHeadline" class="stockHeadline">
            <div>
              <div class="stockHeadline__name">{{ stockHeadline.name }}</div>
              <div class="stockHeadline__symbol">{{ stockHeadline.symbol }}</div>
            </div>
            <div class="stockHeadline__quote">
              <div class="stockHeadline__price">{{ stockHeadline.price.toFixed(2) }}</div>
              <div
                class="stockHeadline__change"
                :class="stockHeadline.changePercent >= 0 ? 'is-up' : 'is-down'"
              >
                {{ stockHeadline.changeLabel }}
              </div>
            </div>
          </div>
        </section>

        <section class="panel stockListPanel">
          <div class="panelEyebrow">自选股票</div>
          <div class="stockList">
            <button
              v-for="item in stockCards"
              :key="item.symbol"
              type="button"
              class="stockCard"
              :class="{ 'stockCard--active': selectedSymbol === item.symbol }"
              @click="selectedSymbol = item.symbol"
            >
              <div>
                <div class="stockCard__name">{{ item.name }}</div>
                <div class="stockCard__symbol">{{ item.symbol }}</div>
              </div>
              <div class="stockCard__quote">
                <div>{{ item.price ? item.price.toFixed(2) : "--" }}</div>
                <div :class="item.changePercent >= 0 ? 'is-up' : 'is-down'">
                  {{ item.price ? `${item.changePercent >= 0 ? "+" : ""}${item.changePercent.toFixed(2)}%` : "--" }}
                </div>
              </div>
            </button>
          </div>
        </section>

        <section class="panel railMetaPanel">
          <div class="panelEyebrow">画布概览</div>
          <div class="railMetaGrid">
            <div class="metricTile">
              <span>节点数</span>
              <strong>{{ graphStats.nodeCount }}</strong>
            </div>
            <div class="metricTile">
              <span>连线数</span>
              <strong>{{ graphStats.edgeCount }}</strong>
            </div>
            <div class="metricTile">
              <span>图状态</span>
              <strong>
                {{
                  graphStats.valid == null
                    ? "未校验"
                    : graphStats.valid
                      ? "有效"
                      : "无效"
                }}
              </strong>
            </div>
            <div class="metricTile">
              <span>模拟交易</span>
              <strong>{{ paperState.status }}</strong>
            </div>
          </div>
        </section>
      </aside>

      <section class="canvasColumn">
        <GraphCanvas
          :nodes="nodes"
          :edges="edges"
          :family-meta="familyMeta"
          :selected-node-id="selectedNodeId"
          :wiring-from="wiringFrom"
          :selected-stock="selectedStock"
          :selected-quote="selectedQuote"
          :graph-validation="graphValidation"
          :status="status"
          :prediction-loading="predictionLoading"
          @select-node="selectNode"
          @add-node="addNode"
          @move-node="moveNode"
          @remove-node="removeNode"
          @toggle-wire-start="toggleWireStart"
          @connect-wire="connectWire"
          @cancel-wire="cancelWire"
        />

        <NodeLibrary
          :open="drawerOpen"
          :visible-templates="visibleTemplates"
          :family-order="familyOrder"
          :family-meta="familyMeta"
          :active-family="activeFamily"
          :search-text="searchText"
          @close="drawerOpen = false"
          @update:activeFamily="activeFamily = $event"
          @update:searchText="searchText = $event"
          @add-template="handleQuickAdd"
        />

        <div class="composerWrap">
          <div class="composer">
            <div class="composer__label">自然语言生成节点流</div>
            <div class="composer__row">
              <input
                v-model="naturalLanguagePrompt"
                type="text"
                placeholder="例如：用 XGBoost 做贵州茅台短线涨跌幅预测，加入动量因子和风险控制"
              />
              <button
                class="toolbarButton toolbarButton--primary"
                type="button"
                :disabled="graphLoading"
                @click="handleGenerateGraph"
              >
                {{ graphLoading ? "生成中..." : "生成 DAG" }}
              </button>
            </div>
            <div class="composer__status">
              <span>{{ status }}</span>
              <span v-if="statusLog[0]" class="composer__time">{{ statusLog[0].time }}</span>
            </div>
          </div>
        </div>
      </section>

      <SidePanel
        :mode="rightPanelMode"
        :selected-stock="selectedStock"
        :selected-quote="selectedQuote"
        :market-rows="selectedMarketRows"
        :news-state="selectedNews"
        :prediction-result="predictionResult"
        :prediction-loading="predictionLoading"
        :paper-state="paperState"
        :paper-loading="paperLoading"
        :selected-node="selectedNode"
        :graph-validation="graphValidation"
        @mark-to-market="markToMarket"
        @reset-paper="resetPaperTrading"
      />
    </main>
  </div>
</template>
