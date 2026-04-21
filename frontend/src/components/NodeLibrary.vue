<script setup>
import { computed } from "vue";

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  visibleTemplates: {
    type: Array,
    required: true,
  },
  familyOrder: {
    type: Array,
    required: true,
  },
  familyMeta: {
    type: Object,
    required: true,
  },
  activeFamily: {
    type: String,
    required: true,
  },
  searchText: {
    type: String,
    required: true,
  },
});

const emit = defineEmits([
  "close",
  "update:activeFamily",
  "update:searchText",
  "add-template",
]);

const groupedTemplates = computed(() =>
  props.familyOrder
    .map((family) => ({
      family,
      items: props.visibleTemplates.filter((item) => item.family === family),
    }))
    .filter((group) => group.items.length)
);

function familyClass(family) {
  return `family-${String(family || "generic").toLowerCase()}`;
}

function handleDragStart(event, type) {
  event.dataTransfer.setData("application/x-node-template", type);
  event.dataTransfer.effectAllowed = "copy";
}
</script>

<template>
  <transition name="drawer-fade">
    <div v-if="open" class="drawerBackdrop" @click.self="emit('close')">
      <aside class="nodeDrawer">
        <div class="nodeDrawer__header">
          <div>
            <div class="panelEyebrow">节点库</div>
            <div class="nodeDrawer__title">节点抽屉</div>
          </div>
          <button type="button" class="toolbarButton toolbarButton--ghost" @click="emit('close')">
            关闭
          </button>
        </div>

        <label class="drawerSearch">
          <input
            :value="searchText"
            type="search"
            placeholder="搜索 XGBoost / LSTM / 回测 ..."
            @input="emit('update:searchText', $event.target.value)"
          />
        </label>

        <div class="drawerFilters">
          <button
            v-for="family in ['all', ...familyOrder]"
            :key="family"
            type="button"
            class="filterChip"
            :class="{ 'filterChip--active': activeFamily === family }"
            @click="emit('update:activeFamily', family)"
          >
            {{ familyMeta[family]?.label || family }}
          </button>
        </div>

        <div class="drawerGroups">
          <div v-if="!groupedTemplates.length" class="drawerEmpty">
            没有匹配的节点类型。
          </div>

          <section v-for="group in groupedTemplates" :key="group.family" class="drawerGroup">
            <div class="drawerGroup__head">
              <div>{{ familyMeta[group.family]?.label || group.family }}</div>
              <span>{{ group.items.length }}</span>
            </div>

            <div class="drawerGroup__list">
              <article
                v-for="template in group.items"
                :key="template.type"
                class="drawerCard"
                :class="familyClass(template.family)"
                draggable="true"
                @dragstart="handleDragStart($event, template.type)"
              >
                <div class="drawerCard__head">
                  <div>
                    <div class="drawerCard__title">{{ template.label }}</div>
                    <div class="drawerCard__type">{{ template.type }}</div>
                  </div>
                  <span class="nodeBadge" :class="familyClass(template.family)">
                    {{ familyMeta[template.family]?.short || template.family }}
                  </span>
                </div>
                <div class="drawerCard__meta">{{ template.meta }}</div>
                <p class="drawerCard__desc">{{ template.description }}</p>
                <button
                  type="button"
                  class="toolbarButton toolbarButton--ghost drawerCard__action"
                  @click="emit('add-template', template.type)"
                >
                  添加到画布
                </button>
              </article>
            </div>
          </section>
        </div>
      </aside>
    </div>
  </transition>
</template>
