<template>
  <section
    ref="canvasRef"
    class="dashboard-canvas"
    @dragover.prevent
    @drop.prevent="handleDrop"
  >
    <div v-if="!widgets.length" class="canvas-empty">
      <el-empty description="点击左侧「编辑」添加指标卡到画布" />
    </div>

    <grid-layout
      v-else
      :layout="layout"
      :col-num="columns"
      :row-height="88"
      :margin="[16, 16]"
      :is-draggable="true"
      :is-resizable="true"
      :is-mirrored="false"
      :vertical-compact="true"
      :use-css-transforms="true"
      @layout-updated="onLayoutUpdated"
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
        @resized="onResized"
      >
        <metric-dashboard-widget
          :ref="el => setWidgetRef(widget.id, el)"
          :widget="widget"
          @remove="emit('remove-widget', $event)"
          @refresh="emit('refresh-widget', $event)"
          @title-change="(id, title) => emit('title-change', id, title)"
        />
      </grid-item>
    </grid-layout>
  </section>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, nextTick } from 'vue'
import { GridItem, GridLayout } from 'grid-layout-plus'
import MetricDashboardWidget from '@/components/metric/MetricDashboardWidget.vue'

const props = defineProps({
  widgets: { type: Array, default: () => [] },
  columns: { type: Number, default: 12 }
})

const emit = defineEmits(['drop-card', 'layout-change', 'remove-widget', 'refresh-widget', 'title-change'])

const canvasRef = ref(null)
const widgetRefs = {}

const layout = computed(() => props.widgets.map(w => ({
  x: w.x,
  y: w.y,
  w: w.w,
  h: w.h,
  i: w.id
})))

const setWidgetRef = (id, el) => {
  if (el) {
    widgetRefs[id] = el
  }
}

const handleDrop = (event) => {
  const raw = event.dataTransfer?.getData('application/x-metric-card')
  const metricCardId = Number(raw)
  if (!metricCardId) return

  const box = canvasRef.value?.getBoundingClientRect()
  const relativeX = box ? Math.max(event.clientX - box.left, 0) : 0
  const width = box?.width || 1
  const targetColumn = Math.max(0, Math.min(props.columns - 1, Math.floor((relativeX / width) * props.columns)))

  emit('drop-card', { metricCardId, x: targetColumn })
}

const onLayoutUpdated = (newLayout) => {
  const mapped = newLayout.map(item => ({ i: item.i, x: item.x, y: item.y, w: item.w, h: item.h }))
  emit('layout-change', mapped)
}

const onResized = (() => {
  let timer = null
  return () => {
    clearTimeout(timer)
    timer = setTimeout(() => {
      Object.values(widgetRefs).forEach(ref => {
        ref?.resizeCharts?.()
      })
    }, 60)
  }
})()

const handleDragStart = (event, card) => {
  event.dataTransfer.effectAllowed = 'copy'
  event.dataTransfer.setData('application/x-metric-card', String(card.id))
}

onUnmounted(() => {
  Object.values(widgetRefs).forEach(ref => {
    ref?.disposeCharts?.()
  })
})
</script>

<style scoped>
.dashboard-canvas {
  min-height: 720px;
  padding: 16px;
  background: #ffffff;
  border-radius: 8px;
}

.canvas-empty {
  min-height: 640px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.dashboard-canvas :deep(.vgl-layout) {
  min-height: 680px;
}

.dashboard-canvas :deep(.vgl-item) {
  touch-action: none;
}

.dashboard-canvas :deep(.vgl-item--resizing),
.dashboard-canvas :deep(.vgl-item--dragging) {
  z-index: 8;
}
</style>
