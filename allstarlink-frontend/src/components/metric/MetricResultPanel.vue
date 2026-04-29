<template>
  <section class="result-panel tech-card">
    <div class="panel-head">
      <div>
        <p class="panel-eyebrow">Result Canvas</p>
        <h3>结果画布</h3>
      </div>
      <div class="result-meta">
        <el-tag size="small" :type="resultSourceTag">{{ resultSourceText }}</el-tag>
        <span v-if="resultBundle?.result" class="row-count">{{ resultBundle.result.rowCount }} 行</span>
      </div>
    </div>

    <div v-if="loading" class="result-loading">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="!resultBundle?.result" class="result-empty">
      <el-empty description="选择指标并点击查询，右侧会在这里展示结果。" />
    </div>

    <template v-else>
      <div v-if="analysisState.displayType === 'table'" class="table-mode">
        <div class="table-toolbar">
          <span>点击表格中的维度值可以继续下钻</span>
          <span v-if="tableConfigError" class="config-warning">{{ tableConfigError }}</span>
        </div>
        <el-table
          :data="resultBundle.result.rows"
          stripe
          @cell-click="handleCellClick"
          :summary-method="getSummaries"
          :show-summary="Boolean(parsedSourceConfig?.summary)"
        >
          <el-table-column
            v-for="column in resolvedColumns"
            :key="column.field"
            :prop="column.field"
            :label="column.label"
            :width="column.width"
            :min-width="column.minWidth || 140"
            :align="column.align || 'left'"
            :sortable="column.sortable ? 'custom' : false"
          >
            <template #default="{ row }">
              <span :class="{ clickable: isDrillableColumn(column.field) }">
                {{ formatCellValue(row[column.field], column.formatter) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div v-else-if="analysisState.displayType === 'metric'" class="metric-card-mode">
        <button
          v-for="item in metricCards"
          :key="item.title"
          type="button"
          class="metric-card"
          :class="{ drillable: Boolean(item.drillPayload) }"
          @click="item.drillPayload && $emit('drill', item.drillPayload)"
        >
          <span>{{ item.title }}</span>
          <strong>{{ item.value }}</strong>
          <small>{{ item.caption }}</small>
        </button>
      </div>

      <div v-else class="line-mode">
        <div v-if="lineOption" class="line-chart-shell">
          <v-chart class="line-chart" :option="lineOption" autoresize @click="handleChartClick" />
        </div>
        <el-empty v-else description="当前结果缺少维度字段，无法渲染折线图。" />
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'

use([CanvasRenderer, LineChart, GridComponent, LegendComponent, TooltipComponent])

const props = defineProps({
  metric: {
    type: Object,
    default: null
  },
  analysisState: {
    type: Object,
    required: true
  },
  resultBundle: {
    type: Object,
    default: null
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['drill'])

const safeJsonParse = (value, fallbackValue) => {
  try {
    return JSON.parse(value)
  } catch (error) {
    return fallbackValue
  }
}

const resultSourceTag = computed(() => props.resultBundle?.source === 'backend' ? 'success' : 'info')
const resultSourceText = computed(() => props.resultBundle?.source === 'backend' ? '后端数据' : '本地预览')

const parsedSourceConfig = computed(() => {
  if (props.analysisState.displayType !== 'table') {
    return null
  }
  return safeJsonParse(props.analysisState.sourceConfig, null)
})

const tableConfigError = computed(() => {
  if (props.analysisState.displayType !== 'table') {
    return ''
  }
  if (!props.analysisState.sourceConfig) {
    return ''
  }
  return parsedSourceConfig.value ? '' : 'source_config 解析失败，已自动回退到结果字段'
})

const inferColumnsFromResult = () => {
  const rows = props.resultBundle?.result?.rows || []
  const columns = props.resultBundle?.result?.columns || []

  if (Array.isArray(columns) && columns.length > 0) {
    return columns.map((column) => ({
      field: column.field || column.name || column.columnName,
      label: column.label || column.name || column.field || column.columnName,
      align: column.type === 'NUMBER' ? 'right' : 'left'
    })).filter((item) => item.field)
  }

  if (rows.length === 0) {
    return []
  }

  return Object.keys(rows[0]).map((key) => ({
    field: key,
    label: key,
    align: key === 'metric_value' ? 'right' : 'left'
  }))
}

const resolvedColumns = computed(() => {
  const configuredColumns = parsedSourceConfig.value?.columns
  if (Array.isArray(configuredColumns) && configuredColumns.length > 0) {
    return configuredColumns.map((item) => ({
      field: item.field,
      label: item.label || item.field,
      width: item.width,
      minWidth: item.minWidth,
      align: item.align || (item.field === 'metric_value' ? 'right' : 'left'),
      sortable: Boolean(item.sortable),
      formatter: item.formatter || ''
    }))
  }
  return inferColumnsFromResult()
})

const dimensionFieldMeta = computed(() => {
  const rows = props.resultBundle?.result?.rows || []
  if (!rows.length) {
    return []
  }
  return Object.keys(rows[0]).filter((key) => key !== 'metric_value')
})

const isDrillableColumn = (field) => {
  return props.metric?.type !== 'SQL_METRICS' && dimensionFieldMeta.value.includes(field)
}

const formatCellValue = (value, formatter) => {
  if (formatter === 'number' && value != null && value !== '') {
    return Number(value).toLocaleString('zh-CN')
  }
  return value ?? '-'
}

const getSummaries = ({ columns, data }) => {
  return columns.map((column, index) => {
    if (index === 0) {
      return '汇总'
    }
    if (column.property !== 'metric_value') {
      return '-'
    }
    const total = data.reduce((sum, item) => sum + Number(item.metric_value || 0), 0)
    return total.toLocaleString('zh-CN')
  })
}

const metricCards = computed(() => {
  const rows = props.resultBundle?.result?.rows || []
  if (!rows.length) {
    return []
  }

  const dimensionKeys = dimensionFieldMeta.value
  if (!dimensionKeys.length) {
    return [{
      title: props.metric?.nameZh || '指标值',
      value: formatCellValue(rows[0].metric_value, 'number'),
      caption: '当前查询结果',
      drillPayload: null
    }]
  }

  return rows.slice(0, 8).map((row) => {
    const title = dimensionKeys.map((key) => row[key]).join(' / ')
    const firstKey = dimensionKeys[0]
    const firstMeta = props.metric?.dimensionOptions?.find((item) => item.key === firstKey)
    return {
      title,
      value: formatCellValue(row.metric_value, 'number'),
      caption: '点击可继续下钻',
      drillPayload: props.metric?.type === 'SQL_METRICS'
        ? null
        : {
            fieldId: firstMeta?.id,
            key: firstKey,
            label: firstMeta?.label || firstKey,
            value: row[firstKey],
            dataType: firstMeta?.dataType || 'STRING'
          }
    }
  })
})

const lineOption = computed(() => {
  const rows = props.resultBundle?.result?.rows || []
  if (!rows.length || dimensionFieldMeta.value.length === 0) {
    return null
  }

  const categoryField = dimensionFieldMeta.value[0]
  const seriesField = dimensionFieldMeta.value[1]

  if (!seriesField) {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: 24, right: 24, top: 36, bottom: 24, containLabel: true },
      xAxis: {
        type: 'category',
        data: rows.map((row) => row[categoryField]),
        axisLabel: { color: '#475569' }
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#475569' }
      },
      series: [
        {
          name: props.metric?.nameZh || '指标值',
          type: 'line',
          smooth: true,
          symbolSize: 8,
          data: rows.map((row) => row.metric_value),
          lineStyle: { color: '#2563eb', width: 3 },
          areaStyle: { color: 'rgba(37, 99, 235, 0.12)' }
        }
      ]
    }
  }

  const categories = [...new Set(rows.map((row) => row[categoryField]))]
  const seriesNames = [...new Set(rows.map((row) => row[seriesField]))]
  return {
    tooltip: { trigger: 'axis' },
    legend: { top: 0 },
    grid: { left: 24, right: 24, top: 48, bottom: 24, containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: { color: '#475569' }
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#475569' }
    },
    series: seriesNames.map((seriesName, index) => ({
      name: seriesName,
      type: 'line',
      smooth: true,
      symbolSize: 8,
      data: categories.map((category) => {
        const matchedRow = rows.find((row) => row[categoryField] === category && row[seriesField] === seriesName)
        return matchedRow ? matchedRow.metric_value : null
      }),
      lineStyle: {
        width: 3,
        color: index % 2 === 0 ? '#2563eb' : '#0ea5e9'
      }
    }))
  }
})

const handleCellClick = (row, column) => {
  const field = column.property
  if (!isDrillableColumn(field)) {
    return
  }

  const dimension = props.metric?.dimensionOptions?.find((item) => item.key === field)
  emit('drill', {
    fieldId: dimension?.id,
    key: field,
    label: dimension?.label || field,
    value: row[field],
    dataType: dimension?.dataType || 'STRING'
  })
}

const handleChartClick = (params) => {
  if (props.metric?.type === 'SQL_METRICS') {
    return
  }

  const rows = props.resultBundle?.result?.rows || []
  const clickedRow = rows[params?.dataIndex]
  const firstField = dimensionFieldMeta.value[0]
  if (!clickedRow || !firstField) {
    return
  }

  const dimension = props.metric?.dimensionOptions?.find((item) => item.key === firstField)
  emit('drill', {
    fieldId: dimension?.id,
    key: firstField,
    label: dimension?.label || firstField,
    value: clickedRow[firstField],
    dataType: dimension?.dataType || 'STRING'
  })
}
</script>

<style scoped>
.result-panel {
  display: grid;
  gap: 18px;
  padding: 24px;
  min-height: 480px;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.panel-eyebrow {
  margin: 0 0 6px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.panel-head h3 {
  margin: 0;
  font-size: 24px;
  color: var(--text-primary);
}

.result-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.row-count {
  color: var(--text-secondary);
  font-size: 13px;
}

.result-empty,
.result-loading {
  min-height: 320px;
  display: grid;
  align-items: center;
}

.table-mode {
  display: grid;
  gap: 14px;
}

.table-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  color: var(--text-secondary);
  font-size: 13px;
}

.config-warning {
  color: var(--warning);
}

.metric-card-mode {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 16px;
}

.metric-card {
  display: grid;
  gap: 10px;
  padding: 20px;
  border: 1px solid var(--border-secondary);
  border-radius: 18px;
  background:
    radial-gradient(circle at top right, rgba(96, 165, 250, 0.18), transparent 34%),
    linear-gradient(180deg, rgba(255, 255, 255, 1) 0%, rgba(248, 250, 252, 0.95) 100%);
  box-shadow: var(--shadow-sm);
  text-align: left;
}

.metric-card.drillable {
  cursor: pointer;
  transition: all var(--duration-normal);
}

.metric-card.drillable:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}

.metric-card span {
  color: var(--text-secondary);
}

.metric-card strong {
  font-size: 28px;
  color: var(--text-primary);
}

.metric-card small {
  color: var(--text-disabled);
}

.line-mode,
.line-chart-shell {
  min-height: 360px;
}

.line-chart {
  height: 360px;
}

@media (max-width: 768px) {
  .panel-head,
  .table-toolbar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
