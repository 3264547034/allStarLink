import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { executeMetricCard, getMetricCardDetail, getMetricDetail, listMetricCards } from '@/api/metricApi'
import { parseSourceConfig } from '@/utils/metricSourceConfig'
import {
  listDashboards,
  createDashboard,
  updateDashboard,
  deleteDashboard,
  getDashboardDetail,
  getDefaultDashboard
} from '@/api/dashboardApi'

const GRID_COLUMNS = 12

const createWidgetId = () => `dashboard_widget_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`

const resolveWidgetSize = (sourceConfig) => {
  const renderType = sourceConfig?.renderType || 'pivot'
  if (renderType === 'pie') return { w: 1, h: 1, minW: 1, minH: 1 }
  if (renderType === 'line' || renderType === 'bar') return { w: 1, h: 1, minW: 1, minH: 1 }
  if (renderType === 'metric') return { w: 1, h: 1, minW: 1, minH: 1 }
  return { w: 1, h: 1, minW: 1, minH: 1 }
}

const buildResultBundle = (response) => ({
  source: 'backend',
  result: {
    columns: response?.columns || [],
    rows: response?.rows || [],
    rowCount: response?.rowCount ?? (response?.rows || []).length
  }
})

const normalizeWidget = (item, cardDetail) => {
  const sourceConfig = parseSourceConfig(cardDetail?.sourceConfig || null)
  const size = resolveWidgetSize(sourceConfig)
  return {
    id: createWidgetId(),
    metricCardId: Number(item.cardId),
    x: Number.isFinite(Number(item.x)) ? Number(item.x) : 0,
    y: Number.isFinite(Number(item.y)) ? Number(item.y) : 0,
    w: Number.isFinite(Number(item.w)) ? Number(item.w) : size.w,
    h: Number.isFinite(Number(item.h)) ? Number(item.h) : size.h,
    minW: size.minW,
    minH: size.minH,
    title: item.title || cardDetail?.nameZh || cardDetail?.name || `#${item.cardId}`,
    rgb: item.rgb || '#87CEEB',
    sourceConfig,
    cardDetail,
    metricDetail: null,
    runtime: { loading: false, error: '', resultBundle: null }
  }
}

const nextAvailablePosition = (widgets, preferredX = 0) => {
  if (!Array.isArray(widgets) || widgets.length === 0) return { x: preferredX, y: 0 }
  const maxBottom = widgets.reduce((max, w) => Math.max(max, Number(w.y || 0) + Number(w.h || 0)), 0)
  return { x: Math.max(0, Math.min(GRID_COLUMNS - 2, preferredX)), y: maxBottom }
}

export const useMetricDashboardStore = defineStore('metricDashboard', {
  state: () => ({
    // 看板列表
    dashboardList: [],
    currentDashboardId: null,
    // 当前看板基本信息
    currentDashboard: null,
    // 指标卡库
    cardLibrary: [],
    cardLibraryLoading: false,
    // widgets（与看板中的 cardList 对应）
    widgets: [],
    // 初始化状态
    initialized: false,
    // 布局变更标记（未保存时为 true）
    layoutDirty: false
  }),

  getters: {
    hasWidgets: (state) => state.widgets.length > 0,
    isDefault: (state) => state.currentDashboard?.defaultFlag === 1,
    currentDashboardTitle: (state) => state.currentDashboard?.title || '未命名看板'
  },

  actions: {
    // =====================
    // 看板管理
    // =====================
    async fetchDashboardList() {
      const res = await listDashboards({ pageNo: 1, pageSize: 200 })
      this.dashboardList = res.records || []
      return this.dashboardList
    },

    async loadDefaultDashboard() {
      try {
        const res = await getDefaultDashboard()
        if (res) {
          this.currentDashboard = res
          this.currentDashboardId = res.id
          this.widgets = await this.buildWidgetsFromConf(res.dashbordConf)
        } else {
          this.currentDashboard = null
          this.currentDashboardId = null
          this.widgets = []
        }
      } finally {
        this.initialized = true
        if (this.widgets.length > 0) {
          await this.refreshAllWidgets()
        }
      }
    },

    async switchDashboard(dashboardId) {
      if (this.layoutDirty) {
        ElMessage.warning('请先保存当前布局')
        return false
      }
      try {
        const detail = await getDefaultDashboard().catch(() => null)
        // 如果是 ID 直接查询详情
        const res = dashboardId
          ? await getDashboardDetail(dashboardId)
          : detail
        if (res) {
          this.currentDashboard = res
          this.currentDashboardId = res.id
          this.widgets = await this.buildWidgetsFromConf(res.dashbordConf)
          this.layoutDirty = false
          if (this.widgets.length > 0) {
            await this.refreshAllWidgets()
          }
          return true
        }
        return false
      } finally {
        this.initialized = true
      }
    },

    async createNewDashboard(title, options = {}) {
      const res = await createDashboard({
        title: title.trim(),
        description: options.description || '',
        defaultFlag: options.defaultFlag || 0,
        dashbordConf: '[]'
      })
      const newDashboard = {
        id: res,
        title: title.trim(),
        description: options.description || '',
        defaultFlag: options.defaultFlag || 0,
        dashbordConf: []
      }
      this.dashboardList.unshift(newDashboard)
      await this.switchDashboard(res)
      return newDashboard
    },

    async saveCurrentDashboard() {
      if (!this.currentDashboardId) return
      const conf = JSON.stringify(this.widgets.map(w => ({
        cardId: w.metricCardId,
        x: w.x,
        y: w.y,
        w: w.w,
        h: w.h,
        title: w.title,
        rgb: w.rgb
      })))
      await updateDashboard(this.currentDashboardId, {
        title: this.currentDashboard?.title || '',
        defaultFlag: this.currentDashboard?.defaultFlag || 0,
        dashbordConf: conf
      })
      this.layoutDirty = false
      const idx = this.dashboardList.findIndex(d => d.id === this.currentDashboardId)
      if (idx !== -1) {
        this.dashboardList[idx].title = this.currentDashboard?.title || ''
        this.dashboardList[idx].dashbordConf = conf
      }
    },

    async deleteDashboardById(id) {
      await deleteDashboard(id)
      this.dashboardList = this.dashboardList.filter(d => d.id !== id)
      if (this.currentDashboardId === id) {
        await this.loadDefaultDashboard()
      }
    },

    async toggleDefault(id) {
      const dashboard = this.dashboardList.find(d => d.id === id)
      if (!dashboard) return
      // 构建最新配置：当前看板用内存 widgets，非当前看板用数据库中已有的配置
      let conf
      if (this.currentDashboardId === id && this.widgets.length > 0) {
        conf = JSON.stringify(this.widgets.map(w => ({
          cardId: w.metricCardId,
          x: w.x,
          y: w.y,
          w: w.w,
          h: w.h,
          title: w.title,
          rgb: w.rgb
        })))
      } else {
        conf = dashboard.dashbordConf
        if (!conf || Array.isArray(conf)) {
          conf = '[]'
        }
      }
      await updateDashboard(id, {
        title: dashboard.title,
        description: dashboard.description || '',
        defaultFlag: 1,
        dashbordConf: conf
      })
      // 同步本地状态
      this.dashboardList.forEach(d => {
        d.defaultFlag = d.id === id ? 1 : 0
      })
      if (this.currentDashboard) {
        this.currentDashboard.defaultFlag = id === this.currentDashboardId ? 1 : 0
      }
      if (this.currentDashboardId === id) {
        this.layoutDirty = false
      }
    },

    async updateDashboardTitle(id, title) {
      const dashboard = this.dashboardList.find(d => d.id === id)
      if (!dashboard) return
      await updateDashboard(id, {
        title: title.trim(),
        description: dashboard.description || '',
        defaultFlag: dashboard.defaultFlag || 0,
        dashbordConf: dashboard.dashbordConf || '[]'
      })
      dashboard.title = title.trim()
      if (this.currentDashboard?.id === id) {
        this.currentDashboard.title = title.trim()
      }
    },

    // =====================
    // 指标卡库
    // =====================
    async fetchCardLibrary() {
      this.cardLibraryLoading = true
      try {
        const res = await listMetricCards({ pageNo: 1, pageSize: 500, status: 1 })
        this.cardLibrary = res.records || []
      } finally {
        this.cardLibraryLoading = false
      }
    },

    // =====================
    // Widget 操作
    // =====================
    async buildWidgetsFromConf(conf) {
      if (!Array.isArray(conf) || conf.length === 0) return []
      // 批量加载所有需要的卡片详情
      const cardIds = [...new Set(conf.map(item => item.cardId))]
      const cardDetails = await Promise.all(
        cardIds.map(id => getMetricCardDetail(id).catch(() => null))
      )
      const cardMap = new Map(cardIds.map((id, i) => [String(id), cardDetails[i]]))

      return conf.map(item => {
        const cardDetail = cardMap.get(String(item.cardId)) || null
        return normalizeWidget(item, cardDetail)
      })
    },

    async addWidgetFromCard(card, placement = {}) {
      const sourceConfig = parseSourceConfig(card?.sourceConfig)
      const size = resolveWidgetSize(sourceConfig)
      const position = nextAvailablePosition(this.widgets, placement.x ?? 0)
      const widget = {
        id: createWidgetId(),
        metricCardId: Number(card.id),
        x: placement.x ?? position.x,
        y: placement.y ?? position.y,
        w: size.w,
        h: size.h,
        minW: size.minW,
        minH: size.minH,
        title: card?.nameZh || card?.name || `#${card?.id || ''}`,
        rgb: '#87CEEB',
        sourceConfig,
        cardDetail: card,
        metricDetail: null,
        runtime: { loading: false, error: '', resultBundle: null }
      }
      this.widgets.push(widget)
      this.layoutDirty = true
      await this.refreshWidget(widget.id)
      return widget
    },

    updateWidgetLayout(layoutItems = []) {
      const nextById = new Map(layoutItems.map(item => [String(item.i), item]))
      let changed = false
      const nextWidgets = this.widgets.map(widget => {
        const next = nextById.get(String(widget.id))
        if (!next) return widget
        const x = Number(next.x)
        const y = Number(next.y)
        const w = Number(next.w)
        const h = Number(next.h)
        if (widget.x !== x || widget.y !== y || widget.w !== w || widget.h !== h) {
          changed = true
          return { ...widget, x, y, w, h }
        }
        return widget
      })
      if (changed) {
        this.widgets = nextWidgets
        this.layoutDirty = true
      }
    },

    updateWidgetTitle(widgetId, title) {
      const widget = this.widgets.find(w => w.id === widgetId)
      if (widget) {
        widget.title = title
        this.layoutDirty = true
      }
    },

    updateWidgetColor(widgetId, rgb) {
      const widget = this.widgets.find(w => w.id === widgetId)
      if (widget && widget.rgb !== rgb) {
        widget.rgb = rgb
        this.layoutDirty = true
      }
    },

    removeWidget(widgetId) {
      this.widgets = this.widgets.filter(w => w.id !== widgetId)
      this.layoutDirty = true
    },

    async refreshWidget(widgetId, options = {}) {
      const widget = this.widgets.find(w => w.id === widgetId)
      if (!widget) return
      // 已有数据且非 force 刷新时跳过，避免重复请求
      if (widget.runtime.resultBundle && !options.force) return
      try {
        widget.runtime.loading = true
        widget.runtime.error = ''
        const cardDetail = await getMetricCardDetail(widget.metricCardId)
        const metricDetail = cardDetail?.metricId ? await getMetricDetail(cardDetail.metricId) : null
        const sourceConfig = parseSourceConfig(cardDetail?.sourceConfig)
        const result = await executeMetricCard({
          metricCardId: widget.metricCardId,
          sorts: Array.isArray(sourceConfig.sorts) && sourceConfig.sorts.length > 0
            ? sourceConfig.sorts
            : undefined,
          limit: sourceConfig.limit > 0 ? sourceConfig.limit : undefined
        })
        widget.cardDetail = cardDetail
        widget.metricDetail = metricDetail
        widget.sourceConfig = sourceConfig
        widget.runtime.resultBundle = buildResultBundle(result)
      } catch (error) {
        widget.runtime.error = error?.message || '指标卡数据刷新失败'
        if (!options.silentError) ElMessage.warning(widget.runtime.error)
      } finally {
        widget.runtime.loading = false
      }
    },

    async refreshAllWidgets(options = {}) {
      await Promise.all(this.widgets.map(w => this.refreshWidget(w.id, { silentError: true, ...options })))
    }
  }
})

export { GRID_COLUMNS }
