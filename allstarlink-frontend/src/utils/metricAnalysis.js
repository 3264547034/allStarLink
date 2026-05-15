export const METRIC_TYPE_LABELS = {
  ATOMIC_METRICS: '原子指标',
  DERIVED_METRICS: '派生指标',
  COMPOSITE_METRICS: '复合指标',
  SQL_METRICS: '自定义 SQL'
}

export const DATE_TYPE_OPTIONS = [
  { label: '今天', value: 'TODAY' },
  { label: '近 7 天', value: 'LAST_7DAYS' },
  { label: '上月', value: 'LAST_MONTH' },
  { label: '去年', value: 'LAST_YEAR' },
  { label: '自定义', value: 'CUSTOM' }
]

export const FILTER_OPERATOR_OPTIONS = {
  STRING: [
    { label: '等于', value: 'EQ' },
    { label: '不等于', value: 'NE' },
    { label: '包含', value: 'LIKE' },
    { label: '属于', value: 'IN' },
    { label: '不属于', value: 'NOT_IN' },
    { label: '为空', value: 'IS_NULL' },
    { label: '不为空', value: 'IS_NOT_NULL' }
  ],
  NUMBER: [
    { label: '等于', value: 'EQ' },
    { label: '大于', value: 'GT' },
    { label: '大于等于', value: 'GE' },
    { label: '小于', value: 'LT' },
    { label: '小于等于', value: 'LE' },
    { label: '区间', value: 'BETWEEN' },
    { label: '属于', value: 'IN' },
    { label: '为空', value: 'IS_NULL' },
    { label: '不为空', value: 'IS_NOT_NULL' }
  ],
  DATETIME: [
    { label: '等于', value: 'EQ' },
    { label: '大于等于', value: 'GE' },
    { label: '小于等于', value: 'LE' },
    { label: '区间', value: 'BETWEEN' },
    { label: '为空', value: 'IS_NULL' },
    { label: '不为空', value: 'IS_NOT_NULL' }
  ],
  BOOLEAN: [
    { label: '等于', value: 'EQ' },
    { label: '不等于', value: 'NE' },
    { label: '为空', value: 'IS_NULL' }
  ]
}

export const BOOLEAN_VALUE_OPTIONS = [
  { label: '是', value: '1' },
  { label: '否', value: '0' }
]

export const createEmptyFilter = () => ({
  fieldId: null,
  fieldName: '',
  fieldNameZh: '',
  opt: 'EQ',
  value: [''],
  dataType: 'STRING'
})

export const createEmptyDateCondition = () => ({
  fieldId: null,
  fieldName: '',
  fieldNameZh: '',
  dateType: 'TODAY',
  startTime: '',
  endTime: ''
})

export const normalizeFieldOption = (item) => ({
  id: item.id,
  fieldId: item.id,
  label: item.nameZh || item.columnComment || item.name,
  name: item.name,
  nameZh: item.nameZh || item.columnComment || item.name,
  dataType: item.metricDataType || 'STRING',
  tableId: item.tableId
})

export const cloneFilterConfig = (filterConfig) => ({
  filter: Array.isArray(filterConfig?.filter)
    ? filterConfig.filter.map((item) => ({
        fieldId: item.fieldId ?? null,
        fieldName: item.fieldName || '',
        fieldNameZh: item.fieldNameZh || '',
        opt: item.opt || 'EQ',
        value: Array.isArray(item.value) ? [...item.value] : [''],
        dataType: item.dataType || 'STRING'
      }))
    : []
})

export const buildFilterPayload = (filters) => {
  const normalizedFilters = (filters || [])
    .filter((item) => item.fieldId && item.opt)
    .map((item) => ({
      fieldId: item.fieldId,
      fieldName: item.fieldName,
      fieldNameZh: item.fieldNameZh,
      opt: item.opt,
      value: normalizeFilterValues(item),
      dataType: item.dataType
    }))
    .filter((item) => item.opt === 'IS_NULL' || item.opt === 'IS_NOT_NULL' || item.value.length > 0)

  return normalizedFilters.length > 0 ? { filter: normalizedFilters } : null
}

export const normalizeDateCondition = (dateCondition) => {
  if (!dateCondition?.fieldId || !dateCondition?.dateType) {
    return null
  }

  return {
    fieldId: dateCondition.fieldId,
    fieldName: dateCondition.fieldName,
    fieldNameZh: dateCondition.fieldNameZh,
    dateType: dateCondition.dateType,
    startTime: dateCondition.dateType === 'CUSTOM' ? (dateCondition.startTime || '') : '',
    endTime: dateCondition.dateType === 'CUSTOM' ? (dateCondition.endTime || '') : ''
  }
}

export const buildDimensionConf = (selectedFields) => {
  return {
    dimension: (selectedFields || []).map((item) => ({
      fieldId: item.fieldId,
      fieldName: item.name,
      fieldNameZh: item.nameZh,
      dataType: item.dataType
    }))
  }
}

export const buildFieldLookupMap = (fieldOptions) => {
  return new Map((fieldOptions || []).map((item) => [item.fieldId, item]))
}

export const resolveOperatorsByDataType = (dataType) => FILTER_OPERATOR_OPTIONS[dataType] || FILTER_OPERATOR_OPTIONS.STRING

export const isEmptyMetricResult = (result) => !Array.isArray(result?.rows) || result.rows.length === 0

export const formatMetricValue = (value) => {
  if (value == null || value === '') {
    return '-'
  }

  const numberValue = Number(value)
  return Number.isNaN(numberValue) ? String(value) : numberValue.toLocaleString('zh-CN')
}

/**
 * 格式化数值型时间维度值（YYYYMMDDHH → YYYY-MM-DD HH:00）。
 * 仅对 10 位数字且符合日期范围的值进行转换。
 */
export const formatDtValue = (value) => {
  if (value == null || value === '') {
    return '-'
  }
  const str = String(value)
  if (/^\d{10}$/.test(str)) {
    const year = str.slice(0, 4)
    const month = str.slice(4, 6)
    const day = str.slice(6, 8)
    const hour = str.slice(8, 10)
    if (year >= '2000' && year <= '2100' && month >= '01' && month <= '12' && day >= '01' && day <= '31' && hour >= '00' && hour <= '23') {
      return `${year}-${month}-${day} ${hour}:00`
    }
  }
  return String(value)
}

export const buildPivotData = (rows, rowField, columnField, valueField = 'metric_value') => {
  if (!rowField) {
    return {
      columns: [{ prop: valueField, label: '指标值' }],
      rows
    }
  }

  if (!columnField) {
    return {
      columns: [
        { prop: rowField, label: rowField },
        { prop: valueField, label: '指标值' }
      ],
      rows
    }
  }

  const columnKeys = [...new Set(rows.map((item) => item[columnField]))]
  const rowMap = new Map()

  rows.forEach((item) => {
    const rowKey = item[rowField]
    if (!rowMap.has(rowKey)) {
      rowMap.set(rowKey, { [rowField]: rowKey })
    }

    rowMap.get(rowKey)[item[columnField]] = item[valueField]
  })

  return {
    columns: [
      { prop: rowField, label: rowField },
      ...columnKeys.map((item) => ({
        prop: String(item),
        label: String(item)
      }))
    ],
    rows: [...rowMap.values()]
  }
}

const normalizeFilterValues = (item) => {
  if (item.opt === 'IS_NULL' || item.opt === 'IS_NOT_NULL') {
    return []
  }

  return (item.value || [])
    .map((value) => String(value ?? '').trim())
    .filter((value) => value !== '')
}
