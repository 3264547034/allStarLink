<template>
  <div>
    <el-drawer
      :model-value="effectiveVisible"
      title="编辑看板"
      direction="ltr"
      size="380px"
      @close="handleClose"
    >
    <!-- 滑块切换按钮 -->
    <div class="tab-switcher">
      <button
        :class="['tab-btn', { active: activeTab === 'dashboard' }]"
        @click="activeTab = 'dashboard'"
      >
        看板列表
      </button>
      <span class="tab-divider" />
      <button
        :class="['tab-btn', { active: activeTab === 'cards' }]"
        @click="activeTab = 'cards'"
      >
        指标卡库
        <el-tag v-if="filteredCards.length > 0" size="small" type="info" class="tab-tag">
          {{ filteredCards.length }}
        </el-tag>
      </button>
    </div>

    <!-- 指标卡库面板 -->
    <div v-show="activeTab === 'cards'" class="panel-body">
      <div class="search-box">
        <el-input v-model="keyword" placeholder="搜索指标卡" clearable size="small" />
      </div>

      <div v-loading="store.cardLibraryLoading" class="card-list">
        <button
          v-for="card in filteredCards"
          :key="card.id"
          type="button"
          class="palette-item"
          :class="{ added: isCardOnCanvas(card.id) }"
          @click="handleAddCard(card)"
        >
          <div class="palette-title-row">
            <strong>{{ card.nameZh || card.name }}</strong>
            <el-tag size="small" :type="renderTypeTag(card.sourceConfig)">
              {{ renderTypeLabel(card.sourceConfig) }}
            </el-tag>
          </div>
          <div v-if="card.description" class="palette-desc">{{ card.description }}</div>
          <div v-if="isCardOnCanvas(card.id)" class="added-badge">已添加</div>
        </button>

        <el-empty v-if="!store.cardLibraryLoading && filteredCards.length === 0" description="无匹配指标卡" />
      </div>
    </div>

    <!-- 看板列表面板 -->
    <div v-show="activeTab === 'dashboard'" class="panel-body">
      <div class="list-toolbar">
        <el-input v-model="searchKeyword" placeholder="搜索看板" clearable size="small" />
        <el-button type="primary" size="small" @click="showCreateDialog = true">
          新建看板
        </el-button>
      </div>

      <div class="dashboard-list">
        <div
          v-for="item in filteredDashboards"
          :key="item.id"
          class="dashboard-item"
          :class="{ current: item.id === store.currentDashboardId }"
          @click="handleSwitchDashboard(item.id)"
        >
          <div class="item-main">
            <span class="item-title">{{ item.title }}</span>
            <div class="item-badges">
              <el-tag v-if="item.defaultFlag === 1" size="small" type="warning">默认</el-tag>
              <el-tag v-if="item.id === store.currentDashboardId" size="small" type="primary">当前</el-tag>
            </div>
          </div>
          <div class="item-actions" @click.stop>
            <el-tooltip content="设为默认" placement="top">
              <el-button
                :type="item.defaultFlag === 1 ? 'warning' : 'default'"
                text
                size="small"
                @click="handleToggleDefault(item.id)"
              >
                <el-icon>
                  <Star v-if="item.defaultFlag === 1" />
                  <StarFilled v-else />
                </el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="编辑标题" placement="top">
              <el-button text size="small" @click="showRenameDialog(item)">
                <el-icon><Edit /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button text size="small" type="danger" @click="handleDelete(item.id)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <el-empty v-if="filteredDashboards.length === 0" description="暂无看板，点击上方「新建看板」创建" />
      </div>
    </div>

    <!-- 底部提示 -->
    <template #footer>
      <div class="drawer-footer">
        <span v-if="store.layoutDirty" class="dirty-hint">
          <el-icon><WarningFilled /></el-icon>
          布局有变更，请在页面顶部保存
        </span>
        <el-button @click="handleClose">关闭</el-button>
      </div>
    </template>
  </el-drawer>

  <!-- 新建看板弹窗 -->
  <metric-dashboard-create-dialog
    v-model="showCreateDialog"
    @created="handleCreated"
  />

  <!-- 重命名弹窗 -->
  <el-dialog v-model="showRename" title="编辑看板名称" width="420px" append-to-body>
    <el-form @submit.prevent="handleRename">
      <el-form-item label="看板名称">
        <el-input v-model="renameTitle" maxlength="100" show-word-limit />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="showRename = false">取消</el-button>
      <el-button type="primary" @click="handleRename">保存</el-button>
    </template>
  </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Star, StarFilled, Edit, Delete, WarningFilled } from '@element-plus/icons-vue'
import { parseSourceConfig } from '@/utils/metricSourceConfig'
import { useMetricDashboardStore } from '@/stores/metricDashboardStore'
import MetricDashboardCreateDialog from './MetricDashboardCreateDialog.vue'

const props = defineProps({
  visible: { type: Boolean, default: false }
})
const effectiveVisible = computed(() => props.visible)

const emit = defineEmits(['update:visible'])

const store = useMetricDashboardStore()
const activeTab = ref('dashboard')
const keyword = ref('')
const searchKeyword = ref('')
const showCreateDialog = ref(false)
const showRename = ref(false)
const renameTitle = ref('')
const renamingId = ref(null)

const filteredCards = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return store.cardLibrary
  return store.cardLibrary.filter(c =>
    [c.nameZh, c.name, c.description].some(v => String(v || '').toLowerCase().includes(k))
  )
})

const filteredDashboards = computed(() => {
  const k = searchKeyword.value.trim().toLowerCase()
  if (!k) return store.dashboardList
  return store.dashboardList.filter(d => d.title.toLowerCase().includes(k))
})

const renderTypeLabel = (cfg) => {
  const t = parseSourceConfig(cfg).renderType
  return { pivot: '表格', line: '折线', bar: '柱状', pie: '饼图', metric: '指标' }[t] || '卡片'
}

const renderTypeTag = (cfg) => {
  const t = parseSourceConfig(cfg).renderType
  return { pivot: 'info', line: 'success', bar: 'warning', pie: 'danger', metric: 'primary' }[t] || 'info'
}

const isCardOnCanvas = (cardId) => {
  return store.widgets.some(w => Number(w.metricCardId) === Number(cardId))
}

const handleAddCard = async (card) => {
  if (isCardOnCanvas(card.id)) {
    ElMessage.info('该指标卡已在画布上')
    return
  }
  await store.addWidgetFromCard(card, { x: 0 })
  ElMessage.success(`已添加：${card.nameZh || card.name}`)
}

const handleSwitchDashboard = async (id) => {
  if (store.layoutDirty) {
    try {
      await ElMessageBox.confirm('当前布局未保存，切换看板将丢失变更，是否切换？', '提示', {
        confirmButtonText: '切换',
        cancelButtonText: '取消',
        type: 'warning'
      })
    } catch {
      return
    }
  }
  await store.switchDashboard(id)
}

const handleToggleDefault = async (id) => {
  await store.toggleDefault(id)
  ElMessage.success('已更新默认看板')
}

const showRenameDialog = (item) => {
  renamingId.value = item.id
  renameTitle.value = item.title
  showRename.value = true
}

const handleRename = async () => {
  if (!renameTitle.value.trim()) {
    ElMessage.warning('看板名称不能为空')
    return
  }
  await store.updateDashboardTitle(renamingId.value, renameTitle.value.trim())
  showRename.value = false
  ElMessage.success('已更新看板名称')
}

const handleDelete = async (id) => {
  await ElMessageBox.confirm('删除后无法恢复，确定要删除这个看板吗？', '确认删除', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning'
  })
  await store.deleteDashboardById(id)
  ElMessage.success('已删除')
}

const handleClose = () => {
  emit('update:visible', false)
}

const handleCreated = () => {
  showCreateDialog.value = false
}

watch(() => props.visible, (val) => {
  if (val) {
    store.fetchDashboardList()
    store.fetchCardLibrary()
  }
})
</script>

<style scoped>
.tab-switcher {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-secondary, #e8e8e8);
  gap: 0;
  background: var(--bg-base, #fff);
}

.tab-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 12px;
  border: none;
  background: transparent;
  color: var(--text-secondary, #595959);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.2s;
}

.tab-btn:hover {
  background: var(--bg-fill-hover, #f5f5f5);
  color: var(--text-primary, #1f1f1f);
}

.tab-btn.active {
  background: var(--color-primary-light-9, #e6f4ff);
  color: var(--color-primary, #1677ff);
}

.tab-divider {
  width: 1px;
  height: 20px;
  background: var(--border-secondary, #e8e8e8);
  flex-shrink: 0;
}

.tab-tag {
  margin-left: 2px;
}

.panel-body {
  padding: 16px;
  height: calc(100vh - 180px);
  overflow-y: auto;
}

.search-box {
  margin-bottom: 12px;
}

.card-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.palette-item {
  position: relative;
  display: grid;
  gap: 6px;
  padding: 14px 16px;
  border: 1px solid var(--border-secondary, #e8e8e8);
  border-radius: 8px;
  background: #fff;
  text-align: left;
  cursor: pointer;
  transition: all 0.2s;
}

.palette-item:hover:not(.added) {
  border-color: var(--color-primary, #1677ff);
  box-shadow: 0 1px 4px rgba(22, 119, 255, 0.15);
}

.palette-item.added {
  opacity: 0.55;
  cursor: default;
}

.palette-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.palette-title-row strong {
  font-size: 14px;
  color: #1f1f1f;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.palette-desc {
  font-size: 12px;
  color: #8c8c8c;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.added-badge {
  position: absolute;
  top: 6px;
  right: 8px;
  font-size: 11px;
  color: #52c41a;
  font-weight: 500;
}

.list-toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.list-toolbar .el-input {
  flex: 1;
}

.dashboard-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.dashboard-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border: 1px solid var(--border-secondary, #e8e8e8);
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s;
}

.dashboard-item:hover {
  border-color: var(--color-primary, #1677ff);
  box-shadow: 0 1px 4px rgba(22, 119, 255, 0.12);
}

.dashboard-item.current {
  border-color: var(--color-primary, #1677ff);
  background: var(--color-primary-light-9, #e6f4ff);
}

.item-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.item-title {
  font-size: 14px;
  color: #1f1f1f;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-badges {
  display: flex;
  gap: 4px;
}

.item-actions {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.drawer-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding: 12px 16px;
  border-top: 1px solid var(--border-secondary, #e8e8e8);
}

.dirty-hint {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #fa8c16;
  margin-right: auto;
}
</style>
