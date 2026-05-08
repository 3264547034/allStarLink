<template>
  <section class="dashboard-page">
    <header class="page-header">
      <h2>数据看板</h2>
      <div class="header-actions">
        <el-button :loading="refreshingAll" @click="handleRefreshAll">全部刷新</el-button>
      </div>
    </header>

    <section class="dashboard-shell">
      <aside class="palette-panel">
        <div class="palette-head">
          <h3>指标卡库</h3>
          <el-tag type="info">{{ filteredCards.length }}</el-tag>
        </div>

        <div class="palette-toolbar">
          <el-input v-model="keyword" placeholder="搜索指标卡" clearable />
        </div>

        <div v-loading="libraryLoading" class="palette-list">
          <button
            v-for="card in filteredCards"
            :key="card.id"
            type="button"
            class="palette-item"
            draggable="true"
            @dragstart="handleDragStart($event, card)"
            @click="handleAddByClick(card)"
          >
            <div class="palette-title-row">
              <strong>{{ card.nameZh || card.name }}</strong>
              <el-tag size="small" :type="renderTypeTag(card.sourceConfig)">{{ renderTypeLabel(card.sourceConfig) }}</el-tag>
            </div>
          </button>

          <el-empty v-if="!libraryLoading && filteredCards.length === 0" description="没有可用指标卡" />
        </div>
      </aside>

      <metric-dashboard-canvas
        class="dashboard-main"
        :widgets="dashboardStore.widgets"
        :columns="GRID_COLUMNS"
        @drop-card="handleDropCard"
        @layout-change="dashboardStore.updateWidgetLayout"
        @remove-widget="dashboardStore.removeWidget"
        @refresh-widget="dashboardStore.refreshWidget"
      />
    </section>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import MetricDashboardCanvas from '@/components/metric/MetricDashboardCanvas.vue'
import { listMetricCards } from '@/api/metricApi'
import { useMetricDashboardStore, GRID_COLUMNS } from '@/stores/metricDashboardStore'
import { parseSourceConfig } from '@/utils/metricSourceConfig'

const dashboardStore = useMetricDashboardStore()

const libraryLoading = ref(false)
const refreshingAll = ref(false)
const keyword = ref('')
const cardLibrary = ref([])

const filteredCards = computed(() => {
  const searchValue = keyword.value.trim().toLowerCase()
  if (!searchValue) {
    return cardLibrary.value
  }

  return cardLibrary.value.filter((card) => {
    return [card.nameZh, card.name, card.description].some((value) => String(value || '').toLowerCase().includes(searchValue))
  })
})

const renderTypeLabel = (sourceConfig) => {
  const renderType = parseSourceConfig(sourceConfig).renderType
  return {
    pivot: '表格',
    line: '折线',
    bar: '柱状',
    pie: '饼图',
    metric: '指标卡'
  }[renderType] || '卡片'
}

const renderTypeTag = (sourceConfig) => {
  const renderType = parseSourceConfig(sourceConfig).renderType
  return {
    pivot: 'info',
    line: 'success',
    bar: 'warning',
    pie: 'danger',
    metric: 'primary'
  }[renderType] || 'info'
}

const fetchCardLibrary = async () => {
  try {
    libraryLoading.value = true
    const response = await listMetricCards({
      pageNo: 1,
      pageSize: 500,
      status: 1
    })
    cardLibrary.value = response.records || []
  } finally {
    libraryLoading.value = false
  }
}

const resolveCardById = (metricCardId) => {
  return cardLibrary.value.find((item) => Number(item.id) === Number(metricCardId))
}

const handleAddCard = async (card, placement = {}) => {
  if (!card?.id) {
    ElMessage.warning('未找到要添加的指标卡')
    return
  }
  await dashboardStore.addWidgetFromCard(card, placement)
  ElMessage.success(`已添加指标卡：${card.nameZh || card.name}`)
}

const handleDropCard = async ({ metricCardId, x }) => {
  const card = resolveCardById(metricCardId)
  await handleAddCard(card, { x })
}

const handleAddByClick = async (card) => {
  await handleAddCard(card)
}

const handleDragStart = (event, card) => {
  event.dataTransfer.effectAllowed = 'copy'
  event.dataTransfer.setData('application/x-metric-card', String(card.id))
}

const handleRefreshAll = async () => {
  if (!dashboardStore.widgets.length) {
    return
  }
  try {
    refreshingAll.value = true
    await Promise.all(dashboardStore.widgets.map((widget) => dashboardStore.refreshWidget(widget.id, { silentError: true })))
    ElMessage.success('看板卡片已全部刷新')
  } finally {
    refreshingAll.value = false
  }
}

onMounted(async () => {
  await Promise.all([
    fetchCardLibrary(),
    dashboardStore.loadDashboard()
  ])
})
</script>

<style scoped>
.dashboard-page {
  display: grid;
  gap: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.page-header h2,
.palette-head h3 {
  margin: 0;
}

.dashboard-shell {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.palette-panel {
  display: grid;
  gap: 16px;
  padding: 20px;
  border-radius: 24px;
  background: rgba(15, 23, 42, 0.9);
  border: 1px solid rgba(148, 163, 184, 0.16);
  box-shadow: var(--shadow-md);
  position: sticky;
  top: 16px;
  max-height: calc(100vh - 180px);
}

.palette-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.palette-list {
  display: grid;
  gap: 12px;
  align-content: start;
  overflow: auto;
  min-height: 0;
  padding-right: 4px;
}

.palette-item {
  display: grid;
  gap: 10px;
  padding: 16px;
  border: 1px solid rgba(96, 165, 250, 0.16);
  border-radius: 18px;
  background:
    linear-gradient(180deg, rgba(30, 41, 59, 0.76) 0%, rgba(15, 23, 42, 0.92) 100%);
  color: #e2e8f0;
  text-align: left;
  cursor: grab;
  transition: transform var(--duration-normal), border-color var(--duration-normal), box-shadow var(--duration-normal);
}

.palette-item:hover {
  transform: translateY(-2px);
  border-color: rgba(96, 165, 250, 0.4);
  box-shadow: var(--shadow-md);
}

.palette-title-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.palette-title-row strong {
  color: #f8fafc;
}

.dashboard-main {
  min-width: 0;
}

@media (max-width: 1200px) {
  .dashboard-shell {
    grid-template-columns: 1fr;
  }

  .palette-panel {
    position: static;
    max-height: none;
  }
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
