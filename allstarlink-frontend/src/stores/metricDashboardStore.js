import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { executeMetricCard, getMetricCardDetail, getMetricDetail } from '@/api/metricApi'
import { parseSourceConfig } from '@/utils/metricSourceConfig'

const STORAGE_KEY = 'metric-dashboard:v1'
const GRID_COLUMNS = 12

const safeJsonParse = (value, fallbackValue) => {
  try {
    return JSON.parse(value)
  } catch (error) {
    return fallbackValue
  }
}

const createWidgetId = () => `dashboard_widget_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`

const resolveWidgetSize = (sourceConfig) => {
  const renderType = sourceConfig?.renderType || 'pivot'

  if (renderType === 'pie') {
    return { w: 4, h: 4, minW: 3, minH: 3 }
  }

  if (renderType === 'line' || renderType === 'bar') {
    return { w: 6, h: 4, minW: 4, minH: 3 }
  }

  if (renderType === 'metric') {
    return { w: 3, h: 2, minW: 2, minH: 2 }
  }

  return { w: 6, h: 5, minW: 4, minH: 3 }
}

const serializeWidget = (widget) => ({
  id: widget.id,
  metricCardId: widget.metricCardId,
  x: widget.x,
  y: widget.y,
  w: widget.w,
  h: widget.h,
  minW: widget.minW,
  minH: widget.minH
})

const normalizeWidget = (item) => ({
  id: item.id || createWidgetId(),
  metricCardId: Number(item.metricCardId),
  x: Number.isFinite(Number(item.x)) ? Number(item.x) : 0,
  y: Number.isFinite(Number(item.y)) ? Number(item.y) : 0,
  w: Number.isFinite(Number(item.w)) ? Number(item.w) : 6,
  h: Number.isFinite(Number(item.h)) ? Number(item.h) : 4,
  minW: Number.isFinite(Number(item.minW)) ? Number(item.minW) : 2,
  minH: Number.isFinite(Number(item.minH)) ? Number(item.minH) : 2,
  title: '',
  sourceConfig: parseSourceConfig(null),
  cardDetail: null,
  metricDetail: null,
  runtime: {
    loading: false,
    error: '',
    resultBundle: null
  }
})

const buildResultBundle = (response) => ({
  source: 'backend',
  result: {
    columns: response?.columns || [],
    rows: response?.rows || [],
    rowCount: response?.rowCount ?? (response?.rows || []).length
  }
})

const nextAvailablePosition = (widgets, preferredX = 0) => {
  if (!Array.isArray(widgets) || widgets.length === 0) {
    return { x: preferredX, y: 0 }
  }

  const maxBottom = widgets.reduce((maxValue, widget) => {
    return Math.max(maxValue, Number(widget.y || 0) + Number(widget.h || 0))
  }, 0)

  return {
    x: Math.max(0, Math.min(GRID_COLUMNS - 2, preferredX)),
    y: maxBottom
  }
}

export const useMetricDashboardStore = defineStore('metricDashboard', {
  state: () => ({
    widgets: [],
    initialized: false
  }),

  getters: {
    hasWidgets: (state) => state.widgets.length > 0
  },

  actions: {
    persistDashboard() {
      if (typeof window === 'undefined') {
        return
      }

      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(this.widgets.map(serializeWidget)))
    },

    async loadDashboard() {
      const cachedValue = typeof window !== 'undefined' ? window.localStorage.getItem(STORAGE_KEY) : null
      const restoredWidgets = cachedValue ? safeJsonParse(cachedValue, []) : []
      this.widgets = Array.isArray(restoredWidgets) ? restoredWidgets.map(normalizeWidget) : []
      this.initialized = true
      this.persistDashboard()

      await Promise.all(this.widgets.map((widget) => this.refreshWidget(widget.id, { silentError: true })))
    },

    async addWidgetFromCard(cardSummary, placement = {}) {
      const sourceConfig = parseSourceConfig(cardSummary?.sourceConfig)
      const size = resolveWidgetSize(sourceConfig)
      const position = nextAvailablePosition(this.widgets, placement.x ?? 0)
      const widget = normalizeWidget({
        id: createWidgetId(),
        metricCardId: cardSummary.id,
        x: placement.x ?? position.x,
        y: placement.y ?? position.y,
        w: size.w,
        h: size.h,
        minW: size.minW,
        minH: size.minH
      })

      widget.title = cardSummary?.nameZh || cardSummary?.name || `#${cardSummary?.id || ''}`
      widget.sourceConfig = sourceConfig

      this.widgets.push(widget)
      this.persistDashboard()

      await this.refreshWidget(widget.id)
      return widget
    },

    updateWidgetLayout(layoutItems = []) {
      const nextById = new Map(layoutItems.map((item) => [String(item.i), item]))
      this.widgets = this.widgets.map((widget) => {
        const nextLayout = nextById.get(String(widget.id))
        if (!nextLayout) {
          return widget
        }
        return {
          ...widget,
          x: Number(nextLayout.x),
          y: Number(nextLayout.y),
          w: Number(nextLayout.w),
          h: Number(nextLayout.h)
        }
      })
      this.persistDashboard()
    },

    removeWidget(widgetId) {
      this.widgets = this.widgets.filter((widget) => widget.id !== widgetId)
      this.persistDashboard()
    },

    async refreshWidget(widgetId, options = {}) {
      const widget = this.widgets.find((item) => item.id === widgetId)
      if (!widget) {
        return
      }

      try {
        widget.runtime.loading = true
        widget.runtime.error = ''

        const cardDetail = await getMetricCardDetail(widget.metricCardId)
        const metricDetail = cardDetail?.metricId ? await getMetricDetail(cardDetail.metricId) : null
        const sourceConfig = parseSourceConfig(cardDetail?.sourceConfig)
        const result = await executeMetricCard({
          metricCardId: widget.metricCardId
        })

        widget.cardDetail = cardDetail
        widget.metricDetail = metricDetail
        widget.title = cardDetail?.nameZh || cardDetail?.name || widget.title
        widget.sourceConfig = sourceConfig
        widget.runtime.resultBundle = buildResultBundle(result)

        const size = resolveWidgetSize(sourceConfig)
        widget.minW = size.minW
        widget.minH = size.minH
        widget.w = Math.max(widget.w, size.minW)
        widget.h = Math.max(widget.h, size.minH)
        this.persistDashboard()
      } catch (error) {
        widget.runtime.error = error?.message || '指标卡数据刷新失败'
        if (!options.silentError) {
          ElMessage.warning(widget.runtime.error)
        }
      } finally {
        widget.runtime.loading = false
      }
    }
  }
})

export { GRID_COLUMNS }
