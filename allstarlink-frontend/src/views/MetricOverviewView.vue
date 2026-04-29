<template>
  <div class="metric-overview-page">
    <section class="page-hero">
      <div class="hero-copy">
        <p class="hero-eyebrow">Metric Overview</p>
        <h1>指标概览</h1>
        <p>
          在同一页面完成指标定义、查询配置、展示切换和基础下钻。第一版优先打通创建指标到结果渲染的最短闭环。
        </p>
      </div>
      <div class="hero-actions">
        <div class="hero-stat">
          <span>指标数量</span>
          <strong>{{ workbenchStore.metrics.length }}</strong>
        </div>
        <div class="hero-stat">
          <span>当前模式</span>
          <strong>{{ queryState.source === 'backend' ? '后端查询' : '工作台预览' }}</strong>
        </div>
      </div>
    </section>

    <section class="workspace-shell">
      <div class="workspace-sidebar tech-card">
        <metric-workbench-sidebar
          :metrics="workbenchStore.metrics"
          :selected-metric-id="workbenchStore.selectedMetricId"
          :selected-metric="selectedMetric"
          @create="openCreateDrawer"
          @select="handleMetricSelect"
          @edit="openEditDrawer"
          @remove="handleMetricRemove"
        />
      </div>

      <div class="workspace-main">
        <template v-if="selectedMetric">
          <metric-analysis-panel
            :metric="selectedMetric"
            :analysis-state="analysisState"
            :loading="queryState.loading"
            @query="runQuery"
            @reset="resetAnalysisState"
            @save-source-config="saveSourceConfig"
            @clear-drill="clearDrillPath"
            @rollback-drill="rollbackDrillPath"
          />

          <metric-result-panel
            :metric="selectedMetric"
            :analysis-state="analysisState"
            :result-bundle="queryState.bundle"
            :loading="queryState.loading"
            @drill="handleDrillDown"
          />
        </template>

        <div v-else class="workspace-empty tech-card">
          <el-empty description="左侧还没有可用指标，先新建一个指标开始体验。" />
        </div>
      </div>
    </section>

    <metric-editor-drawer
      v-model:visible="editorState.visible"
      :mode="editorState.mode"
      :metric="editorState.metric"
      @submit="handleMetricSubmit"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import MetricWorkbenchSidebar from '@/components/metric/MetricWorkbenchSidebar.vue'
import MetricEditorDrawer from '@/components/metric/MetricEditorDrawer.vue'
import MetricAnalysisPanel from '@/components/metric/MetricAnalysisPanel.vue'
import MetricResultPanel from '@/components/metric/MetricResultPanel.vue'
import { useMetricWorkbenchStore } from '@/stores/metricWorkbenchStore'

const workbenchStore = useMetricWorkbenchStore()

const selectedMetric = computed(() => workbenchStore.selectedMetric)

const analysisState = reactive({
  dimensionFieldIds: [],
  displayType: 'table',
  sourceConfig: '',
  drillPath: []
})

const queryState = reactive({
  loading: false,
  source: 'mock',
  bundle: null
})

const editorState = reactive({
  visible: false,
  mode: 'create',
  metric: null
})

const createInitialDimensionSelection = (metric) => {
  if (!metric || metric.type === 'SQL_METRICS' || !Array.isArray(metric.dimensionOptions)) {
    return []
  }
  return metric.dimensionOptions.slice(0, 1).map((item) => item.id)
}

const resetAnalysisState = () => {
  analysisState.dimensionFieldIds = createInitialDimensionSelection(selectedMetric.value)
  analysisState.displayType = 'table'
  analysisState.sourceConfig = selectedMetric.value?.defaultSourceConfig || ''
  analysisState.drillPath = []
  queryState.bundle = null
}

watch(selectedMetric, () => {
  resetAnalysisState()
}, { immediate: true })

onMounted(() => {
  workbenchStore.loadMetrics()
  resetAnalysisState()
})

const openCreateDrawer = () => {
  editorState.visible = true
  editorState.mode = 'create'
  editorState.metric = null
}

const openEditDrawer = (metric) => {
  editorState.visible = true
  editorState.mode = 'edit'
  editorState.metric = metric
}

const handleMetricSelect = (metricId) => {
  workbenchStore.selectMetric(metricId)
}

const handleMetricRemove = async (metric) => {
  try {
    await ElMessageBox.confirm(`确认删除指标「${metric.nameZh}」吗？当前删除只会影响本地工作台。`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    workbenchStore.removeMetric(metric.id)
    ElMessage.success('指标已删除')
  } catch (error) {
    if (error !== 'cancel') {
      console.warn('Remove metric cancelled or failed:', error)
    }
  }
}

const handleMetricSubmit = async (draft) => {
  // 先持久化指标定义，再把当前页面切到新指标上，保持创建后即可分析的操作路径。
  if (editorState.mode === 'edit' && editorState.metric) {
    await workbenchStore.updateMetricFromDraft(editorState.metric.id, draft)
    ElMessage.success('指标已更新')
  } else {
    await workbenchStore.createMetricFromDraft(draft)
    ElMessage.success('指标已创建')
  }

  editorState.visible = false
  editorState.metric = null
}

const saveSourceConfig = () => {
  if (!selectedMetric.value) {
    return
  }

  try {
    JSON.parse(analysisState.sourceConfig || '{}')
  } catch (error) {
    ElMessage.warning('source_config 不是合法 JSON，请先修正')
    return
  }

  // 表格配置作为前端展示参数存回工作台，避免每次切换指标都丢失页面偏好。
  workbenchStore.updateMetricSourceConfig(selectedMetric.value.id, analysisState.sourceConfig)
  ElMessage.success('表格配置已保存为默认值')
}

const runQuery = async () => {
  if (!selectedMetric.value) {
    ElMessage.warning('请先选择指标')
    return
  }

  if (analysisState.displayType === 'line' && selectedMetric.value.type !== 'SQL_METRICS' && analysisState.dimensionFieldIds.length === 0) {
    ElMessage.warning('折线图至少需要选择一个分析维度')
    return
  }

  if (analysisState.displayType === 'table') {
    try {
      JSON.parse(analysisState.sourceConfig || '{}')
    } catch (error) {
      ElMessage.warning('source_config 不是合法 JSON，请先修正')
      return
    }
  }

  try {
    queryState.loading = true
    const bundle = await workbenchStore.runMetricQuery(selectedMetric.value, analysisState)
    queryState.bundle = bundle
    queryState.source = bundle.source
  } finally {
    queryState.loading = false
  }
}

const handleDrillDown = async (payload) => {
  if (!payload?.key || selectedMetric.value?.type === 'SQL_METRICS') {
    return
  }

  const existedIndex = analysisState.drillPath.findIndex((item) => item.key === payload.key)
  if (existedIndex >= 0) {
    analysisState.drillPath.splice(existedIndex, 1, payload)
    analysisState.drillPath = analysisState.drillPath.slice(0, existedIndex + 1)
  } else {
    analysisState.drillPath = [...analysisState.drillPath, payload]
  }

  await runQuery()
}

const clearDrillPath = async () => {
  analysisState.drillPath = []
  if (queryState.bundle) {
    await runQuery()
  }
}

const rollbackDrillPath = async (index) => {
  analysisState.drillPath = analysisState.drillPath.slice(0, index + 1)
  if (queryState.bundle) {
    await runQuery()
  }
}
</script>

<style scoped>
.metric-overview-page {
  display: grid;
  gap: 24px;
}

.page-hero {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding: 28px 32px;
  border-radius: 24px;
  background:
    radial-gradient(circle at top right, rgba(37, 99, 235, 0.18), transparent 32%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.96) 0%, rgba(248, 250, 252, 0.98) 100%);
  border: 1px solid rgba(37, 99, 235, 0.12);
  box-shadow: var(--shadow-lg);
}

.hero-copy {
  max-width: 760px;
}

.hero-eyebrow {
  margin: 0 0 8px;
  font-size: 12px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.page-hero h1 {
  margin: 0 0 12px;
  font-size: 40px;
  color: var(--text-primary);
}

.page-hero p {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.7;
}

.hero-actions {
  display: grid;
  gap: 12px;
  min-width: 220px;
}

.hero-stat {
  display: grid;
  gap: 8px;
  padding: 18px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid var(--border-secondary);
  box-shadow: var(--shadow-sm);
}

.hero-stat span {
  color: var(--text-secondary);
  font-size: 13px;
}

.hero-stat strong {
  font-size: 26px;
  color: var(--text-primary);
}

.workspace-shell {
  display: grid;
  gap: 20px;
  grid-template-columns: 340px minmax(0, 1fr);
  align-items: start;
}

.workspace-sidebar {
  padding: 20px;
  position: sticky;
  top: 16px;
}

.workspace-main {
  display: grid;
  gap: 20px;
}

.workspace-empty {
  min-height: 480px;
  display: grid;
  align-items: center;
  padding: 24px;
}

@media (max-width: 1200px) {
  .workspace-shell {
    grid-template-columns: 1fr;
  }

  .workspace-sidebar {
    position: static;
  }
}

@media (max-width: 768px) {
  .page-hero {
    flex-direction: column;
    padding: 22px;
  }

  .page-hero h1 {
    font-size: 32px;
  }

  .hero-actions {
    min-width: 0;
  }
}
</style>
