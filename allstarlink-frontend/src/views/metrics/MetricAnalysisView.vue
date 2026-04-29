<template>
  <section class="analysis-page">
    <header class="analysis-header">
      <div class="headline-copy">
        <p class="page-eyebrow">Metric Analysis</p>
        <h2>{{ metricDetail?.nameZh || '指标分析' }}</h2>
        <span>{{ metricDetail?.description || '通过行列维度、低代码过滤器和时间范围组合查询结果。' }}</span>
      </div>

      <div class="headline-actions">
        <el-button @click="backToList">返回列表</el-button>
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
            <strong>{{ metricDetail?.schemaId || '-' }}</strong>
          </div>
          <div>
            <span>表</span>
            <strong>{{ metricDetail?.tableName || 'SQL 结果集' }}</strong>
          </div>
          <div>
            <span>聚合方式</span>
            <strong>{{ metricDetail?.measureType || '-' }}</strong>
          </div>
        </section>

        <section class="config-section">
          <div class="section-title">
            <h3>展示维度</h3>
            <span>行维度控制透视表行头和折线图 X 轴，列维度控制透视列头和折线图分组。</span>
          </div>

          <div v-if="isSqlMetric" class="section-note warning-note">
            SQL 指标不支持额外维度、过滤和时间范围配置。
          </div>

          <div v-else class="dimension-grid">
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
              <el-radio-group v-model="analysisDraft.renderType">
                <el-radio-button label="pivot">透视表</el-radio-button>
                <el-radio-button label="line">折线图</el-radio-button>
              </el-radio-group>
            </el-form-item>
          </div>
        </section>

        <section v-if="!isSqlMetric" class="config-section">
          <div class="section-title">
            <h3>过滤配置</h3>
            <span>字段、操作符和值都由元数据驱动，不再直接编辑 JSON。</span>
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
                <template v-if="filterItem.opt === 'IS_NULL'">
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
            <span>时间范围字段与时间类型分开配置，`CUSTOM` 时允许输入开始与结束时间。</span>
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

        <section v-if="drillStack.length" class="config-section">
          <div class="section-title">
            <h3>下钻路径</h3>
            <span>点击标签可以回退到指定层级。</span>
          </div>

          <div class="drill-tags">
            <button
              v-for="(item, index) in drillStack"
              :key="`${item.fieldId}-${item.value}-${index}`"
              class="drill-tag"
              type="button"
              @click="rollbackDrill(index)"
            >
              {{ item.fieldNameZh }} = {{ item.value }}
            </button>
            <el-button text @click="clearDrill">清空</el-button>
          </div>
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
            <div class="result-hint">点击首列维度值可继续下钻分析。</div>
            <el-table :data="pivotData.rows" stripe @cell-click="handlePivotCellClick">
              <el-table-column
                v-for="column in pivotColumns"
                :key="column.prop"
                :prop="column.prop"
                :label="column.label"
                :min-width="column.prop === rowFieldName ? 160 : 140"
              >
                <template #default="{ row, column: cellColumn }">
                  <button
                    v-if="cellColumn.property === rowFieldName && canDrill"
                    type="button"
                    class="drill-value-button"
                  >
                    {{ row[cellColumn.property] }}
                  </button>
                  <span v-else>{{ formatMetricValue(row[cellColumn.property]) }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div v-else class="result-body">
            <v-chart v-if="lineOption" class="line-chart" :option="lineOption" autoresize @click="handleLinePointClick" />
            <el-empty v-else description="折线图至少需要一个行维度。" />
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
import { LineChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import MetricCardSaveDialog from '@/components/metric/MetricCardSaveDialog.vue'
import { listMetaFields } from '@/api/metaApi'
import {
  createMetricCard,
  executeMetric,
  executeMetricCard,
  getMetricCardDetail,
  getMetricDetail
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
  formatMetricValue,
  isEmptyMetricResult,
  normalizeDateCondition,
  normalizeFieldOption,
  resolveOperatorsByDataType
} from '@/utils/metricAnalysis'
import { mergeDimensionFieldIds, parseSourceConfig, stringifySourceConfig } from '@/utils/metricSourceConfig'

use([CanvasRenderer, LineChart, GridComponent, LegendComponent, TooltipComponent])

const router = useRouter()
const route = useRoute()

const booting = ref(false)
const querying = ref(false)
const metricDetail = ref(null)
const metricCardDetail = ref(null)
const fieldOptions = ref([])
const resultBundle = ref(null)
const drillStack = ref([])

const analysisDraft = reactive({
  rowDimensionFieldId: null,
  columnDimensionFieldId: null,
  renderType: 'pivot',
  chartType: 'line',
  filters: [],
  dateCondition: createEmptyDateCondition()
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

const sourceType = computed(() => route.meta?.sourceType || 'metric')
const entityId = computed(() => Number(route.params.id))
const isSqlMetric = computed(() => metricDetail.value?.type === 'SQL_METRICS')
const fieldLookupMap = computed(() => buildFieldLookupMap(fieldOptions.value))
const availableDimensionOptions = computed(() => fieldOptions.value.filter((item) => item.dataType !== 'BOOLEAN'))
const columnDimensionOptions = computed(() => {
  return availableDimensionOptions.value.filter((item) => item.fieldId !== analysisDraft.rowDimensionFieldId)
})
const dateFieldOptions = computed(() => fieldOptions.value.filter((item) => item.dataType === 'DATETIME'))

const rowFieldName = computed(() => fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)?.name || '')
const rowFieldLabel = computed(() => fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)?.nameZh || '')
const columnFieldName = computed(() => fieldLookupMap.value.get(analysisDraft.columnDimensionFieldId)?.name || '')
const canDrill = computed(() => !isSqlMetric.value && Boolean(analysisDraft.rowDimensionFieldId))

const pivotData = computed(() => {
  const rows = resultBundle.value?.rows || []
  return buildPivotData(rows, rowFieldName.value, columnFieldName.value)
})

const pivotColumns = computed(() => {
  if (!rowFieldName.value) {
    return [{ prop: 'metric_value', label: '指标值' }]
  }

  return pivotData.value.columns.map((item) => ({
    ...item,
    label: item.prop === rowFieldName.value ? rowFieldLabel.value || item.label : item.label
  }))
})

const lineOption = computed(() => {
  const rows = resultBundle.value?.rows || []
  if (!rows.length || !rowFieldName.value) {
    return null
  }

  if (!columnFieldName.value) {
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: 24, right: 24, top: 32, bottom: 24, containLabel: true },
      xAxis: {
        type: 'category',
        data: rows.map((item) => item[rowFieldName.value])
      },
      yAxis: {
        type: 'value'
      },
      series: [
        {
          name: metricDetail.value?.nameZh || '指标值',
          type: 'line',
          smooth: true,
          symbolSize: 8,
          data: rows.map((item) => item.metric_value),
          lineStyle: {
            width: 3,
            color: '#1d4ed8'
          }
        }
      ]
    }
  }

  const categories = [...new Set(rows.map((item) => item[rowFieldName.value]))]
  const seriesNames = [...new Set(rows.map((item) => item[columnFieldName.value]))]

  return {
    tooltip: { trigger: 'axis' },
    legend: { top: 0 },
    grid: { left: 24, right: 24, top: 48, bottom: 24, containLabel: true },
    xAxis: {
      type: 'category',
      data: categories
    },
    yAxis: {
      type: 'value'
    },
    series: seriesNames.map((seriesName, index) => ({
      name: seriesName,
      type: 'line',
      smooth: true,
      symbolSize: 8,
      data: categories.map((category) => {
        const matchedRow = rows.find((item) => item[rowFieldName.value] === category && item[columnFieldName.value] === seriesName)
        return matchedRow ? matchedRow.metric_value : null
      }),
      lineStyle: {
        width: 3,
        color: index % 2 === 0 ? '#1d4ed8' : '#0284c7'
      }
    }))
  }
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
  if (!metric?.schemaId || !Array.isArray(metric.tableIds) || metric.tableIds.length === 0) {
    fieldOptions.value = []
    return
  }

  const responses = await Promise.all(metric.tableIds.map((tableId) => listMetaFields({
    schemaId: metric.schemaId,
    tableId,
    pageNo: 1,
    pageSize: 500
  })))

  fieldOptions.value = responses.flatMap((item) => item.records || []).map(normalizeFieldOption)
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
  drillStack.value = []
  if (sourceType.value === 'card' && metricCardDetail.value) {
    applyDraftFromCard()
    return
  }

  analysisDraft.rowDimensionFieldId = null
  analysisDraft.columnDimensionFieldId = null
  analysisDraft.renderType = 'pivot'
  analysisDraft.chartType = 'line'
  analysisDraft.filters = []
  analysisDraft.dateCondition = createEmptyDateCondition()
}

const bootstrapPage = async () => {
  try {
    booting.value = true
    resultBundle.value = null
    drillStack.value = []

    if (sourceType.value === 'card') {
      metricCardDetail.value = await getMetricCardDetail(entityId.value)
      metricDetail.value = await getMetricDetail(metricCardDetail.value.metricId)
    } else {
      metricCardDetail.value = null
      metricDetail.value = await getMetricDetail(entityId.value)
    }

    await loadFieldOptions(metricDetail.value)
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

const buildRuntimeFilterConfig = () => {
  const baseFilterPayload = buildFilterPayload(analysisDraft.filters)

  if (drillStack.value.length === 0) {
    return baseFilterPayload
  }

  const drillFilters = drillStack.value.map((item) => ({
    fieldId: item.fieldId,
    fieldName: item.fieldName,
    fieldNameZh: item.fieldNameZh,
    opt: 'EQ',
    value: [item.value],
    dataType: item.dataType
  }))

  return {
    filter: [...(baseFilterPayload?.filter || []), ...drillFilters]
  }
}

const runQuery = async () => {
  if (!metricDetail.value) {
    return
  }

  if (analysisDraft.renderType === 'line' && !analysisDraft.rowDimensionFieldId && !isSqlMetric.value) {
    ElMessage.warning('折线图至少需要一个行维度')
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

    const payload = {
      dimensionFieldIds,
      filterConfig: isSqlMetric.value ? null : buildRuntimeFilterConfig(),
      dateCondition: isSqlMetric.value ? null : normalizeDateCondition(analysisDraft.dateCondition)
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

const handlePivotCellClick = (row, column) => {
  if (!canDrill.value || column.property !== rowFieldName.value) {
    return
  }

  const fieldMeta = fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)
  if (!fieldMeta) {
    return
  }

  appendDrill({
    fieldId: fieldMeta.fieldId,
    fieldName: fieldMeta.name,
    fieldNameZh: fieldMeta.nameZh,
    dataType: fieldMeta.dataType,
    value: row[column.property]
  })
}

const handleLinePointClick = (params) => {
  if (!canDrill.value || !rowFieldName.value) {
    return
  }

  const row = resultBundle.value?.rows?.[params?.dataIndex]
  const fieldMeta = fieldLookupMap.value.get(analysisDraft.rowDimensionFieldId)
  if (!row || !fieldMeta) {
    return
  }

  appendDrill({
    fieldId: fieldMeta.fieldId,
    fieldName: fieldMeta.name,
    fieldNameZh: fieldMeta.nameZh,
    dataType: fieldMeta.dataType,
    value: row[rowFieldName.value]
  })
}

const appendDrill = async (item) => {
  const existedIndex = drillStack.value.findIndex((stackItem) => stackItem.fieldId === item.fieldId)
  if (existedIndex >= 0) {
    drillStack.value.splice(existedIndex, 1, item)
    drillStack.value = drillStack.value.slice(0, existedIndex + 1)
  } else {
    drillStack.value = [...drillStack.value, item]
  }
  await runQuery()
}

const rollbackDrill = async (index) => {
  drillStack.value = drillStack.value.slice(0, index + 1)
  await runQuery()
}

const clearDrill = async () => {
  drillStack.value = []
  await runQuery()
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

const saveMetricCard = async (formValue) => {
  try {
    saveCardDialog.loading = true
    const selectedFields = mergeDimensionFieldIds(
      analysisDraft.rowDimensionFieldId ? [analysisDraft.rowDimensionFieldId] : [],
      analysisDraft.columnDimensionFieldId ? [analysisDraft.columnDimensionFieldId] : []
    ).map((fieldId) => fieldLookupMap.value.get(fieldId)).filter(Boolean)

    await createMetricCard({
      ...formValue,
      metricId: metricDetail.value.id,
      sourceConfig: stringifySourceConfig({
        renderType: analysisDraft.renderType,
        chartType: analysisDraft.chartType,
        rowDimensionFieldIds: analysisDraft.rowDimensionFieldId ? [analysisDraft.rowDimensionFieldId] : [],
        columnDimensionFieldIds: analysisDraft.columnDimensionFieldId ? [analysisDraft.columnDimensionFieldId] : []
      }),
      dimensionConf: buildDimensionConf(selectedFields),
      filterConfig: buildFilterPayload(analysisDraft.filters),
      dateCondition: normalizeDateCondition(analysisDraft.dateCondition),
      hasDateCondition: Boolean(analysisDraft.dateCondition?.fieldId)
    })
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

.headline-copy span {
  color: var(--text-secondary);
}

.headline-actions {
  display: flex;
  gap: 12px;
}

.analysis-shell {
  display: grid;
  grid-template-columns: minmax(340px, 420px) minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.analysis-config-panel,
.analysis-result-panel {
  display: grid;
  gap: 18px;
  padding: 22px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.94);
  border: 1px solid rgba(148, 163, 184, 0.16);
  box-shadow: var(--shadow-md);
}

.info-strip {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.info-strip div {
  display: grid;
  gap: 4px;
  padding: 14px 16px;
  border-radius: 18px;
  background: linear-gradient(180deg, rgba(239, 246, 255, 0.84) 0%, rgba(255, 255, 255, 0.96) 100%);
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

.section-title span {
  color: var(--text-secondary);
  font-size: 13px;
}

.dimension-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.filter-list {
  display: grid;
  gap: 12px;
}

.filter-row {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr 1.6fr auto;
  gap: 10px;
  align-items: start;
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

.warning-note {
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(255, 251, 235, 0.96);
  border: 1px solid rgba(245, 158, 11, 0.24);
  color: #b45309;
}

.drill-tags {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}

.drill-tag {
  border: none;
  border-radius: 999px;
  padding: 8px 12px;
  background: rgba(219, 234, 254, 0.96);
  color: #1d4ed8;
  cursor: pointer;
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

.result-hint {
  margin-bottom: 12px;
  color: var(--text-secondary);
  font-size: 13px;
}

.drill-value-button {
  padding: 0;
  border: none;
  background: transparent;
  color: #1d4ed8;
  cursor: pointer;
}

.line-chart {
  height: 420px;
}

@media (max-width: 1200px) {
  .analysis-shell {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 860px) {
  .analysis-header {
    flex-direction: column;
    align-items: stretch;
  }

  .dimension-grid,
  .filter-row {
    grid-template-columns: 1fr;
  }
}
</style>
