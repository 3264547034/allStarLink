<template>
  <article class="dashboard-widget">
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

const emit = defineEmits(['remove', 'refresh', 'title-change'])

const bodyRef = ref(null)
const titleInputRef = ref(null)
const editingTitle = ref(false)
const editTitleValue = ref('')
const chartInstances = []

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
  background: #FFC0CB;
  border-radius: 8px;
  border: 1px solid #ff9eb5;
  overflow: hidden;
  transition: box-shadow 0.2s;

  /* Element Plus CSS 变量覆盖 — 子树自动继承粉色主题 */
  --el-table-bg-color: #FFC0CB;
  --el-table-tr-bg-color: #FFC0CB;
  --el-table-header-bg-color: #ff9eb5;
  --el-table-row-hover-bg-color: rgba(255, 255, 255, 0.25);
  --el-table-border-color: rgba(255, 255, 255, 0.45);
  --el-table-text-color: #1f1f1f;
  --el-table-header-text-color: #1f1f1f;
  --el-fill-color-blank: #FFC0CB;
  --el-fill-color: #FFC0CB;
  --el-fill-color-light: rgba(255, 255, 255, 0.25);
  --el-bg-color: #FFC0CB;
  --el-text-color-primary: #1f1f1f;
  --el-text-color-regular: #1f1f1f;

  /* 覆盖全局主题变量，子树内自动继承 */
  --bg-card: #FFC0CB;
  --surface-primary: #FFC0CB;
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
  background: #FFC0CB;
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
  background: #FFC0CB;
}

/* 指标卡片粉色渐变 */
.widget-body :deep(.metric-card) {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.22) 0%, rgba(255, 192, 203, 0.3) 100%);
}

/* Element Plus .el-table 内部会重置 CSS 变量，需针对性覆盖 */
.dashboard-widget :deep(.el-table) {
  --el-table-header-bg-color: #ff9eb5;
  --el-table-border-color: rgba(255, 255, 255, 0.45);
  --el-table-header-text-color: #1f1f1f;
}
</style>