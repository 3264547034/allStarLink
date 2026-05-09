<template>
  <article class="dashboard-widget" :style="cardStyleVars">
    <header class="widget-header">
      <div class="title-section widget-drag-handle">
        <span
          v-if="!editingTitle"
          class="widget-title"
          :title="widget.title"
          @dblclick="startEditTitle"
        >{{ widget.title }}</span>
        <el-input
          v-else
          ref="titleInputRef"
          v-model="editTitleValue"
          size="small"
          class="title-editor"
          maxlength="100"
          @mousedown.stop
          @click.stop
          @blur="commitTitle"
          @keydown.enter="commitTitle"
          @keydown.escape="cancelEditTitle"
        />
      </div>
      <div class="widget-actions" @mousedown.stop @click.stop>
        <el-tooltip content="卡片颜色" placement="top">
          <el-color-picker
            :model-value="widget.rgb"
            size="small"
            @update:model-value="handleColorChange"
          />
        </el-tooltip>
        <el-tooltip content="刷新数据" placement="top">
          <el-button text size="small" :loading="widget.runtime.loading" @mousedown.stop @click.stop="$emit('refresh', widget.id)">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </el-tooltip>
        <el-tooltip content="编辑标题" placement="top">
          <el-button text size="small" @mousedown.stop @click.stop="startEditTitle">
            <el-icon><Edit /></el-icon>
          </el-button>
        </el-tooltip>
        <el-tooltip content="移除" placement="top">
          <el-button text size="small" type="danger" @mousedown.stop @click.stop="$emit('remove', widget.id)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
    </header>

    <div class="widget-body" ref="bodyRef">
      <el-alert
        v-if="widget.runtime.error"
        :title="widget.runtime.error"
        type="warning"
        show-icon
        :closable="false"
      />
      <metric-result-panel
        v-else
        :metric="widget.metricDetail"
        :analysis-state="analysisState"
        :result-bundle="widget.runtime.resultBundle"
        :loading="widget.runtime.loading"
        :hide-header="true"
        :hide-table-toolbar="true"
        compact
        @chart-ready="handleChartReady"
      />
    </div>
  </article>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { Refresh, Edit, Delete } from '@element-plus/icons-vue'
import MetricResultPanel from '@/components/metric/MetricResultPanel.vue'
import { parseSourceConfig } from '@/utils/metricSourceConfig'

const props = defineProps({
  widget: { type: Object, required: true }
})

const emit = defineEmits(['remove', 'refresh', 'title-change', 'color-change'])

const bodyRef = ref(null)
const titleInputRef = ref(null)
const editingTitle = ref(false)
const editTitleValue = ref('')
const chartInstances = []

/* 将 hex 颜色值整体提亮/压暗，amount 正值为亮、负值为暗 */
const adjustColor = (hex, amount) => {
  const num = parseInt(hex.replace('#', ''), 16)
  const r = Math.min(255, Math.max(0, (num >> 16) + amount))
  const g = Math.min(255, Math.max(0, ((num >> 8) & 0x00FF) + amount))
  const b = Math.min(255, Math.max(0, (num & 0x0000FF) + amount))
  return `#${(r << 16 | g << 8 | b).toString(16).padStart(6, '0')}`
}

const cardStyleVars = computed(() => {
  const rgb = props.widget.rgb || '#87CEEB'
  const darker = adjustColor(rgb, -18)
  return {
    '--card-bg': rgb,
    '--card-border': darker,
    '--card-header-bg': darker
  }
})

const resolvedSourceConfig = computed(() => {
  return parseSourceConfig(props.widget?.cardDetail?.sourceConfig || props.widget?.sourceConfig || null)
})

const analysisState = computed(() => {
  const renderType = resolvedSourceConfig.value.renderType || 'pivot'
  const chartType = resolvedSourceConfig.value.chartType || (renderType === 'pivot' ? 'line' : renderType)
  return {
    displayType: renderType === 'pivot' ? 'table' : (renderType === 'metric' ? 'metric' : 'chart'),
    chartType,
    sourceConfig: props.widget?.cardDetail?.sourceConfig || JSON.stringify(resolvedSourceConfig.value),
    drillPath: []
  }
})

const startEditTitle = async () => {
  editTitleValue.value = props.widget.title || ''
  editingTitle.value = true
  await nextTick()
  titleInputRef.value?.focus()
  titleInputRef.value?.select()
}

const commitTitle = () => {
  const trimmed = editTitleValue.value.trim()
  if (trimmed && trimmed !== props.widget.title) {
    emit('title-change', props.widget.id, trimmed)
  }
  editingTitle.value = false
}

const cancelEditTitle = () => {
  editingTitle.value = false
}

const handleColorChange = (rgb) => {
  if (rgb && rgb !== props.widget.rgb) {
    emit('color-change', props.widget.id, rgb)
  }
}

const handleChartReady = (chartInstance) => {
  if (chartInstance) {
    chartInstances.push(chartInstance)
  }
}

// 组件卸载时销毁图表实例
const disposeCharts = () => {
  chartInstances.forEach(chart => {
    try {
      chart?.dispose()
    } catch (e) {
      // ignore
    }
  })
  chartInstances.length = 0
}

defineExpose({
  resizeCharts: () => {
    chartInstances.forEach(chart => {
      try {
        chart?.resize()
      } catch (e) {
        // ignore
      }
    })
  },
  disposeCharts
})
</script>

<style scoped>
.dashboard-widget {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  height: 100%;
  background: var(--card-bg);
  border-radius: 8px;
  border: 1px solid var(--card-border);
  overflow: hidden;
  transition: box-shadow 0.2s;

  /* Element Plus CSS 变量覆盖 — 子树自动继承卡片主题色 */
  --el-table-bg-color: var(--card-bg);
  --el-table-tr-bg-color: var(--card-bg);
  --el-table-header-bg-color: var(--card-header-bg);
  --el-table-row-hover-bg-color: rgba(255, 255, 255, 0.25);
  --el-table-border-color: rgba(255, 255, 255, 0.45);
  --el-table-text-color: #1f1f1f;
  --el-table-header-text-color: #1f1f1f;
  --el-fill-color-blank: var(--card-bg);
  --el-fill-color: var(--card-bg);
  --el-fill-color-light: rgba(255, 255, 255, 0.25);
  --el-bg-color: var(--card-bg);
  --el-text-color-primary: #1f1f1f;
  --el-text-color-regular: #1f1f1f;

  /* 覆盖全局主题变量，子树内自动继承 */
  --bg-card: var(--card-bg);
  --bg-card-hover: var(--card-bg);
  --surface-primary: var(--card-bg);
  --surface-secondary: rgba(255, 255, 255, 0.25);
}

.dashboard-widget:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.widget-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 16px;
  background: var(--card-header-bg);
  border-bottom: 1px solid rgba(255, 255, 255, 0.45);
  cursor: default;
  min-height: 48px;
}

.title-section {
  flex: 1;
  min-width: 0;
}

.title-section.widget-drag-handle {
  cursor: move;
}

.widget-title {
  display: block;
  font-size: 15px;
  font-weight: 600;
  color: #1f1f1f;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: text;
}

.title-editor {
  width: 100%;
  max-width: 320px;
}

.title-editor :deep(.el-input__wrapper) {
  padding: 2px 8px;
  border-radius: 4px;
}

.widget-actions {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
  cursor: default;
}

.widget-actions :deep(.el-button),
.widget-actions :deep(.el-icon),
.widget-actions :deep(svg),
.widget-actions :deep(path) {
  cursor: pointer;
}

.widget-body {
  min-height: 0;
  overflow: hidden;
  padding: 16px;
  display: flex;
  flex-direction: column;
  background: var(--card-bg);
}

/* 指标卡片渐变 */
.widget-body :deep(.metric-card) {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.22) 0%, var(--card-bg) 100%);
}

/* Element Plus .el-table 内部会重置 CSS 变量，需针对性覆盖 */
.dashboard-widget :deep(.el-table) {
  --el-table-header-bg-color: var(--card-header-bg);
  --el-table-border-color: rgba(255, 255, 255, 0.45);
  --el-table-header-text-color: #1f1f1f;
}
</style>