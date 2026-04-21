<script setup>
import { computed } from "vue";

const props = defineProps({
  mode: {
    type: String,
    required: true,
  },
  selectedStock: {
    type: Object,
    default: null,
  },
  selectedQuote: {
    type: Object,
    default: null,
  },
  marketRows: {
    type: Array,
    required: true,
  },
  newsState: {
    type: Object,
    required: true,
  },
  predictionResult: {
    type: Object,
    default: null,
  },
  predictionLoading: {
    type: Boolean,
    default: false,
  },
  paperState: {
    type: Object,
    required: true,
  },
  paperLoading: {
    type: Boolean,
    default: false,
  },
  selectedNode: {
    type: Object,
    default: null,
  },
  graphValidation: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits(["mark-to-market", "reset-paper"]);

const newsItems = computed(() =>
  Array.isArray(props.newsState?.items) ? props.newsState.items : []
);

const review = computed(() => props.predictionResult?.review?.assessment || null);
const baseline = computed(() => props.predictionResult?.prediction?.prediction || null);
const training = computed(() => props.predictionResult?.train || null);

const candles = computed(() => {
  const rows = props.marketRows.slice(-30);
  if (!rows.length) return [];
  const highs = rows.map((row) => Number(row.high));
  const lows = rows.map((row) => Number(row.low));
  const min = Math.min(...lows);
  const max = Math.max(...highs);
  const range = Math.max(0.01, max - min);

  return rows.map((row, index) => {
    const x = 14 + index * 10;
    const open = Number(row.open);
    const close = Number(row.close);
    const high = Number(row.high);
    const low = Number(row.low);
    const top = ((max - Math.max(open, close)) / range) * 150 + 8;
    const bodyHeight = Math.max(2, (Math.abs(open - close) / range) * 150);
    const wickTop = ((max - high) / range) * 150 + 8;
    const wickBottom = ((max - low) / range) * 150 + 8;
    return {
      key: `${row.trade_date}_${index}`,
      x,
      bodyY: top,
      bodyHeight,
      wickTop,
      wickBottom,
      up: close >= open,
    };
  });
});

const latestPaperEquity = computed(
  () => Number(props.paperState?.account?.total_equity || 0)
);

function signedPercent(value, digits = 2) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "--";
  return `${numeric >= 0 ? "+" : ""}${numeric.toFixed(digits)}%`;
}

function decimalPercent(value, digits = 2) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "--";
  return `${(numeric * 100).toFixed(digits)}%`;
}

function decimalNumber(value, digits = 2) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "--";
  return numeric.toFixed(digits);
}
</script>

<template>
  <aside class="sidePanel">
    <div class="panel sidePanel__hero">
      <div class="panelEyebrow">
        {{ mode === "prediction" ? "预测结果" : "财经新闻" }}
      </div>
      <div class="sidePanel__heroTitle">
        {{ selectedStock?.name || "未选择股票" }}
      </div>
      <div class="sidePanel__heroMeta">
        <span>{{ selectedStock?.symbol }}</span>
        <span v-if="selectedQuote">
          {{ selectedQuote.price.toFixed(2) }}
        </span>
        <span
          v-if="selectedQuote"
          :class="selectedQuote.changePercent >= 0 ? 'is-up' : 'is-down'"
        >
          {{ signedPercent(selectedQuote.changePercent) }}
        </span>
      </div>
    </div>

    <transition name="panel-fade" mode="out-in">
      <section v-if="mode === 'prediction' && predictionResult" key="prediction" class="sideStack">
        <article class="panel resultHero">
          <div>
            <div class="panelEyebrow">明日判断</div>
            <div class="resultHero__signal">
              {{ baseline?.signal || "HOLD" }}
            </div>
          </div>
          <div class="resultHero__stats">
            <div class="resultHero__value" :class="review?.predictedReturn >= 0 ? 'is-up' : 'is-down'">
              {{ review ? decimalPercent(review.predictedReturn) : "--" }}
            </div>
            <div class="resultHero__caption">
              明日预期涨幅
            </div>
          </div>
        </article>

        <article class="panel chartPanel">
          <div class="chartPanel__head">
            <div>
              <div class="panelEyebrow">K 线</div>
              <div class="chartPanel__title">最近 30 根 K 线</div>
            </div>
            <div class="chartPanel__legend">
              <span class="legendUp">涨</span>
              <span class="legendDown">跌</span>
            </div>
          </div>
          <svg class="candlestickChart" viewBox="0 0 320 170" preserveAspectRatio="none">
            <g v-for="item in candles" :key="item.key">
              <line
                :x1="item.x + 3"
                :x2="item.x + 3"
                :y1="item.wickTop"
                :y2="item.wickBottom"
                :stroke="item.up ? '#3ecf8e' : '#ff7a59'"
                stroke-width="1.2"
              />
              <rect
                :x="item.x"
                :y="item.bodyY"
                width="6"
                :height="item.bodyHeight"
                rx="2"
                :fill="item.up ? '#3ecf8e' : '#ff7a59'"
              />
            </g>
          </svg>
        </article>

        <article class="panel detailGrid">
          <div class="detailTile">
            <span>预测价格</span>
            <strong>{{ decimalNumber(baseline?.predictedPrice) }}</strong>
          </div>
          <div class="detailTile">
            <span>最新收盘</span>
            <strong>{{ decimalNumber(predictionResult.prediction?.latestClose) }}</strong>
          </div>
          <div class="detailTile">
            <span>模型置信度</span>
            <strong>{{ decimalPercent(baseline?.confidence) }}</strong>
          </div>
          <div class="detailTile">
            <span>修正后方向</span>
            <strong>{{ review?.direction || "--" }}</strong>
          </div>
          <div class="detailTile">
            <span>新闻情绪</span>
            <strong>{{ review?.newsSentiment || "--" }}</strong>
          </div>
          <div class="detailTile">
            <span>训练分数</span>
            <strong>{{ training?.metrics?.validationScore ?? "--" }}</strong>
          </div>
        </article>

        <article class="panel textPanel">
          <div class="panelEyebrow">推理说明</div>
          <p>{{ review?.reasoning || "暂无推理说明。" }}</p>
        </article>

        <article class="panel textPanel">
          <div class="panelEyebrow">关键因素</div>
          <ul class="flatList">
            <li v-for="item in review?.keyDrivers || []" :key="item">{{ item }}</li>
          </ul>
        </article>

        <article class="panel newsPanel">
          <div class="newsPanel__head">
            <div class="panelEyebrow">匹配新闻</div>
            <div>{{ predictionResult.review?.news?.length || 0 }} 条</div>
          </div>
          <div v-if="predictionResult.review?.news?.length" class="newsList">
            <article
              v-for="item in predictionResult.review.news"
              :key="`${item.title}_${item.publishedAt}`"
              class="newsItem"
            >
              <div class="newsItem__title">{{ item.title }}</div>
              <div class="newsItem__summary">{{ item.summary || "暂无摘要" }}</div>
              <div class="newsItem__meta">
                <span>{{ item.source || "未知来源" }}</span>
                <span>{{ item.publishedAt || "--" }}</span>
              </div>
            </article>
          </div>
          <div v-else class="emptyBlock">没有匹配到相关新闻。</div>
        </article>
      </section>

      <section v-else key="news" class="sideStack">
        <article class="panel newsPanel">
          <div class="newsPanel__head">
            <div>
              <div class="panelEyebrow">最新新闻</div>
              <div class="newsPanel__title">财经资讯</div>
            </div>
            <div v-if="newsState?.loading">加载中...</div>
          </div>
          <div v-if="newsState?.error" class="emptyBlock">
            {{ newsState.error }}
          </div>
          <div v-else-if="newsItems.length" class="newsList">
            <article
              v-for="item in newsItems"
              :key="`${item.title}_${item.publishedAt}`"
              class="newsItem"
            >
              <div class="newsItem__title">{{ item.title }}</div>
              <div class="newsItem__summary">{{ item.summary || "暂无摘要" }}</div>
              <div class="newsItem__meta">
                <span>{{ item.source || "未知来源" }}</span>
                <span>{{ item.publishedAt || "--" }}</span>
              </div>
            </article>
          </div>
          <div v-else class="emptyBlock">暂无可展示新闻。</div>
        </article>

        <article class="panel infoPanel">
          <div class="panelEyebrow">节点检查</div>
          <div v-if="selectedNode" class="inspectorNode">
            <div class="inspectorNode__name">{{ selectedNode.label }}</div>
            <div class="inspectorNode__meta">{{ selectedNode.type }} / {{ selectedNode.family }}</div>
          </div>
          <div v-else class="emptyBlock">选中画布中的节点后，这里会显示节点信息。</div>
        </article>

        <article class="panel infoPanel">
          <div class="panelEyebrow">DAG 校验</div>
          <div v-if="graphValidation" class="validationPanel">
            <div :class="graphValidation.valid ? 'is-up' : 'is-down'">
              {{ graphValidation.valid ? "当前 DAG 可执行" : "当前 DAG 不可执行" }}
            </div>
            <ul v-if="graphValidation.errors?.length" class="flatList">
              <li v-for="item in graphValidation.errors" :key="item">{{ item }}</li>
            </ul>
            <ul v-else-if="graphValidation.warnings?.length" class="flatList">
              <li v-for="item in graphValidation.warnings" :key="item">{{ item }}</li>
            </ul>
          </div>
          <div v-else class="emptyBlock">还没有进行 DAG 校验。</div>
        </article>
      </section>
    </transition>

    <article class="panel paperPanel">
      <div class="paperPanel__head">
        <div>
          <div class="panelEyebrow">模拟交易</div>
          <div class="paperPanel__title">{{ paperState.status }}</div>
        </div>
        <div class="paperPanel__equity">
          {{ latestPaperEquity ? latestPaperEquity.toLocaleString("zh-CN", { maximumFractionDigits: 2 }) : "--" }}
        </div>
      </div>

      <div class="paperPanel__grid">
        <div class="detailTile">
          <span>持仓数</span>
          <strong>{{ paperState.positions?.length || 0 }}</strong>
        </div>
        <div class="detailTile">
          <span>订单数</span>
          <strong>{{ paperState.orders?.length || 0 }}</strong>
        </div>
        <div class="detailTile">
          <span>自动刷新</span>
          <strong>{{ paperState.autoRefresh?.running ? "开启" : "关闭" }}</strong>
        </div>
        <div class="detailTile">
          <span>最新错误</span>
          <strong>{{ paperState.autoRefresh?.lastError || "无" }}</strong>
        </div>
      </div>

      <div class="paperPanel__actions">
        <button
          type="button"
          class="toolbarButton toolbarButton--ghost"
          :disabled="paperLoading || !paperState.hasSession"
          @click="emit('mark-to-market')"
        >
          刷新市值
        </button>
        <button
          type="button"
          class="toolbarButton toolbarButton--ghost"
          :disabled="paperLoading || !paperState.hasSession"
          @click="emit('reset-paper')"
        >
          重置账户
        </button>
      </div>
    </article>

    <div v-if="predictionLoading" class="panel loadingPanel">
      正在训练模型、执行预测，并结合新闻做二次评估。
    </div>
  </aside>
</template>
