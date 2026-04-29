import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { createMetric, executeMetric, updateMetric } from '@/api/metricApi'

const STORAGE_KEY = 'metric-workbench:v1'

const seedMetrics = () => ([
  {
    id: 'metric_local_gmv',
    backendId: null,
    syncState: 'local',
    name: 'gmv_total',
    nameZh: '交易总金额',
    type: 'ATOMIC_METRICS',
    status: 1,
    description: '用于演示基础金额聚合与区域下钻的本地指标。',
    schemaId: 1,
    tableName: 'trade_order',
    tableIds: [101],
    fieldIds: [1001],
    measureType: 'SUM',
    parentIds: [],
    expression: '',
    sqlConf: null,
    dimensionOptions: [
      { id: 2001, key: 'region', label: '区域', dataType: 'STRING', samples: ['北区', '东区', '南区', '西区'] },
      { id: 2002, key: 'channel', label: '渠道', dataType: 'STRING', samples: ['直营', '代理', '线上', '联营'] },
      { id: 2003, key: 'stat_date', label: '统计日期', dataType: 'DATETIME', samples: ['2026-04-01', '2026-04-02', '2026-04-03', '2026-04-04', '2026-04-05', '2026-04-06'] }
    ],
    defaultSourceConfig: JSON.stringify({
      columns: [
        { field: 'region', label: '区域', width: 160 },
        { field: 'metric_value', label: '交易总金额', align: 'right', formatter: 'number' }
      ],
      summary: true,
      stripe: true
    }, null, 2)
  },
  {
    id: 'metric_local_merchants',
    backendId: null,
    syncState: 'local',
    name: 'merchant_active_cnt',
    nameZh: '活跃商户数',
    type: 'ATOMIC_METRICS',
    status: 1,
    description: '按城市或行业查看活跃商户数量。',
    schemaId: 1,
    tableName: 'merchant_trade',
    tableIds: [102],
    fieldIds: [1002],
    measureType: 'DISTINCT_COUNT',
    parentIds: [],
    expression: '',
    sqlConf: null,
    dimensionOptions: [
      { id: 2101, key: 'city', label: '城市', dataType: 'STRING', samples: ['Los Angeles', 'Seattle', 'Houston', 'Chicago'] },
      { id: 2102, key: 'industry', label: '行业', dataType: 'STRING', samples: ['零售', '餐饮', '服务', '科技'] },
      { id: 2103, key: 'stat_date', label: '统计日期', dataType: 'DATETIME', samples: ['2026-04-01', '2026-04-02', '2026-04-03', '2026-04-04', '2026-04-05', '2026-04-06'] }
    ],
    defaultSourceConfig: JSON.stringify({
      columns: [
        { field: 'city', label: '城市', width: 180 },
        { field: 'metric_value', label: '活跃商户数', align: 'right', formatter: 'number' }
      ],
      summary: false,
      stripe: true
    }, null, 2)
  },
  {
    id: 'metric_local_sql',
    backendId: null,
    syncState: 'local',
    name: 'sql_demo',
    nameZh: '自定义 SQL 示例',
    type: 'SQL_METRICS',
    status: 1,
    description: '原样展示 SQL 返回结果，不附加维度、过滤和时间修饰。',
    schemaId: 1,
    tableName: '',
    tableIds: [],
    fieldIds: [],
    measureType: '',
    parentIds: [],
    expression: '',
    sqlConf: {
      sql: "select 'North' as region, 1280 as metric_value union all select 'East' as region, 960 as metric_value",
      conf: {
        metric: 'metric_value',
        dimensions: ['region'],
        timeField: ''
      }
    },
    dimensionOptions: [],
    defaultSourceConfig: JSON.stringify({
      columns: [
        { field: 'region', label: '区域', width: 160 },
        { field: 'metric_value', label: '指标值', align: 'right', formatter: 'number' }
      ],
      stripe: true
    }, null, 2)
  }
])

const safeJsonParse = (value, fallbackValue) => {
  try {
    return JSON.parse(value)
  } catch (error) {
    return fallbackValue
  }
}

const buildDefaultSourceConfig = (dimensionOptions = [], metricLabel = '指标值') => {
  const firstDimension = Array.isArray(dimensionOptions) && dimensionOptions.length > 0 ? dimensionOptions[0] : null

  return JSON.stringify({
    columns: [
      ...(firstDimension ? [{ field: firstDimension.key, label: firstDimension.label, width: 180 }] : []),
      { field: 'metric_value', label: metricLabel, align: 'right', formatter: 'number' }
    ],
    stripe: true,
    summary: false
  }, null, 2)
}

const resolveBackendId = (payload) => {
  if (typeof payload === 'number' || typeof payload === 'string') {
    return payload
  }

  if (payload && typeof payload === 'object') {
    return payload.id ?? payload.metricId ?? null
  }

  return null
}

const toBackendMetricPayload = (metric) => {
  const basePayload = {
    name: metric.name,
    nameZh: metric.nameZh,
    schemaId: metric.schemaId ? Number(metric.schemaId) : null,
    tableIds: Array.isArray(metric.tableIds) ? metric.tableIds : [],
    tableName: metric.tableName,
    type: metric.type,
    sqlConf: null,
    measureType: metric.measureType || '',
    parentIds: Array.isArray(metric.parentIds) ? metric.parentIds : [],
    expression: metric.expression || '',
    fieldIds: Array.isArray(metric.fieldIds) ? metric.fieldIds : [],
    filterConfig: null,
    dateCondition: null,
    hasDateCondition: false,
    description: metric.description || '',
    status: metric.status ?? 1
  }

  if (metric.type === 'SQL_METRICS') {
    return {
      ...basePayload,
      tableIds: [],
      tableName: '',
      measureType: '',
      parentIds: [],
      expression: '',
      fieldIds: [],
      sqlConf: {
        sql: metric.sqlConf?.sql || '',
        conf: {
          metric: 'metric_value',
          dimensions: [],
          timeField: ''
        }
      }
    }
  }

  return basePayload
}

const createLocalMetricId = () => `metric_local_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`

const hashCode = (value) => {
  let hash = 0
  const text = String(value || 'metric')
  for (let index = 0; index < text.length; index += 1) {
    hash = (hash << 5) - hash + text.charCodeAt(index)
    hash |= 0
  }
  return Math.abs(hash)
}

const numberValue = (seed, index = 0) => 880 + (seed % 640) + (index * 97)

const buildSelectedDimensions = (metric, dimensionFieldIds = []) => {
  if (!Array.isArray(metric.dimensionOptions)) {
    return []
  }
  return metric.dimensionOptions.filter((item) => dimensionFieldIds.includes(item.id))
}

const buildDrillFilterConfig = (drillPath = []) => {
  if (!Array.isArray(drillPath) || drillPath.length === 0) {
    return null
  }

  return {
    filter: drillPath.map((item) => ({
      fieldId: item.fieldId,
      fieldName: item.key,
      fieldNameZh: item.label,
      opt: 'EQ',
      value: [item.value],
      dataType: item.dataType || 'STRING'
    }))
  }
}

const buildMockRows = (metric, selectedDimensions, drillPath = []) => {
  const seed = hashCode(metric.id || metric.name)
  if (!selectedDimensions.length) {
    return [{ metric_value: numberValue(seed, 0) }]
  }

  const drillMap = new Map(drillPath.map((item) => [item.key, item.value]))
  const firstDimension = selectedDimensions[0]
  const secondDimension = selectedDimensions[1]
  const firstSamples = (drillMap.has(firstDimension.key)
    ? [drillMap.get(firstDimension.key)]
    : (firstDimension.samples || ['A', 'B', 'C', 'D'])).slice(0, 6)

  if (!secondDimension) {
    return firstSamples.map((sample, index) => ({
      [firstDimension.key]: sample,
      metric_value: numberValue(seed, index)
    }))
  }

  const secondSamples = (drillMap.has(secondDimension.key)
    ? [drillMap.get(secondDimension.key)]
    : (secondDimension.samples || ['X', 'Y', 'Z'])).slice(0, 2)
  const rows = []
  firstSamples.slice(0, 4).forEach((firstSample, firstIndex) => {
    secondSamples.forEach((secondSample, secondIndex) => {
      rows.push({
        [firstDimension.key]: firstSample,
        [secondDimension.key]: secondSample,
        metric_value: numberValue(seed, (firstIndex * 2) + secondIndex)
      })
    })
  })
  return rows
}

const buildMockColumns = (rows) => {
  if (!Array.isArray(rows) || rows.length === 0) {
    return []
  }

  return Object.keys(rows[0]).map((key) => ({
    name: key,
    type: key === 'metric_value' ? 'NUMBER' : 'STRING'
  }))
}

const normalizeQueryResult = (result) => ({
  columns: Array.isArray(result?.columns) ? result.columns : [],
  rows: Array.isArray(result?.rows) ? result.rows : [],
  rowCount: typeof result?.rowCount === 'number'
    ? result.rowCount
    : (Array.isArray(result?.rows) ? result.rows.length : 0)
})

export const useMetricWorkbenchStore = defineStore('metricWorkbench', {
  state: () => ({
    metrics: [],
    selectedMetricId: null
  }),

  getters: {
    selectedMetric: (state) => state.metrics.find((item) => item.id === state.selectedMetricId) || null
  },

  actions: {
    loadMetrics() {
      const cachedValue = typeof window !== 'undefined' ? window.localStorage.getItem(STORAGE_KEY) : null
      const restoredMetrics = cachedValue ? safeJsonParse(cachedValue, null) : null
      this.metrics = Array.isArray(restoredMetrics) && restoredMetrics.length > 0 ? restoredMetrics : seedMetrics()
      if (!this.selectedMetricId || !this.metrics.some((item) => item.id === this.selectedMetricId)) {
        this.selectedMetricId = this.metrics[0]?.id || null
      }
      this.persistMetrics()
    },

    persistMetrics() {
      if (typeof window === 'undefined') {
        return
      }
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(this.metrics))
    },

    selectMetric(metricId) {
      this.selectedMetricId = metricId
    },

    async createMetricFromDraft(draft) {
      const metric = {
        id: createLocalMetricId(),
        backendId: null,
        syncState: 'local',
        status: 1,
        ...draft,
        defaultSourceConfig: draft.defaultSourceConfig || buildDefaultSourceConfig(draft.dimensionOptions, draft.nameZh || draft.name),
        dimensionOptions: Array.isArray(draft.dimensionOptions) ? draft.dimensionOptions : [],
        tableIds: Array.isArray(draft.tableIds) ? draft.tableIds : [],
        fieldIds: Array.isArray(draft.fieldIds) ? draft.fieldIds : [],
        parentIds: Array.isArray(draft.parentIds) ? draft.parentIds : []
      }

      try {
        const response = await createMetric(toBackendMetricPayload(metric))
        const backendId = resolveBackendId(response)
        if (backendId) {
          metric.backendId = backendId
          metric.syncState = 'synced'
        }
      } catch (error) {
        console.warn('Create metric fallback to local mode:', error)
        ElMessage.warning(error.message || '后端创建失败，已切换为本地工作台模式')
      }

      this.metrics.unshift(metric)
      this.selectedMetricId = metric.id
      this.persistMetrics()
      return metric
    },

    async updateMetricFromDraft(metricId, draft) {
      const index = this.metrics.findIndex((item) => item.id === metricId)
      if (index < 0) {
        throw new Error('目标指标不存在')
      }

      const previousMetric = this.metrics[index]
      const nextMetric = {
        ...previousMetric,
        ...draft,
        tableIds: Array.isArray(draft.tableIds) ? draft.tableIds : [],
        fieldIds: Array.isArray(draft.fieldIds) ? draft.fieldIds : [],
        parentIds: Array.isArray(draft.parentIds) ? draft.parentIds : [],
        dimensionOptions: Array.isArray(draft.dimensionOptions) ? draft.dimensionOptions : [],
        defaultSourceConfig: draft.defaultSourceConfig || previousMetric.defaultSourceConfig
      }

      try {
        if (previousMetric.backendId) {
          await updateMetric(previousMetric.backendId, toBackendMetricPayload(nextMetric))
          nextMetric.syncState = 'synced'
        } else {
          const response = await createMetric(toBackendMetricPayload(nextMetric))
          const backendId = resolveBackendId(response)
          if (backendId) {
            nextMetric.backendId = backendId
            nextMetric.syncState = 'synced'
          }
        }
      } catch (error) {
        console.warn('Update metric fallback to local mode:', error)
        nextMetric.syncState = 'local'
        ElMessage.warning(error.message || '后端更新失败，当前修改已保存在本地工作台')
      }

      this.metrics.splice(index, 1, nextMetric)
      this.persistMetrics()
      return nextMetric
    },

    removeMetric(metricId) {
      this.metrics = this.metrics.filter((item) => item.id !== metricId)
      if (this.selectedMetricId === metricId) {
        this.selectedMetricId = this.metrics[0]?.id || null
      }
      this.persistMetrics()
    },

    updateMetricSourceConfig(metricId, sourceConfig) {
      const targetMetric = this.metrics.find((item) => item.id === metricId)
      if (!targetMetric) {
        return
      }
      targetMetric.defaultSourceConfig = sourceConfig
      this.persistMetrics()
    },

    async runMetricQuery(metric, analysisConfig) {
      const selectedDimensions = buildSelectedDimensions(metric, analysisConfig.dimensionFieldIds)
      const drillFilterConfig = buildDrillFilterConfig(analysisConfig.drillPath)

      if (metric.backendId) {
        try {
          const backendResult = await executeMetric({
            metricId: metric.backendId,
            dimensionFieldIds: metric.type === 'SQL_METRICS' ? [] : analysisConfig.dimensionFieldIds,
            filterConfig: metric.type === 'SQL_METRICS' ? null : drillFilterConfig,
            dateCondition: null
          })
          return {
            source: 'backend',
            result: normalizeQueryResult(backendResult)
          }
        } catch (error) {
          console.warn('Execute metric fallback to local mock:', error)
          ElMessage.warning(error.message || '后端查询失败，已切换为本地预览数据')
        }
      }

      const rows = metric.type === 'SQL_METRICS'
        ? [
            { region: 'North', metric_value: 1280 },
            { region: 'East', metric_value: 960 }
          ]
        : buildMockRows(metric, selectedDimensions, analysisConfig.drillPath)

      return {
        source: 'mock',
        result: {
          columns: buildMockColumns(rows),
          rows,
          rowCount: rows.length
        }
      }
    }
  }
})

export { buildDefaultSourceConfig }
