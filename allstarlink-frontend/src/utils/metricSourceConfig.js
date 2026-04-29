const DEFAULT_SOURCE_CONFIG = {
  renderType: 'pivot',
  chartType: 'line',
  rowDimensionFieldIds: [],
  columnDimensionFieldIds: []
}

export const parseSourceConfig = (value) => {
  if (!value) {
    return { ...DEFAULT_SOURCE_CONFIG }
  }

  try {
    const parsedValue = JSON.parse(value)
    return {
      ...DEFAULT_SOURCE_CONFIG,
      ...parsedValue,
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
