<template>
  <section class="analysis-page">
    <header class="analysis-header">
      <div class="headline-copy">
        <p class="page-eyebrow">Metric Analysis</p>
        <h2>{{ metricDetail?.nameZh || '指标分析' }}</h2>
        <span v-if="metricDetail?.description" class="metric-description">{{ metricDetail.description }}</span>
      </div>

      <div class="headline-actions">
        <el-button @click="backToList">返回列表</el-button>
        <el-button
          v-if="sourceType === 'card'"
          type="primary"
          :loading="savingCardConfig"
          @click="saveCurrentCardConfig"
        >
          保存当前配置
        </el-button>
        <el-button type="primary" plain :disabled="isSqlMetric" @click="openSaveCardDialog">另存为指标卡</el-button>
      </div>
    </header>

    <section v-loading="booting" class="analysis-shell">
      <div class="analysis-config-panel">
        <section class="info-strip">
          <div>
            <span>指标类型</span>
            <strong>{{ METRIC_TYPE_LABELS[metricDetail?.type] || metricDetail?.type || '-' }}</strong>
          </div>
          <div>
            <span>数据源</span>
            <strong>{{ schemaDisplayName }}</strong>
          </div>
          <div>
            <span>来源表</span>
            <strong>{{ metricDetail?.tableName || 'SQL 结果集' }}</strong>
          </div>
          <div>
            <span>聚合方式</span>
            <strong>{{ metricDetail?.measureType || '-' }}</strong>
          </div>
          <div>
            <span>指标值</span>
            <strong>{{ metricValueDisplayName }}</strong>
          </div>
        </section>

        <section class="config-section">
          <div class="section-title">
            <h3>展示维度</h3>
          </div>

          <div class="dimension-grid">
            <el-form-item label="行维度">
              <el-select v-model="analysisDraft.rowDimensionFieldId" clearable filterable placeholder="选择行维度">
                <el-option
                  v-for="field in availableDimensionOptions"
                  :key="field.fieldId"
                  :label="field.nameZh"
                  :value="field.fieldId"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="列维度">
              <el-select v-model="analysisDraft.columnDimensionFieldId" clearable filterable placeholder="选择列维度">
                <el-option
                  v-for="field in columnDimensionOptions"
                  :key="field.fieldId"
                  :label="field.nameZh"
                  :value="field.fieldId"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="渲染方式">
              <el-radio-group v-model="analysisDraft.renderType" class="display-mode-group">
                <el-radio-button label="pivot">透视表</el-radio-button>
                <el-radio-button label="line">折线图</el-radio-button>
                <el-radio-button label="bar">柱状图</el-radio-button>
                <el-radio-button label="pie">饼状图</el-radio-button>
              </el-radio-group>
            </el-form-item>
          </div>
        </section>

        <section v-if="!isSqlMetric" class="config-section">
          <div class="section-title">
            <h3>过滤配置</h3>
          </div>

          <div class="filter-list">
            <div v-for="(filterItem, index) in analysisDraft.filters" :key="`filter-${index}`" class="filter-row">
              <el-select
                v-model="filterItem.fieldId"
                class="filter-field"
                clearable
                filterable
                placeholder="字段"
                @change="handleFilterFieldChange(filterItem)"
              >
                <el-option
                  v-for="field in fieldOptions"
                  :key="field.fieldId"
                  :label="`${field.nameZh} (${field.name})`"
                  :value="field.fieldId"
                />
              </el-select>

              <el-select v-model="filterItem.opt" class="filter-operator" placeholder="操作符">
                <el-option
                  v-for="operator in resolveOperatorsByDataType(filterItem.dataType)"
                  :key="operator.value"
                  :label="operator.label"
                  :value="operator.value"
                />
              </el-select>

              <div class="filter-value-shell">
                <template v-if="filterItem.opt === 'IS_NULL' || filterItem.opt === 'IS_NOT_NULL'">
                  <span class="empty-value-text">无需填写值</span>
                </template>

                <template v-else-if="filterItem.dataType === 'BOOLEAN'">
                  <el-select v-model="filterItem.value[0]" placeholder="请选择">
                    <el-option
                      v-for="option in BOOLEAN_VALUE_OPTIONS"
                      :key="option.value"
                      :label="option.label"
                      :value="option.value"
                    />
                  </el-select>
                </template>

                <template v-else-if="filterItem.opt === 'BETWEEN'">
                  <template v-if="filterItem.dataType === 'DATETIME'">
                    <el-date-picker
                      v-model="filterItem.value[0]"
                      type="date"
                      value-format="YYYY-MM-DD"
                      placeholder="开始时间"
                    />
                    <el-date-picker
                      v-model="filterItem.value[1]"
                      type="date"
                      value-format="YYYY-MM-DD"
                      placeholder="结束时间"
                    />
                  </template>
                  <template v-else>
                    <el-input v-model="filterItem.value[0]" placeholder="起始值" />
                    <el-input v-model="filterItem.value[1]" placeholder="结束值" />
                  </template>
                </template>

                <template v-else-if="['IN', 'NOT_IN'].includes(filterItem.opt)">
                  <el-select v-model="filterItem.value" multiple filterable allow-create default-first-option placeholder="输入多个值" />
                </template>

                <template v-else-if="filterItem.dataType === 'DATETIME'">
                  <el-date-picker
                    v-model="filterItem.value[0]"
                    type="date"
                    value-format="YYYY-MM-DD"
                    placeholder="选择日期"
                  />
                </template>

                <template v-else>
                  <el-input v-model="filterItem.value[0]" placeholder="输入值" />
                </template>
              </div>

              <el-button text type="danger" @click="removeFilter(index)">删除</el-button>
            </div>
          </div>

          <div class="section-actions">
            <el-button plain @click="addFilter">添加条件</el-button>
          </div>
        </section>

        <section v-if="!isSqlMetric" class="config-section">
          <div class="section-title">
            <h3>时间范围</h3>
          </div>

          <div class="dimension-grid">
            <el-form-item label="时间字段">
              <el-select v-model="analysisDraft.dateCondition.fieldId" clearable filterable placeholder="选择时间字段" @change="handleDateFieldChange">
                <el-option
                  v-for="field in dateFieldOptions"
                  :key="field.fieldId"
                  :label="field.nameZh"
                  :value="field.fieldId"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="时间范围">
              <el-select v-model="analysisDraft.dateCondition.dateType" placeholder="选择时间范围">
                <el-option
                  v-for="item in DATE_TYPE_OPTIONS"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </div>

          <div v-if="analysisDraft.dateCondition.dateType === 'CUSTOM'" class="dimension-grid">
            <el-form-item label="开始时间">
              <el-date-picker
                v-model="analysisDraft.dateCondition.startTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="开始时间"
              />
            </el-form-item>

            <el-form-item label="结束时间">
              <el-date-picker
                v-model="analysisDraft.dateCondition.endTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="结束时间"
              />
            </el-form-item>
          </div>
        </section>

        <section v-if="!isSqlMetric" class="config-section">
          <div class="section-title">
            <h3>排序与限制</h3>
          </div>

          <div class="sort-list">
            <div v-for="(sortItem, index) in analysisDraft.sorts" :key="`sort-${index}`" class="sort-row">
              <el-select v-model="sortItem.fieldId" class="sort-field" clearable filterable placeholder="排序字段">
                <el-option
                  v-for="field in sortFieldOptions"
                  :key="field.value"
                  :label="field.label"
                  :value="field.value"
                />
              </el-select>

              <el-select v-model="sortItem.direction" class="sort-direction" placeholder="方向">
                <el-option label="升序 ASC" value="ASC" />
                <el-option label="降序 DESC" value="DESC" />
              </el-select>

              <el-button text type="danger" @click="removeSort(index)">删除</el-button>
            </div>
          </div>

          <div class="section-actions">
            <el-button plain @click="addSort">添加排序</el-button>
          </div>

          <el-form-item label="结果行数限制">
            <el-input-number
              v-model="analysisDraft.limit"
              :min="0"
              :max="10000"
              :step="100"
              placeholder="不限制"
              clearable
              style="width: 200px"
            />
            <span class="limit-hint">0 或空表示不限制</span>
          </el-form-item>
        </section>

        <div class="footer-actions">
          <el-button @click="resetAnalysisDraft">重置配置</el-button>
          <el-button type="primary" :loading="querying" @click="runQuery">查询</el-button>
        </div>
      </div>

      <div class="analysis-result-panel">
        <div class="result-header">
          <div>
            <p class="page-eyebrow">Result</p>
            <h3>结果渲染</h3>
          </div>
          <div class="result-meta">
            <el-tag v-if="resultBundle" type="success">{{ resultBundle.rowCount }} 行</el-tag>
          </div>
        </div>

        <div v-if="querying" class="result-loading">
          <el-skeleton :rows="10" animated />
        </div>

        <el-empty v-else-if="isEmptyMetricResult(resultBundle)" description="配置条件后执行查询，结果将在这里展示。" />

        <template v-else>
          <div v-if="analysisDraft.renderType === 'pivot'" class="result-body">
            <el-table :data="pivotData.rows" stripe>
              <el-table-column
                v-for="column in pivotColumns"
                :key="column.prop"
                :prop="column.prop"
                :label="column.label"
                :min-width="column.prop === rowFieldName ? 160 : 140"
              >
                <template #default="{ row, column: cellColumn }">
                  <span>{{ formatCellValue(row[cellColumn.property], cellColumn.property) }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div v-else class="result-body">
            <v-chart v-if="chartOption" class="line-chart" :option="chartOption" autoresize />
            <el-empty v-else :description="chartEmptyDescription" />
          </div>
        </template>
      </div>
    </section>

    <metric-card-save-dialog
      v-model:visible="saveCardDialog.visible"
      :loading="saveCardDialog.loading"
      :initial-value="saveCardDialog.initialValue"
      @submit="saveMetricCard"
    />
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import MetricCardSaveDialog from '@/components/metric/MetricCardSaveDialog.vue'
import { getMetaSchemaDetail, listMetaFields } from '@/api/metaApi'
import {
  createMetricCard,
  executeMetric,
  executeMetricCard,
  getMetricCardDetail,
  getMetricDetail,
  updateMetricCard
} from '@/api/metricApi'
import {
  BOOLEAN_VALUE_OPTIONS,
  DATE_TYPE_OPTIONS,
  METRIC_TYPE_LABELS,
  buildDimensionConf,
  buildFieldLookupMap,
  buildFilterPayload,
  buildPivotData,
  cloneFilterConfig,
  createEmptyDateCondition,
  createEmptyFilter,
  formatDtValue,
  formatMetricValue,
  isEmptyMetricResult,
  normalizeDateCondition,
  normalizeFieldOption,
  resolveOperatorsByDataType
} from '@/utils/metricAnalysis'
import { mergeDimensionFieldIds, parseSourceConfig, stringifySourceConfig } from '@/utils/metricSourceConfig'

use([CanvasRenderer, LineChart, BarChart, PieChart, GridComponent, LegendComponent, TooltipComponent])

const router = useRouter()
const route = useRoute()

const booting = ref(false)
const querying = ref(false)
const savingCardConfig = ref(false)
const metricDetail = ref(null)
const metricCardDetail = ref(null)
const schemaDetail = ref(null)
const fieldOptions = ref([])
const resultBundle = ref(null)

const analysisDraft = reactive({
  rowDimensionFieldId: null,
  columnDimensionFieldId: null,
  renderType: 'pivot',
  chartType: 'line',
  filters: [],
  dateCondition: createEmptyDateCondition(),
  sorts: [],
  limit: null
})

const saveCardDialog = reactive({
  visible: false,
  loading: false,
  initialValue: {
    name: '',
    nameZh: '',
    description: '',
    status: 1
  }
})

const axisLabelConfig = {
  interval: 0,
  rotate: 30,
  hideOverlap: false
}

const chartColorPalette = ['#1d4ed8', '#7c3aed', '#0284c7', '#ea580c', '#16a34a', '#dc2626']

const sourceType = computed(() => route.meta?.sourceType || 'metric')
const entityId = computed(() => Number(route.params.id))
const isSqlMetric = computed(() => metricDetail.value?.type === 'SQL_METRICS')
const fieldLookupMap = computed(() => buildFieldLookupMap(fieldOptions.value))
const availableDimensionOptions = computed(() => fieldOptions.value.filter((item) => item.dataType !== 'BOOLEAN'))
const columnDimensionOptions = computed(() => availableDimensionOptions.value.filter((item) => item.fieldId !== analysisDraft.rowDimensionFieldId))
const dateFieldOptions = computed(() => fieldOptions.value.filter((item) => item.dataType === 'DATETIME' || item.dataType === 'NUMBER'))
const sortFieldOptions = computed(() => [
  { label: `指标值 (${metricValueDisplayName.value})`, value: null },
  ...availableDimensionOptions.value.map((item) => ({
    label: item.nameZh,
    value: item.fieldId
  }))
])
const schemaDisplayName = computed(() => schemaDetail.value?.nameZh || schemaDetail.value?.name || (metricDetail.value?.schemaId ? String(metricDetail.value.schemaId) : '-'))

const rowFieldName = computed(() => fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)?.name || '')
const rowFieldLabel = computed(() => fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)?.nameZh || '')
const columnFieldName = computed(() => fieldLookupMap.value.get(analysisDraft.columnDimensionFieldId)?.name || '')
const columnFieldLabel = computed(() => fieldLookupMap.value.get(analysisDraft.columnDimensionFieldId)?.nameZh || '')
const metricValueDisplayName = computed(() => {
  if (metricDetail.value?.type === 'SQL_METRICS') {
    return metricDetail.value?.sqlConf?.conf?.metric || 'metric_value'
  }

  const metricFieldId = Array.isArray(metricDetail.value?.fieldIds) ? metricDetail.value.fieldIds[0] : null
  if (!metricFieldId) {
    return '-'
  }

  const fieldMeta = fieldLookupMap.value.get(metricFieldId)
  return fieldMeta?.nameZh || fieldMeta?.name || String(metricFieldId)
})

/**
 * 获取指标值字段名。
 * 对于 SQL 指标，从 sqlConf.conf.metric 获取；
 * 对于其他指标，默认使用 'metric_value'。
 */
const metricValueFieldName = computed(() => {
  if (metricDetail.value?.type === 'SQL_METRICS' && metricDetail.value?.sqlConf) {
    const conf = typeof metricDetail.value.sqlConf === 'string'
      ? JSON.parse(metricDetail.value.sqlConf).conf
      : metricDetail.value.sqlConf.conf
    if (conf?.metric) {
      return conf.metric
    }
  }
  return 'metric_value'
})

const pivotData = computed(() => {
  const rows = resultBundle.value?.rows || []
  return buildPivotData(rows, rowFieldName.value, columnFieldName.value)
})

const pivotColumns = computed(() => {
  if (!rowFieldName.value) {
    return [{ prop: metricValueFieldName.value, label: metricValueDisplayName.value }]
  }

  return pivotData.value.columns.map((item) => ({
    ...item,
    label: item.prop === rowFieldName.value ? rowFieldLabel.value || item.label : item.label
  }))
})

const buildSeriesName = (value) => {
  if (value == null || value === '') {
    return columnFieldLabel.value ? `${columnFieldLabel.value}: 未命名` : '未命名'
  }
  return columnFieldLabel.value ? `${columnFieldLabel.value}: ${value}` : String(value)
}

const buildSingleSeriesChart = (rows, type, metricField) => ({
  tooltip: { trigger: 'axis' },
  grid: { left: 24, right: 24, top: 32, bottom: 24, containLabel: true },
  xAxis: {
    type: 'category',
    data: rows.map((item) => item[rowFieldName.value]),
    axisLabel: axisLabelConfig
  },
  yAxis: {
    type: 'value'
  },
  series: [
    {
      name: metricDetail.value?.nameZh || '指标值',
      type,
      smooth: type === 'line',
      symbolSize: type === 'line' ? 8 : undefined,
      data: rows.map((item) => item[metricField]),
      lineStyle: type === 'line'
        ? {
            width: 3,
            color: chartColorPalette[0]
          }
        : undefined,
      itemStyle: type !== 'line'
        ? {
            color: chartColorPalette[0]
          }
        : undefined
    }
  ]
})

const buildMultiSeriesChart = (rows, type, metricField) => {
  const categories = [...new Set(rows.map((item) => item[rowFieldName.value]))]
  const seriesNames = [...new Set(rows.map((item) => item[columnFieldName.value]))]

  return {
    tooltip: { trigger: 'axis' },
    legend: {
      top: 0,
      textStyle: {
        color: '#475569'
      }
    },
    grid: { left: 24, right: 24, top: 56, bottom: 24, containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: axisLabelConfig
    },
    yAxis: {
      type: 'value'
    },
    series: seriesNames.map((seriesName, index) => ({
      name: buildSeriesName(seriesName),
      type,
      smooth: type === 'line',
      symbolSize: type === 'line' ? 8 : undefined,
      data: categories.map((category) => {
        const matchedRow = rows.find((item) => item[rowFieldName.value] === category && item[columnFieldName.value] === seriesName)
        return matchedRow ? matchedRow[metricField] : null
      }),
      lineStyle: type === 'line'
        ? {
            width: 3,
            color: chartColorPalette[index % chartColorPalette.length]
          }
        : undefined,
      itemStyle: type !== 'line'
        ? {
            color: chartColorPalette[index % chartColorPalette.length]
          }
        : undefined
    }))
  }
}

const buildPieChart = (rows, metricField) => {
  const data = columnFieldName.value
    ? rows.map((item) => ({
        name: `${item[rowFieldName.value]} / ${buildSeriesName(item[columnFieldName.value])}`,
        value: item[metricField]
      }))
    : rows.map((item) => ({
        name: item[rowFieldName.value],
        value: item[metricField]
      }))

  return {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      top: 0,
      textStyle: {
        color: '#475569'
      }
    },
    series: [
      {
        name: metricDetail.value?.nameZh || '指标值',
        type: 'pie',
        radius: ['36%', '68%'],
        center: ['50%', '58%'],
        data,
        label: {
          color: '#475569'
        }
      }
    ]
  }
}

const chartOption = computed(() => {
  const rows = resultBundle.value?.rows || []
  if (!rows.length || !rowFieldName.value) {
    return null
  }

  const metricField = metricValueFieldName.value

  if (analysisDraft.renderType === 'pie') {
    return buildPieChart(rows, metricField)
  }

  const chartType = analysisDraft.renderType === 'bar' ? 'bar' : 'line'
  if (!columnFieldName.value) {
    return buildSingleSeriesChart(rows, chartType, metricField)
  }
  return buildMultiSeriesChart(rows, chartType, metricField)
})

const chartEmptyDescription = computed(() => {
  const labelMap = {
    line: '折线图至少需要一个行维度。',
    bar: '柱状图至少需要一个行维度。',
    pie: '饼状图至少需要一个行维度。'
  }
  return labelMap[analysisDraft.renderType] || '当前图表缺少维度配置。'
})

watch(
  () => analysisDraft.rowDimensionFieldId,
  (value) => {
    if (value && value === analysisDraft.columnDimensionFieldId) {
      analysisDraft.columnDimensionFieldId = null
    }
  }
)

const loadFieldOptions = async (metric) => {
  // SQL 指标：使用 sqlConf 中定义的 metric 和 dimensions 构建虚拟字段
  if (metric?.type === 'SQL_METRICS' && metric?.sqlConf) {
    // sqlConf 可能是对象，也可能是 JSON 字符串
    const conf = typeof metric.sqlConf === 'string'
      ? JSON.parse(metric.sqlConf).conf
      : metric.sqlConf.conf

    if (conf) {
      const metricField = conf.metric || 'metric_value'
      const dimensions = Array.isArray(conf.dimensions) ? conf.dimensions : []

      fieldOptions.value = dimensions.map((dim) => ({
        id: `sql_dim_${dim}`,
        fieldId: `sql_dim_${dim}`,
        name: dim,
        nameZh: dim,
        dataType: 'STRING',
        label: dim
      }))
      return
    }
  }

  // 普通指标：从数据库元数据加载字段
  if (!metric?.schemaId || !Array.isArray(metric.tableIds) || metric.tableIds.length === 0) {
    fieldOptions.value = []
    return
  }

  const responses = await Promise.all(metric.tableIds.map((tableId) => listMetaFields({
    schemaId: metric.schemaId,
    tableId,
    status: 3,
    pageNo: 1,
    pageSize: 500
  })))

  fieldOptions.value = responses.flatMap((item) => item.records || []).map(normalizeFieldOption)
}

const loadSchemaDetail = async (schemaId) => {
  if (!schemaId) {
    schemaDetail.value = null
    return
  }
  schemaDetail.value = await getMetaSchemaDetail(schemaId)
}

const applyDraftFromMetric = () => {
  analysisDraft.rowDimensionFieldId = null
  analysisDraft.columnDimensionFieldId = null
  analysisDraft.renderType = 'pivot'
  analysisDraft.chartType = 'line'
  analysisDraft.filters = cloneFilterConfig(metricDetail.value?.filterConfig).filter
  analysisDraft.dateCondition = metricDetail.value?.dateCondition
    ? {
        ...createEmptyDateCondition(),
        ...metricDetail.value.dateCondition
      }
    : createEmptyDateCondition()
}

const applyDraftFromCard = () => {
  const sourceConfig = parseSourceConfig(metricCardDetail.value?.sourceConfig)
  const filters = cloneFilterConfig(metricCardDetail.value?.filterConfig)

  analysisDraft.rowDimensionFieldId = sourceConfig.rowDimensionFieldIds[0] || null
  analysisDraft.columnDimensionFieldId = sourceConfig.columnDimensionFieldIds[0] || null
  analysisDraft.renderType = sourceConfig.renderType || 'pivot'
  analysisDraft.chartType = sourceConfig.chartType || 'line'
  analysisDraft.filters = filters.filter.length > 0 ? filters.filter : []
  analysisDraft.dateCondition = metricCardDetail.value?.dateCondition
    ? {
        ...createEmptyDateCondition(),
        ...metricCardDetail.value.dateCondition
      }
    : createEmptyDateCondition()
}

const resetAnalysisDraft = () => {
  if (sourceType.value === 'card' && metricCardDetail.value) {
    applyDraftFromCard()
    return
  }

  applyDraftFromMetric()
}

const bootstrapPage = async () => {
  try {
    booting.value = true
    resultBundle.value = null

    if (sourceType.value === 'card') {
      metricCardDetail.value = await getMetricCardDetail(entityId.value)
      metricDetail.value = await getMetricDetail(metricCardDetail.value.metricId)
    } else {
      metricCardDetail.value = null
      metricDetail.value = await getMetricDetail(entityId.value)
    }

    await Promise.all([
      loadFieldOptions(metricDetail.value),
      loadSchemaDetail(metricDetail.value?.schemaId)
    ])
    resetAnalysisDraft()
    await runQuery()
  } finally {
    booting.value = false
  }
}

onMounted(bootstrapPage)
watch(() => route.fullPath, bootstrapPage)

const addFilter = () => {
  analysisDraft.filters.push(createEmptyFilter())
}

const removeFilter = (index) => {
  analysisDraft.filters.splice(index, 1)
}

const addSort = () => {
  analysisDraft.sorts.push({ fieldId: null, direction: 'ASC' })
}

const removeSort = (index) => {
  analysisDraft.sorts.splice(index, 1)
}

const handleFilterFieldChange = (filterItem) => {
  const fieldMeta = fieldLookupMap.value.get(filterItem.fieldId)
  if (!fieldMeta) {
    Object.assign(filterItem, createEmptyFilter())
    return
  }

  filterItem.fieldName = fieldMeta.name
  filterItem.fieldNameZh = fieldMeta.nameZh
  filterItem.dataType = fieldMeta.dataType
  filterItem.opt = resolveOperatorsByDataType(fieldMeta.dataType)[0]?.value || 'EQ'
  filterItem.value = filterItem.opt === 'BETWEEN' ? ['', ''] : ['']
}

const handleDateFieldChange = (fieldId) => {
  const fieldMeta = fieldLookupMap.value.get(fieldId)
  if (!fieldMeta) {
    analysisDraft.dateCondition = createEmptyDateCondition()
    return
  }

  analysisDraft.dateCondition.fieldId = fieldMeta.fieldId
  analysisDraft.dateCondition.fieldName = fieldMeta.name
  analysisDraft.dateCondition.fieldNameZh = fieldMeta.nameZh
}

const buildRuntimeFilterConfig = () => buildFilterPayload(analysisDraft.filters)

const buildMetricCardPayload = (formValue = {}) => {
  const selectedFields = mergeDimensionFieldIds(
    analysisDraft.rowDimensionFieldId ? [analysisDraft.rowDimensionFieldId] : [],
    analysisDraft.columnDimensionFieldId ? [analysisDraft.columnDimensionFieldId] : []
  ).map((fieldId) => fieldLookupMap.value.get(fieldId)).filter(Boolean)

  return {
    ...(metricCardDetail.value ? {
      name: metricCardDetail.value.name,
      nameZh: metricCardDetail.value.nameZh,
      description: metricCardDetail.value.description,
      status: metricCardDetail.value.status,
      metricId: metricCardDetail.value.metricId
    } : {}),
    ...formValue,
    metricId: metricDetail.value.id,
    sourceConfig: stringifySourceConfig({
      renderType: analysisDraft.renderType,
      chartType: analysisDraft.renderType === 'pivot' ? 'line' : analysisDraft.renderType,
      rowDimensionFieldIds: analysisDraft.rowDimensionFieldId ? [analysisDraft.rowDimensionFieldId] : [],
      columnDimensionFieldIds: analysisDraft.columnDimensionFieldId ? [analysisDraft.columnDimensionFieldId] : []
    }),
    dimensionConf: buildDimensionConf(selectedFields),
    filterConfig: buildRuntimeFilterConfig(),
    dateCondition: normalizeDateCondition(analysisDraft.dateCondition),
    hasDateCondition: Boolean(analysisDraft.dateCondition?.fieldId)
  }
}

const runQuery = async () => {
  if (!metricDetail.value) {
    return
  }

  if (['line', 'bar', 'pie'].includes(analysisDraft.renderType) && !analysisDraft.rowDimensionFieldId && !isSqlMetric.value) {
    const renderLabel = {
      line: '折线图',
      bar: '柱状图',
      pie: '饼状图'
    }[analysisDraft.renderType]
    ElMessage.warning(`${renderLabel}至少需要一个行维度`)
    return
  }

  try {
    querying.value = true
    const dimensionFieldIds = isSqlMetric.value
      ? []
      : mergeDimensionFieldIds(
          analysisDraft.rowDimensionFieldId ? [analysisDraft.rowDimensionFieldId] : [],
          analysisDraft.columnDimensionFieldId ? [analysisDraft.columnDimensionFieldId] : []
        )

    const activeSorts = analysisDraft.sorts
      .filter((s) => s.fieldId !== undefined && s.fieldId !== null)
      .map((s) => ({ fieldId: s.fieldId, direction: s.direction || 'ASC' }))

    const payload = {
      dimensionFieldIds,
      filterConfig: isSqlMetric.value ? null : buildRuntimeFilterConfig(),
      dateCondition: isSqlMetric.value ? null : normalizeDateCondition(analysisDraft.dateCondition),
      sorts: activeSorts.length > 0 ? activeSorts : undefined,
      limit: analysisDraft.limit > 0 ? analysisDraft.limit : undefined
    }

    const response = sourceType.value === 'card'
      ? await executeMetricCard({
          metricCardId: metricCardDetail.value.id,
          ...payload
        })
      : await executeMetric({
          metricId: metricDetail.value.id,
          ...payload
        })

    resultBundle.value = {
      columns: response.columns || [],
      rows: response.rows || [],
      rowCount: response.rowCount ?? (response.rows || []).length
    }
  } finally {
    querying.value = false
  }
}

const formatCellValue = (value, columnProp) => {
  /* 数值型时间字段采用 YYYY-MM-DD HH:00 格式展示。 */
  const dateFieldMeta = fieldLookupMap.value.get(analysisDraft.dateCondition.fieldId)
  const isDateDimension = dateFieldMeta
    && dateFieldMeta.dataType === 'NUMBER'
    && (dateFieldMeta.name === columnProp || dateFieldMeta.fieldId === analysisDraft.dateCondition.fieldId)
  if (isDateDimension) {
    return formatDtValue(value)
  }
  return formatMetricValue(value)
}

const openSaveCardDialog = () => {
  saveCardDialog.initialValue = {
    name: metricDetail.value?.name || '',
    nameZh: metricDetail.value?.nameZh || '',
    description: metricDetail.value?.description || '',
    status: 1
  }
  saveCardDialog.visible = true
}

const saveCurrentCardConfig = async () => {
  if (sourceType.value !== 'card' || !metricCardDetail.value?.id) {
    return
  }

  try {
    savingCardConfig.value = true
    const payload = buildMetricCardPayload()
    await updateMetricCard(metricCardDetail.value.id, payload)
    metricCardDetail.value = await getMetricCardDetail(metricCardDetail.value.id)
    ElMessage.success('当前指标卡配置已保存')
  } finally {
    savingCardConfig.value = false
  }
}

const saveMetricCard = async (formValue) => {
  try {
    saveCardDialog.loading = true
    await createMetricCard(buildMetricCardPayload(formValue))
    saveCardDialog.visible = false
    ElMessage.success('指标卡已保存')
  } finally {
    saveCardDialog.loading = false
  }
}

const backToList = () => {
  router.push(sourceType.value === 'card' ? '/metrics/cards' : '/metrics/definitions')
}
</script>

<style scoped>
.analysis-page {
  display: grid;
  gap: 20px;
}

.analysis-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.headline-copy {
  display: grid;
  gap: 6px;
}

.page-eyebrow {
  margin: 0;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.headline-copy h2 {
  margin: 0;
  font-size: 30px;
}

.metric-description {
  max-width: 880px;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.6;
}

.headline-actions {
  display: flex;
  gap: 12px;
}

.analysis-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.analysis-config-panel,
.analysis-result-panel {
  display: grid;
  gap: 18px;
  padding: 22px;
  border-radius: 24px;
  background: rgba(15, 23, 42, 0.9);
  border: 1px solid rgba(148, 163, 184, 0.16);
  box-shadow: var(--shadow-md);
}

.analysis-result-panel {
  width: 100%;
}

.info-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.info-strip div {
  display: grid;
  gap: 4px;
  padding: 14px 16px;
  border-radius: 18px;
  background: linear-gradient(180deg, rgba(30, 41, 59, 0.82) 0%, rgba(15, 23, 42, 0.96) 100%);
  border: 1px solid rgba(147, 197, 253, 0.28);
}

.info-strip span {
  color: var(--text-secondary);
  font-size: 12px;
}

.info-strip strong {
  color: var(--text-primary);
}

.config-section {
  display: grid;
  gap: 14px;
  padding-top: 2px;
}

.section-title {
  display: grid;
  gap: 4px;
}

.section-title h3 {
  margin: 0;
  font-size: 18px;
}

.dimension-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.filter-list,
.sort-list {
  display: grid;
  gap: 12px;
}

.filter-row,
.sort-row {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr 1.6fr auto;
  gap: 10px;
  align-items: start;
}

.sort-row {
  grid-template-columns: 1.5fr 1fr auto;
}

.limit-hint {
  margin-left: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}

.filter-value-shell {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.empty-value-text {
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--surface-secondary);
  color: var(--text-secondary);
  font-size: 13px;
}

.section-actions,
.footer-actions {
  display: flex;
  gap: 12px;
}

.footer-actions {
  justify-content: flex-end;
  padding-top: 8px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.result-header h3 {
  margin: 0;
  font-size: 24px;
}

.result-loading,
.result-body {
  min-height: 420px;
}

.line-chart {
  height: 420px;
}

.display-mode-group {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.analysis-page :deep(.display-mode-group .el-radio-button__inner) {
  min-width: 92px;
  color: var(--text-primary);
}

.analysis-page :deep(.display-mode-group .el-radio-button__original-radio:checked + .el-radio-button__inner) {
  color: #ffffff;
  background: var(--primary-color);
  border-color: var(--primary-color);
  box-shadow: -1px 0 0 0 var(--primary-color);
}

@media (max-width: 860px) {
  .analysis-header {
    flex-direction: column;
    align-items: stretch;
  }

  .dimension-grid,
  .filter-row,
  .sort-row,
  .info-strip {
    grid-template-columns: 1fr;
  }
}
</style>
