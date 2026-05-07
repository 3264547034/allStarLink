const DEFAULT_SOURCE_CONFIG = {
  renderType: 'pivot',
  chartType: 'line',
  rowDimensionFieldIds: [],
  columnDimensionFieldIds: []
}

const normalizeChartType = (value) => {
  const normalizedValue = String(value || '').trim().toLowerCase()
  if (['line', 'bar', 'pie'].includes(normalizedValue)) {
    return normalizedValue
  }
  return DEFAULT_SOURCE_CONFIG.chartType
}

const normalizeRenderType = (renderType, chartType) => {
  const normalizedValue = String(renderType || '').trim().toLowerCase()

  if (['pivot', 'table'].includes(normalizedValue)) {
    return 'pivot'
  }

  if (['metric', 'card', 'indicator'].includes(normalizedValue)) {
    return 'metric'
  }

  if (['line', 'bar', 'pie'].includes(normalizedValue)) {
    return normalizedValue
  }

  if (normalizedValue === 'chart') {
    return chartType
  }

  if (!normalizedValue) {
    return chartType || DEFAULT_SOURCE_CONFIG.renderType
  }

  return DEFAULT_SOURCE_CONFIG.renderType
}

export const parseSourceConfig = (value) => {
  if (!value) {
    return { ...DEFAULT_SOURCE_CONFIG }
  }

  try {
    const parsedValue = typeof value === 'string' ? JSON.parse(value) : value
    const resolvedChartType = normalizeChartType(parsedValue?.chartType)
    const resolvedRenderType = normalizeRenderType(parsedValue?.renderType, resolvedChartType)
    return {
      ...DEFAULT_SOURCE_CONFIG,
      ...parsedValue,
      chartType: resolvedChartType,
      renderType: resolvedRenderType,
      rowDimensionFieldIds: Array.isArray(parsedValue?.rowDimensionFieldIds) ? parsedValue.rowDimensionFieldIds : [],
      columnDimensionFieldIds: Array.isArray(parsedValue?.columnDimensionFieldIds) ? parsedValue.columnDimensionFieldIds : []
    }
  } catch (error) {
    return { ...DEFAULT_SOURCE_CONFIG }
  }
}

export const stringifySourceConfig = (config) => JSON.stringify({
  ...DEFAULT_SOURCE_CONFIG,
  ...config,
  rowDimensionFieldIds: Array.isArray(config?.rowDimensionFieldIds) ? config.rowDimensionFieldIds : [],
  columnDimensionFieldIds: Array.isArray(config?.columnDimensionFieldIds) ? config.columnDimensionFieldIds : []
})

export const mergeDimensionFieldIds = (rowDimensionFieldIds = [], columnDimensionFieldIds = []) => {
  return [...new Set([...(rowDimensionFieldIds || []), ...(columnDimensionFieldIds || [])])]
}
