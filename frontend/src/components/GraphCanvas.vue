<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";

const NODE_WIDTH = 220;
const NODE_HEIGHT = 120;

const props = defineProps({
  nodes: {
    type: Array,
    required: true,
  },
  edges: {
    type: Array,
    required: true,
  },
  familyMeta: {
    type: Object,
    required: true,
  },
  selectedNodeId: {
    type: String,
    default: null,
  },
  wiringFrom: {
    type: String,
    default: null,
  },
  selectedStock: {
    type: Object,
    default: null,
  },
  selectedQuote: {
    type: Object,
    default: null,
  },
  graphValidation: {
    type: Object,
    default: null,
  },
  status: {
    type: String,
    required: true,
  },
  predictionLoading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  "select-node",
  "add-node",
  "move-node",
  "remove-node",
  "toggle-wire-start",
  "connect-wire",
  "cancel-wire",
]);

const viewportRef = ref(null);
const dragging = ref(null);
const panning = ref(false);
const zoom = ref(0.9);
const camera = ref({ x: -500, y: -240 });
const panStart = ref({ x: 0, y: 0, cameraX: 0, cameraY: 0 });
const mouseWorld = ref({ x: 0, y: 0 });

const nodeMap = computed(() =>
  Object.fromEntries(props.nodes.map((node) => [String(node.id), node]))
);

const worldStyle = computed(() => ({
  transform: `translate(${-camera.value.x * zoom.value}px, ${-camera.value.y * zoom.value}px) scale(${zoom.value})`,
}));

const gridStyle = computed(() => ({
  backgroundPosition: `${(-camera.value.x * zoom.value) % (28 * zoom.value)}px ${(-camera.value.y * zoom.value) % (28 * zoom.value)}px`,
  backgroundSize: `${28 * zoom.value}px ${28 * zoom.value}px`,
}));

const wirePaths = computed(() =>
  props.edges
    .map((edge) => {
      const source = nodeMap.value[String(edge.source)];
      const target = nodeMap.value[String(edge.target)];
      if (!source || !target) return null;

      const startX = source.x + NODE_WIDTH;
      const startY = source.y + NODE_HEIGHT / 2;
      const endX = target.x;
      const endY = target.y + NODE_HEIGHT / 2;
      const curve = Math.max(70, Math.abs(endX - startX) * 0.4);

      return {
        id: edge.id,
        selected:
          String(edge.source) === String(props.selectedNodeId) ||
          String(edge.target) === String(props.selectedNodeId),
        d: `M ${startX} ${startY} C ${startX + curve} ${startY}, ${endX - curve} ${endY}, ${endX} ${endY}`,
      };
    })
    .filter(Boolean)
);

const pendingWirePath = computed(() => {
  if (!props.wiringFrom) return null;
  const source = nodeMap.value[String(props.wiringFrom)];
  if (!source) return null;
  const startX = source.x + NODE_WIDTH;
  const startY = source.y + NODE_HEIGHT / 2;
  const endX = mouseWorld.value.x;
  const endY = mouseWorld.value.y;
  const curve = Math.max(70, Math.abs(endX - startX) * 0.4);
  return `M ${startX} ${startY} C ${startX + curve} ${startY}, ${endX - curve} ${endY}, ${endX} ${endY}`;
});

function clampZoom(value) {
  return Math.max(0.5, Math.min(1.8, value));
}

function screenPoint(event) {
  const rect = viewportRef.value?.getBoundingClientRect();
  if (!rect) return { x: 0, y: 0 };
  return {
    x: event.clientX - rect.left,
    y: event.clientY - rect.top,
  };
}

function worldPoint(point) {
  return {
    x: camera.value.x + point.x / zoom.value,
    y: camera.value.y + point.y / zoom.value,
  };
}

function familyClass(family) {
  return `family-${String(family || "generic").toLowerCase()}`;
}

function handleViewportMouseDown(event) {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;
  if (target.closest(".flowNode") || target.closest(".canvasToolbar")) return;

  panning.value = true;
  const point = screenPoint(event);
  panStart.value = {
    x: point.x,
    y: point.y,
    cameraX: camera.value.x,
    cameraY: camera.value.y,
  };
}

function handleNodeMouseDown(event, nodeId) {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;
  if (target.closest(".nodePort") || target.closest(".flowNode__close")) return;

  const node = nodeMap.value[String(nodeId)];
  if (!node) return;

  const point = worldPoint(screenPoint(event));
  dragging.value = {
    nodeId: String(nodeId),
    offsetX: point.x - node.x,
    offsetY: point.y - node.y,
  };
  emit("select-node", String(nodeId));
}

function handleWindowMouseMove(event) {
  const point = screenPoint(event);
  mouseWorld.value = worldPoint(point);

  if (dragging.value) {
    emit(
      "move-node",
      dragging.value.nodeId,
      mouseWorld.value.x - dragging.value.offsetX,
      mouseWorld.value.y - dragging.value.offsetY
    );
    return;
  }

  if (panning.value) {
    camera.value = {
      x: panStart.value.cameraX - (point.x - panStart.value.x) / zoom.value,
      y: panStart.value.cameraY - (point.y - panStart.value.y) / zoom.value,
    };
  }
}

function handleWindowMouseUp() {
  dragging.value = null;
  panning.value = false;
}

function handleWheel(event) {
  event.preventDefault();
  const point = screenPoint(event);
  const worldBefore = worldPoint(point);
  const nextZoom = clampZoom(zoom.value * (event.deltaY < 0 ? 1.08 : 0.92));
  zoom.value = nextZoom;
  camera.value = {
    x: worldBefore.x - point.x / nextZoom,
    y: worldBefore.y - point.y / nextZoom,
  };
}

function handleDrop(event) {
  const type = event.dataTransfer?.getData("application/x-node-template");
  if (!type) return;
  event.preventDefault();
  const point = worldPoint(screenPoint(event));
  emit("add-node", type, point.x - NODE_WIDTH / 2, point.y - NODE_HEIGHT / 2);
}

function handleDragOver(event) {
  if (event.dataTransfer?.types.includes("application/x-node-template")) {
    event.preventDefault();
  }
}

function zoomIn() {
  zoom.value = clampZoom(zoom.value * 1.12);
}

function zoomOut() {
  zoom.value = clampZoom(zoom.value * 0.88);
}

function resetView() {
  zoom.value = 0.9;
  camera.value = { x: -500, y: -240 };
}

onMounted(() => {
  window.addEventListener("mousemove", handleWindowMouseMove);
  window.addEventListener("mouseup", handleWindowMouseUp);
});

onBeforeUnmount(() => {
  window.removeEventListener("mousemove", handleWindowMouseMove);
  window.removeEventListener("mouseup", handleWindowMouseUp);
});
</script>

<template>
  <section
    ref="viewportRef"
    class="canvasPanel"
    @mousedown="handleViewportMouseDown"
    @wheel="handleWheel"
    @dragover="handleDragOver"
    @drop="handleDrop"
    @click="emit('select-node', null)"
  >
    <div class="canvasHeader">
      <div>
        <div class="panelEyebrow">节点流画布</div>
        <div class="canvasHeader__title">
          {{ selectedStock?.name || "策略画布" }}
        </div>
        <div class="canvasHeader__subtitle">
          {{ props.status }}
        </div>
      </div>

      <div class="canvasHeader__meta">
        <span v-if="selectedQuote" :class="selectedQuote.changePercent >= 0 ? 'is-up' : 'is-down'">
          {{ selectedQuote.price.toFixed(2) }} / {{ selectedQuote.changePercent >= 0 ? "+" : "" }}{{ selectedQuote.changePercent.toFixed(2) }}%
        </span>
        <span v-if="graphValidation">
          {{ graphValidation.valid ? "DAG 有效" : "DAG 无效" }}
        </span>
      </div>
    </div>

    <div class="canvasToolbar">
      <button type="button" class="toolbarButton toolbarButton--ghost" @click.stop="zoomOut">
        -
      </button>
      <button type="button" class="toolbarButton toolbarButton--ghost toolbarButton--readout" @click.stop>
        {{ Math.round(zoom * 100) }}%
      </button>
      <button type="button" class="toolbarButton toolbarButton--ghost" @click.stop="zoomIn">
        +
      </button>
      <button type="button" class="toolbarButton toolbarButton--ghost" @click.stop="resetView">
        复位
      </button>
      <span v-if="predictionLoading" class="canvasBusy">预测运行中</span>
    </div>

    <div class="canvasGrid" :style="gridStyle"></div>

    <div class="canvasWorld" :style="worldStyle">
      <svg class="wireLayer" preserveAspectRatio="none">
        <path
          v-for="wire in wirePaths"
          :key="wire.id"
          :d="wire.d"
          fill="none"
          stroke-linecap="round"
          :stroke="wire.selected ? 'rgba(245, 188, 59, 1)' : 'rgba(122, 177, 255, 0.82)'"
          :stroke-width="wire.selected ? 4 : 3"
        />
        <path
          v-if="pendingWirePath"
          :d="pendingWirePath"
          fill="none"
          stroke="rgba(255,255,255,0.7)"
          stroke-width="2.5"
          stroke-dasharray="10 8"
          stroke-linecap="round"
        />
      </svg>

      <article
        v-for="node in nodes"
        :key="node.id"
        class="flowNode"
        :class="[
          familyClass(node.family),
          { 'flowNode--selected': String(node.id) === String(selectedNodeId) },
        ]"
        :style="{ left: `${node.x}px`, top: `${node.y}px` }"
        @mousedown.stop="handleNodeMouseDown($event, node.id)"
        @click.stop="emit('select-node', String(node.id))"
      >
        <button
          type="button"
          class="flowNode__close"
          title="删除节点"
          @click.stop="emit('remove-node', String(node.id))"
        >
          ×
        </button>

        <button
          type="button"
          class="nodePort nodePort--input"
          title="输入"
          @mouseup.stop="emit('connect-wire', String(node.id))"
        ></button>
        <button
          type="button"
          class="nodePort nodePort--output"
          :class="{ 'nodePort--armed': String(wiringFrom) === String(node.id) }"
          title="输出"
          @mousedown.stop.prevent="emit('toggle-wire-start', String(node.id))"
        ></button>

        <div class="flowNode__head">
          <div>
            <div class="flowNode__title">{{ node.label }}</div>
            <div class="flowNode__type">{{ node.type }}</div>
          </div>
          <span class="nodeBadge" :class="familyClass(node.family)">
            {{ familyMeta[node.family]?.short || node.family }}
          </span>
        </div>

        <div class="flowNode__meta">{{ node.meta || "策略节点" }}</div>
        <div class="flowNode__foot">
          <span>{{ node.family }}</span>
          <span>{{ node.id }}</span>
        </div>
      </article>
    </div>

    <div v-if="!nodes.length" class="canvasEmpty">
      <div class="canvasEmpty__title">从自然语言生成，或从节点抽屉拖入</div>
      <div class="canvasEmpty__text">
        支持直接描述策略，也支持手动拼接数据、因子、模型、信号与回测节点。
      </div>
    </div>
  </section>
</template>
