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
      :layout="localLayout"
      :col-num="columns"
      :row-height="88"
      :margin="[16, 16]"
      :is-draggable="true"
      :is-resizable="true"
      :is-mirrored="false"
      :vertical-compact="false"
      :use-css-transforms="true"
      @layout-updated="onLayoutUpdated"
    >
      <grid-item
        v-for="{ widget, layoutItem } in renderedWidgets"
        :key="widget.id"
        :x="layoutItem.x"
        :y="layoutItem.y"
        :w="layoutItem.w"
        :h="layoutItem.h"
        :min-w="widget.minW"
        :min-h="widget.minH"
        :i="widget.id"
        drag-allow-from=".widget-drag-handle"
        drag-ignore-from=".widget-actions, .widget-actions *, .el-button, .el-button *, button, button *, a, input, textarea, .el-table, canvas"
        resize-ignore-from=".widget-actions, .widget-actions *, .el-button, .el-button *, button, button *"
        @move="handleInteractionMove"
        @moved="handleInteractionEnd"
        @resize="handleInteractionResize"
        @resized="handleInteractionEnd"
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
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { GridItem, GridLayout } from 'grid-layout-plus'
import MetricDashboardWidget from '@/components/metric/MetricDashboardWidget.vue'

const props = defineProps({
  widgets: { type: Array, default: () => [] },
  columns: { type: Number, default: 12 }
})

const emit = defineEmits(['drop-card', 'layout-change', 'remove-widget', 'refresh-widget', 'title-change'])

const canvasRef = ref(null)
const widgetRefs = {}
const localLayout = ref([])
const pendingLayout = ref([])
const isInteracting = ref(false)

const toLayoutItems = (widgets) => widgets.map(w => ({
  x: Number(w.x || 0),
  y: Number(w.y || 0),
  w: Number(w.w || 1),
  h: Number(w.h || 1),
  i: w.id
}))

const sameLayout = (left = [], right = []) => {
  if (left.length !== right.length) return false
  const rightById = new Map(right.map(item => [String(item.i), item]))
  return left.every(item => {
    const matched = rightById.get(String(item.i))
    return matched &&
      Number(item.x) === Number(matched.x) &&
      Number(item.y) === Number(matched.y) &&
      Number(item.w) === Number(matched.w) &&
      Number(item.h) === Number(matched.h)
  })
}

const syncLocalLayoutFromWidgets = () => {
  const nextLayout = toLayoutItems(props.widgets)
  if (!sameLayout(localLayout.value, nextLayout)) {
    localLayout.value = nextLayout
    pendingLayout.value = nextLayout
  }
}

watch(
  () => props.widgets.map(widget => ({
    id: widget.id,
    x: widget.x,
    y: widget.y,
    w: widget.w,
    h: widget.h
  })),
  () => {
    if (!isInteracting.value) {
      syncLocalLayoutFromWidgets()
    }
  },
  { immediate: true, deep: true }
)

const renderedWidgets = computed(() => {
  const layoutById = new Map(localLayout.value.map(item => [String(item.i), item]))
  return props.widgets.map(widget => {
    const layoutItem = layoutById.get(String(widget.id)) || {
      x: Number(widget.x || 0),
      y: Number(widget.y || 0),
      w: Number(widget.w || 1),
      h: Number(widget.h || 1),
      i: widget.id
    }
    return { widget, layoutItem }
  })
})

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

const normalizeLayout = (layoutItems = []) => layoutItems.map(item => ({
  i: item.i,
  x: Number(item.x),
  y: Number(item.y),
  w: Number(item.w),
  h: Number(item.h)
}))

const resizeCharts = (() => {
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

const onLayoutUpdated = (newLayout) => {
  pendingLayout.value = normalizeLayout(newLayout)
}

const commitPendingLayout = () => {
  const nextLayout = normalizeLayout(pendingLayout.value)
  if (sameLayout(toLayoutItems(props.widgets), nextLayout)) {
    return
  }
  emit('layout-change', nextLayout)
}

const handleInteractionMove = () => {
  isInteracting.value = true
}

const handleInteractionResize = () => {
  isInteracting.value = true
  resizeCharts()
}

const handleInteractionEnd = () => {
  isInteracting.value = false
  commitPendingLayout()
  nextTick(() => {
    resizeCharts()
  })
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
