<template>
  <article class="dashboard-widget">
    <header class="widget-header widget-drag-handle">
      <strong class="widget-title">{{ widget.title || `#${widget.metricCardId}` }}</strong>
      <div class="widget-actions">
        <el-button text size="small" @click.stop="$emit('refresh', widget.id)">刷新</el-button>
        <el-button text size="small" type="danger" @click.stop="$emit('remove', widget.id)">移除</el-button>
      </div>
    </header>

    <div class="widget-body">
      <el-alert v-if="widget.runtime.error" :title="widget.runtime.error" type="warning" show-icon :closable="false" />
      <metric-result-panel
        v-else
        :metric="widget.metricDetail"
        :analysis-state="analysisState"
        :result-bundle="widget.runtime.resultBundle"
        :loading="widget.runtime.loading"
        :hide-header="true"
        :hide-table-toolbar="true"
        compact
      />
    </div>
  </article>
</template>

<script setup>
import { computed } from 'vue'
import MetricResultPanel from '@/components/metric/MetricResultPanel.vue'
import { parseSourceConfig } from '@/utils/metricSourceConfig'

const props = defineProps({
  widget: {
    type: Object,
    required: true
  }
})

defineEmits(['remove', 'refresh'])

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
</script>

<style scoped>
.dashboard-widget {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  height: 100%;
  border-radius: 22px;
  overflow: hidden;
  background:
    radial-gradient(circle at top right, rgba(37, 99, 235, 0.18), transparent 34%),
    linear-gradient(180deg, rgba(15, 23, 42, 0.98) 0%, rgba(15, 23, 42, 0.92) 100%);
  border: 1px solid rgba(148, 163, 184, 0.18);
  box-shadow: var(--shadow-md);
}

.widget-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
  cursor: move;
}

.widget-title {
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.widget-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.widget-body {
  min-height: 0;
  overflow: auto;
}

.widget-body :deep(.result-panel) {
  height: 100%;
  min-height: 100%;
  padding: 12px 16px 16px;
  border-radius: 0;
  box-shadow: none;
  background: transparent;
  overflow: auto;
}

.widget-body :deep(.table-mode),
.widget-body :deep(.chart-mode),
.widget-body :deep(.chart-shell) {
  min-height: 100%;
}

.widget-body :deep(.chart-canvas) {
  height: 100%;
  min-height: 260px;
}
</style>
