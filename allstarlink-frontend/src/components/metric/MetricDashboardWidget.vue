<template>
  <article class="dashboard-widget">
    <header class="widget-header widget-drag-handle">
      <div class="title-section">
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
          @blur="commitTitle"
          @keydown.enter="commitTitle"
          @keydown.escape="cancelEditTitle"
        />
      </div>
      <div class="widget-actions">
        <el-tooltip content="刷新数据" placement="top">
          <el-button text size="small" :loading="widget.runtime.loading" @click.stop="$emit('refresh', widget.id)">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </el-tooltip>
        <el-tooltip content="编辑标题" placement="top">
          <el-button text size="small" @click.stop="startEditTitle">
            <el-icon><Edit /></el-icon>
          </el-button>
        </el-tooltip>
        <el-tooltip content="移除" placement="top">
          <el-button text size="small" type="danger" @click.stop="$emit('remove', widget.id)">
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
  background: #ffffff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
  overflow: hidden;
  transition: box-shadow 0.2s;
}

.dashboard-widget:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.widget-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  cursor: move;
  min-height: 48px;
}

.title-section {
  flex: 1;
  min-width: 0;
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
}

.widget-body {
  min-height: 0;
  overflow: auto;
  padding: 16px;
}

.widget-body :deep(.result-panel) {
  height: 100%;
  min-height: 100%;
  padding: 0;
  border-radius: 0;
  box-shadow: none;
  background: transparent;
  overflow: visible;
}

.widget-body :deep(.table-mode),
.widget-body :deep(.chart-mode),
.widget-body :deep(.chart-shell) {
  min-height: 100%;
}

.widget-body :deep(.chart-canvas) {
  height: 100%;
  min-height: 200px;
}
</style>