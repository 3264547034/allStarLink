<template>
  <section
    ref="canvasRef"
    class="dashboard-canvas"
    @dragover.prevent
    @drop.prevent="handleDrop"
  >
    <div v-if="!widgets.length" class="canvas-empty">
      <el-empty description="拖入指标卡开始布局" />
    </div>

    <grid-layout
      v-else
      :layout="layout"
      :col-num="columns"
      :row-height="92"
      :margin="[16, 16]"
      :is-draggable="true"
      :is-resizable="true"
      :vertical-compact="true"
      :use-css-transforms="true"
      @layout-updated="emit('layout-change', $event)"
    >
      <grid-item
        v-for="widget in widgets"
        :key="widget.id"
        :x="widget.x"
        :y="widget.y"
        :w="widget.w"
        :h="widget.h"
        :min-w="widget.minW"
        :min-h="widget.minH"
        :i="widget.id"
        drag-allow-from=".widget-drag-handle"
        drag-ignore-from=".widget-actions, .el-button, button, a, input, textarea, .el-table, canvas"
        resize-ignore-from=".widget-actions, .el-button, button"
      >
        <metric-dashboard-widget
          :widget="widget"
          @remove="emit('remove-widget', $event)"
          @refresh="emit('refresh-widget', $event)"
        />
      </grid-item>
    </grid-layout>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { GridItem, GridLayout } from 'grid-layout-plus'
import MetricDashboardWidget from '@/components/metric/MetricDashboardWidget.vue'

const props = defineProps({
  widgets: {
    type: Array,
    default: () => []
  },
  columns: {
    type: Number,
    default: 12
  }
})

const emit = defineEmits(['drop-card', 'layout-change', 'remove-widget', 'refresh-widget'])

const canvasRef = ref(null)

const layout = computed(() => props.widgets.map((widget) => ({
  x: widget.x,
  y: widget.y,
  w: widget.w,
  h: widget.h,
  i: widget.id
})))

const handleDrop = (event) => {
  const rawValue = event.dataTransfer?.getData('application/x-metric-card')
  const metricCardId = Number(rawValue)
  if (!metricCardId) {
    return
  }

  const box = canvasRef.value?.getBoundingClientRect()
  const relativeX = box ? Math.max(event.clientX - box.left, 0) : 0
  const width = box?.width || 1
  const targetColumn = Math.max(0, Math.min(props.columns - 1, Math.floor((relativeX / width) * props.columns)))

  emit('drop-card', {
    metricCardId,
    x: targetColumn
  })
}
</script>

<style scoped>
.dashboard-canvas {
  min-height: 720px;
  padding: 18px;
  border-radius: 28px;
  border: 1px dashed rgba(96, 165, 250, 0.34);
  background:
    linear-gradient(180deg, rgba(2, 6, 23, 0.42) 0%, rgba(15, 23, 42, 0.7) 100%),
    linear-gradient(90deg, rgba(148, 163, 184, 0.06) 1px, transparent 1px),
    linear-gradient(180deg, rgba(148, 163, 184, 0.06) 1px, transparent 1px);
  background-size: auto, calc((100% - 16px) / 12) 100%, 100% 92px;
}

.canvas-empty {
  min-height: 640px;
  display: grid;
  align-items: center;
}

.dashboard-canvas :deep(.vgl-layout) {
  min-height: 680px;
}

.dashboard-canvas :deep(.vgl-item) {
  touch-action: none;
}

.dashboard-canvas :deep(.vgl-item:not(.vgl-item--placeholder)) {
  transition: box-shadow var(--duration-normal), transform var(--duration-normal);
}

.dashboard-canvas :deep(.vgl-item--resizing),
.dashboard-canvas :deep(.vgl-item--dragging) {
  z-index: 8;
}
</style>
