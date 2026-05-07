<template>
  <section class="metric-page">
    <header class="page-header">
      <div class="header-copy">
        <p class="page-eyebrow">Metric Definitions</p>
        <h2>指标概览</h2>
      </div>
    </header>

    <section class="panel-shell">
      <div class="toolbar-row">
        <div class="toolbar-grid">
          <el-input v-model="filters.keyword" placeholder="搜索名称或描述" clearable />
          <el-select v-model="filters.type" clearable placeholder="指标类型">
            <el-option label="原子指标" value="ATOMIC_METRICS" />
            <el-option label="派生指标" value="DERIVED_METRICS" />
            <el-option label="复合指标" value="COMPOSITE_METRICS" />
            <el-option label="自定义 SQL" value="SQL_METRICS" />
          </el-select>
          <el-select v-model="filters.status" clearable placeholder="状态">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
          </el-select>
        </div>
        <div class="primary-actions">
          <el-button type="primary" @click="openCreatePage">新建指标</el-button>
        </div>
      </div>

      <el-table v-loading="loading" :data="tableData" stripe class="definitions-table">
        <el-table-column prop="nameZh" label="指标名称" min-width="220">
          <template #default="{ row }">
            <div class="title-cell">
              <strong>{{ row.nameZh || '-' }}</strong>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" min-width="130">
          <template #default="{ row }">
            {{ METRIC_TYPE_LABELS[row.type] || row.type }}
          </template>
        </el-table-column>
        <el-table-column prop="tableName" label="表名" min-width="180" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updateTime" label="更新时间" min-width="180" />
        <el-table-column label="操作" min-width="250" width="250">
          <template #default="{ row }">
            <div class="action-row">
              <el-button size="small" type="primary" plain @click="openAnalysis(row)">分析</el-button>
              <el-button size="small" @click="openEditDrawer(row)">编辑</el-button>
              <el-button size="small" type="danger" plain @click="handleDelete(row)">删除</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-shell">
        <el-pagination
          v-model:current-page="pagination.pageNo"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </section>

    <metric-editor-drawer v-model:visible="editor.visible" :mode="editor.mode" :metric="editor.metric" @submit="handleSubmit" />
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { debounce } from 'lodash-es'
import MetricEditorDrawer from '@/components/metric/MetricEditorDrawer.vue'
import { deleteMetric, getMetricDetail, listMetrics, updateMetric } from '@/api/metricApi'
import { METRIC_TYPE_LABELS } from '@/utils/metricAnalysis'

const router = useRouter()
const loading = ref(false)
const tableData = ref([])
const filters = reactive({ keyword: '', type: '', status: null })
const pagination = reactive({ pageNo: 1, pageSize: 10, total: 0 })
const editor = reactive({ visible: false, mode: 'edit', metric: null })

const fetchList = async () => {
  try {
    loading.value = true
    const response = await listMetrics({ keyword: filters.keyword || undefined, type: filters.type || undefined, status: filters.status ?? undefined, pageNo: pagination.pageNo, pageSize: pagination.pageSize })
    tableData.value = response.records || []
    pagination.total = Number(response.total || 0)
  } finally {
    loading.value = false
  }
}

onMounted(fetchList)
const triggerFilterSearch = debounce(() => {
  pagination.pageNo = 1
  fetchList()
}, 300)

watch(() => [filters.keyword, filters.type, filters.status], () => {
  triggerFilterSearch()
})

onBeforeUnmount(() => {
  triggerFilterSearch.cancel()
})

const handleSizeChange = (pageSize) => { pagination.pageSize = pageSize; pagination.pageNo = 1; fetchList() }
const handleCurrentChange = (pageNo) => { pagination.pageNo = pageNo; fetchList() }
const openCreatePage = () => router.push('/metrics/definitions/new')

const openEditDrawer = async (row) => {
  const detail = await getMetricDetail(row.id)
  editor.visible = true
  editor.mode = 'edit'
  editor.metric = detail
}

const handleSubmit = async (payload) => {
  await updateMetric(editor.metric.id, payload)
  ElMessage.success('指标已更新')
  editor.visible = false
  editor.metric = null
  fetchList()
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除指标"${row.nameZh || row.name}"吗？`, '删除确认', { type: 'warning' })
    await deleteMetric(row.id)
    ElMessage.success('指标已删除')
    fetchList()
  } catch (error) {
    if (error && error !== 'cancel') {
      ElMessage.error(typeof error === 'string' ? error : (error.message || '删除失败'))
    }
  }
}

const openAnalysis = (row) => router.push(`/metrics/analyze/metric/${row.id}`)
</script>

<style scoped>
.metric-page { display: grid; gap: 20px; }
.page-header { display: flex; gap: 16px; align-items: flex-start; }
.header-copy { flex: 1; min-width: 0; }
.page-eyebrow { margin: 0 0 6px; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--primary-color); }
.page-header h2 { margin: 0 0 6px; font-size: 30px; }
.page-header span { color: var(--text-secondary); }
.panel-shell { display: flex; flex-direction: column; gap: 18px; min-width: 0; min-height: 680px; padding: 22px; background: rgba(15,23,42,.88); border: 1px solid rgba(148,163,184,.16); border-radius: 24px; box-shadow: var(--shadow-md); backdrop-filter: blur(14px); }
.toolbar-row { display: grid; gap: 12px; min-width: 0; }
.toolbar-grid { display: grid; grid-template-columns: minmax(0, 0.88fr) 188px 150px; gap: 12px; min-width: 0; }
.primary-actions { display: flex; justify-content: flex-end; }
.definitions-table { flex: 1; min-width: 0; }
.title-cell { display: grid; gap: 3px; }
.title-cell strong { color: var(--text-primary); }
.title-cell span { color: var(--text-secondary); font-size: 12px; }
.action-row { display: flex; align-items: center; gap: 8px; white-space: normal; flex-wrap: wrap; }
.pagination-shell { display: flex; justify-content: flex-end; margin-top: auto; padding-top: 8px; }
@media (max-width: 1280px) { .toolbar-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 768px) { .page-header { flex-direction: column; align-items: stretch; } .toolbar-grid { grid-template-columns: 1fr; } .primary-actions { justify-content: flex-start; } }
</style>
