<template>
  <section class="dashboard-page">
    <!-- 页面头部 -->
    <header class="page-header">
      <div class="header-left">
        <h2 class="page-title">
          <span
            v-if="!editingTitle"
            class="title-text"
            :title="store.currentDashboardTitle"
            @dblclick="startEditTitle"
          >{{ store.currentDashboardTitle }}</span>
          <el-input
            v-else
            ref="titleInputRef"
            v-model="editTitleValue"
            size="default"
            class="title-editor"
            maxlength="100"
            @blur="commitTitle"
            @keydown.enter="commitTitle"
            @keydown.escape="cancelEditTitle"
          />
        </h2>
        <el-tag v-if="store.isDefault" type="warning" size="small" effect="plain">默认</el-tag>
      </div>
      <div class="header-actions">
        <el-tag v-if="store.layoutDirty" type="warning" size="small" effect="plain">
          <el-icon><WarningFilled /></el-icon>
          未保存
        </el-tag>
        <el-button :loading="refreshingAll" @click="handleRefreshAll">刷新数据</el-button>
        <el-button type="primary" :loading="savingLayout" @click="handleSaveLayout">保存布局</el-button>
        <el-button @click="openDashboardDrawer">
          <el-icon><Edit /></el-icon>
          编辑看板
        </el-button>
      </div>
    </header>

    <!-- 看板画布 -->
    <metric-dashboard-canvas
      class="dashboard-main"
      :widgets="store.widgets"
      :columns="GRID_COLUMNS"
      @drop-card="handleDropCard"
      @layout-change="store.updateWidgetLayout"
      @remove-widget="handleRemoveWidget"
      @refresh-widget="(id) => store.refreshWidget(id, { force: true })"
      @title-change="store.updateWidgetTitle"
      @color-change="store.updateWidgetColor"
    />

    <!-- 左侧编辑抽屉 -->
    <metric-dashboard-edit-drawer :visible="drawerVisible" @update:visible="drawerVisible = $event" />
  </section>
</template>

<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { Edit, WarningFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import MetricDashboardCanvas from '@/components/metric/MetricDashboardCanvas.vue'
import MetricDashboardEditDrawer from '@/components/metric/MetricDashboardEditDrawer.vue'
import { useMetricDashboardStore, GRID_COLUMNS } from '@/stores/metricDashboardStore'

const store = useMetricDashboardStore()

const refreshingAll = ref(false)
const savingLayout = ref(false)
const drawerVisible = ref(false)
const editingTitle = ref(false)
const editTitleValue = ref('')
const titleInputRef = ref(null)

const startEditTitle = async () => {
  editTitleValue.value = store.currentDashboardTitle === '未命名看板' ? '' : store.currentDashboardTitle
  editingTitle.value = true
  await nextTick()
  titleInputRef.value?.focus()
  titleInputRef.value?.select()
}

const commitTitle = async () => {
  const trimmed = editTitleValue.value.trim()
  if (trimmed && store.currentDashboardId) {
    await store.updateDashboardTitle(store.currentDashboardId, trimmed)
  }
  editingTitle.value = false
}

const cancelEditTitle = () => {
  editingTitle.value = false
}

const handleDropCard = async ({ metricCardId, x }) => {
  const card = store.cardLibrary.find(item => Number(item.id) === Number(metricCardId))
  if (!card) return
  await store.addWidgetFromCard(card, { x })
}

const handleRemoveWidget = async (widgetId) => {
  try {
    await ElMessageBox.confirm('确定要移除该卡片吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    store.removeWidget(widgetId)
  } catch {
    // 取消操作，不执行删除
  }
}

const handleSaveLayout = async () => {
  if (!store.currentDashboardId) {
    ElMessage.warning('当前没有已保存的看板，请先新建看板')
    return
  }
  try {
    savingLayout.value = true
    await store.saveCurrentDashboard()
    ElMessage.success('布局已保存')
  } finally {
    savingLayout.value = false
  }
}

const openDashboardDrawer = () => {
  drawerVisible.value = false
  nextTick(() => {
    drawerVisible.value = true
  })
}

const handleRefreshAll = async () => {
  if (!store.widgets.length) return
  try {
    refreshingAll.value = true
    await store.refreshAllWidgets()
    ElMessage.success('看板卡片已全部刷新')
  } finally {
    refreshingAll.value = false
  }
}

onMounted(async () => {
  await Promise.all([
    store.fetchCardLibrary(),
    store.fetchDashboardList(),
    store.loadDefaultDashboard()
  ])
})
</script>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 0 0 24px;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 24px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
}

.title-text {
  cursor: text;
  max-width: 360px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: inline-block;
  vertical-align: middle;
}

.title-editor {
  width: 320px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.dashboard-main {
  background: #ffffff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}
</style>
