<template>
  <section class="result-panel tech-card" :class="{ compact }">
    <div v-if="!hideHeader" class="panel-head">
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
      <el-skeleton :rows="compact ? 5 : 8" animated />
    </div>

    <div v-else-if="!resultBundle?.result" class="result-empty">
      <el-empty :description="compact ? '暂无结果' : '选择指标并执行查询后，结果会展示在这里。'" />
    </div>

    <template v-else>
      <div v-if="resolvedDisplayType === 'table'" class="table-mode">
        <div v-if="!hideTableToolbar" class="table-toolbar">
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

      <div v-else-if="resolvedDisplayType === 'metric'" class="metric-card-mode">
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
          <small v-if="!compact">{{ item.caption }}</small>
        </button>
      </div>

      <div v-else class="chart-mode">
        <div v-if="chartOption" class="chart-shell">
          <v-chart
            class="chart-canvas"
            :option="chartOption"
            autoresize
            @click="handleChartClick"
            @ready="c => $emit('chart-ready', c)"
          />
        </div>
        <el-empty v-else :description="compact ? '无法渲染图表' : '当前图表缺少维度字段，无法完成渲染。'" />
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { parseSourceConfig } from '@/utils/metricSourceConfig'

use([CanvasRenderer, LineChart, BarChart, PieChart, GridComponent, LegendComponent, TooltipComponent])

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
  },
  hideHeader: {
    type: Boolean,
    default: false
  },
  hideTableToolbar: {
    type: Boolean,
    default: false
  },
  compact: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['drill', 'chart-ready'])

const chartPalette = ['#dc2626', '#2563eb', '#94a3b8', '#16a34a', '#ea580c', '#7c3aed']

const safeJsonParse = (value, fallbackValue) => {
  try {
    return JSON.parse(value)
  } catch (error) {
    return fallbackValue
  }
}

const resultSourceTag = computed(() => props.resultBundle?.source === 'backend' ? 'success' : 'info')
const resultSourceText = computed(() => props.resultBundle?.source === 'backend' ? '后端数据' : '本地预览')
const resolvedSourceConfig = computed(() => parseSourceConfig(props.analysisState?.sourceConfig || null))
const resolvedDisplayType = computed(() => {
  if (resolvedSourceConfig.value.renderType === 'metric') {
    return 'metric'
  }
  if (['line', 'bar', 'pie'].includes(resolvedSourceConfig.value.renderType)) {
    return 'chart'
  }
  if (resolvedSourceConfig.value.renderType === 'pivot') {
    return 'table'
  }
  return props.analysisState?.displayType || 'table'
})
const chartType = computed(() => {
  if (['line', 'bar', 'pie'].includes(resolvedSourceConfig.value.renderType)) {
    return resolvedSourceConfig.value.renderType
  }
  if (resolvedSourceConfig.value.renderType === 'metric') {
    return 'line'
  }
  return props.analysisState?.chartType || props.analysisState?.displayType || 'line'
})

const parsedSourceConfig = computed(() => {
  if (resolvedDisplayType.value !== 'table') {
    return null
  }
  return safeJsonParse(props.analysisState.sourceConfig, null)
})

const tableConfigError = computed(() => {
  if (resolvedDisplayType.value !== 'table' || !props.analysisState.sourceConfig) {
    return ''
  }
  return parsedSourceConfig.value ? '' : 'source_config 解析失败，已回退为结果字段'
})

const inferColumnsFromResult = () => {
  const rows = props.resultBundle?.result?.rows || []
  const columns = props.resultBundle?.result?.columns || []

  if (Array.isArray(columns) && columns.length > 0) {
    return columns.map((column) => {
      const field = column.field || column.prop || column.name || column.columnName
      const isValueField = field === metricValueFieldName.value
      return {
        field,
        label: isValueField && props.metric?.nameZh
          ? props.metric.nameZh
          : (column.label || column.name || column.field || column.prop || column.columnName),
        align: column.type === 'NUMBER' ? 'right' : 'left'
      }
    }).filter((item) => item.field)
  }

  if (rows.length === 0) {
    return []
  }

  return Object.keys(rows[0]).map((key) => ({
    field: key,
    label: key === metricValueFieldName.value && props.metric?.nameZh
      ? props.metric.nameZh
      : key,
    align: key === metricValueFieldName.value ? 'right' : 'left'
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
      align: item.align || (item.field === metricValueFieldName.value ? 'right' : 'left'),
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
  return Object.keys(rows[0]).filter((key) => key !== metricValueFieldName.value)
})

const isDrillableColumn = (field) => props.metric?.type !== 'SQL_METRICS' && dimensionFieldMeta.value.includes(field)

/**
 * 获取指标值字段名。
 * 对于 SQL 指标，从 sqlConf.conf.metric 获取；
 * 对于其他指标，默认使用 'metric_value'。
 */
const metricValueFieldName = computed(() => {
  if (props.metric?.type === 'SQL_METRICS' && props.metric?.sqlConf) {
    const conf = typeof props.metric.sqlConf === 'string'
      ? JSON.parse(props.metric.sqlConf).conf
      : props.metric.sqlConf.conf
    if (conf?.metric) {
      return conf.metric
    }
  }
  return 'metric_value'
})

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
    if (column.property !== metricValueFieldName.value) {
      return '-'
    }
    const total = data.reduce((sum, item) => sum + Number(item[metricValueFieldName.value] || 0), 0)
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
      value: formatCellValue(rows[0][metricValueFieldName.value], 'number'),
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
      value: formatCellValue(row[metricValueFieldName.value], 'number'),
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

const buildSeriesData = (rows, categoryField, seriesField, currentSeriesName) => {
  const categories = [...new Set(rows.map((row) => row[categoryField]))]
  return categories.map((category) => {
    const matchedRow = rows.find((row) => row[categoryField] === category && row[seriesField] === currentSeriesName)
    return matchedRow ? matchedRow[metricValueFieldName.value] : null
  })
}

const chartOption = computed(() => {
  const rows = props.resultBundle?.result?.rows || []
  if (!rows.length || dimensionFieldMeta.value.length === 0) {
    return null
  }

  const categoryField = dimensionFieldMeta.value[0]
  const seriesField = dimensionFieldMeta.value[1]
  const axisLabelConfig = {
    color: '#475569',
    interval: 0,
    rotate: 30,
    hideOverlap: false
  }

  if (chartType.value === 'pie') {
    const pieData = seriesField
      ? rows.map((row) => ({
          name: `${row[categoryField]} / ${row[seriesField]}`,
          value: row[metricValueFieldName.value]
        }))
      : rows.map((row) => ({
          name: row[categoryField],
          value: row[metricValueFieldName.value]
        }))

    return {
      backgroundColor: 'transparent',
      tooltip: { trigger: 'item' },
      legend: { top: 0 },
      series: [
        {
          name: props.metric?.nameZh || '指标值',
          type: 'pie',
          radius: ['38%', '70%'],
          center: ['50%', '58%'],
          data: pieData,
          label: {
            color: '#475569'
          }
        }
      ]
    }
  }

  const echartsType = chartType.value === 'bar' ? 'bar' : 'line'
  if (!seriesField) {
    return {
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      grid: { left: 24, right: 24, top: props.compact ? 18 : 36, bottom: 24, containLabel: true },
      xAxis: {
        type: 'category',
        data: rows.map((row) => row[categoryField]),
        axisLabel: axisLabelConfig
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#475569' }
      },
      series: [
        {
          name: props.metric?.nameZh || '指标值',
          type: echartsType,
          smooth: echartsType === 'line',
          symbolSize: echartsType === 'line' ? 8 : undefined,
          data: rows.map((row) => row[metricValueFieldName.value]),
          lineStyle: echartsType === 'line' ? { color: chartPalette[0], width: 3 } : undefined,
          areaStyle: echartsType === 'line' ? { color: 'rgba(37, 99, 235, 0.12)' } : undefined,
          itemStyle: echartsType === 'bar' ? { color: chartPalette[0] } : undefined
        }
      ]
    }
  }

  const categories = [...new Set(rows.map((row) => row[categoryField]))]
  const seriesNames = [...new Set(rows.map((row) => row[seriesField]))]

  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: { top: props.compact ? 0 : 0 },
    grid: { left: 24, right: 24, top: props.compact ? 30 : 48, bottom: 24, containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: axisLabelConfig
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#475569' }
    },
    series: seriesNames.map((seriesName, index) => ({
      name: seriesName,
      type: echartsType,
      smooth: echartsType === 'line',
      symbolSize: echartsType === 'line' ? 8 : undefined,
      data: buildSeriesData(rows, categoryField, seriesField, seriesName),
      lineStyle: echartsType === 'line'
        ? { width: 3, color: chartPalette[index % chartPalette.length] }
        : undefined,
      itemStyle: echartsType === 'bar'
        ? { color: chartPalette[index % chartPalette.length] }
        : undefined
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

.result-panel.compact {
  gap: 12px;
  padding: 0;
  min-height: 0;
  height: 100%;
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

.result-panel.compact .result-empty,
.result-panel.compact .result-loading {
  min-height: 0;
  height: 100%;
}

.table-mode {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 14px;
  min-height: 0;
}

/* 使 el-table 填满网格单元格并启用内部滚动 */
.table-mode :deep(.el-table) {
  height: 100%;
}

.table-mode :deep(.el-table__body-wrapper) {
  overflow-y: auto;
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

.chart-mode,
.chart-shell {
  height: 360px;
  min-height: 360px;
}

.result-panel.compact .chart-mode,
.result-panel.compact .chart-shell {
  height: 100%;
  min-height: 0;
}

.chart-canvas {
  height: 360px;
}

.result-panel.compact .chart-canvas {
  height: 100%;
  min-height: 0;
}

@media (max-width: 768px) {
  .panel-head,
  .table-toolbar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
