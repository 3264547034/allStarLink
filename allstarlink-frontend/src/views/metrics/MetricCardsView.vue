<template>
  <section class="metric-page">
    <header class="page-header">
      <div class="header-copy">
        <p class="page-eyebrow">Metric Cards</p>
        <h2>指标卡模块</h2>
      </div>
    </header>

    <section class="panel-shell">
      <div class="toolbar-grid">
        <el-input v-model="filters.keyword" placeholder="搜索卡片名称或描述" clearable />
        <el-select v-model="filters.metricId" clearable filterable placeholder="关联指标">
          <el-option
            v-for="metric in metricOptions"
            :key="metric.id"
            :label="metric.nameZh || metric.name"
            :value="metric.id"
          />
        </el-select>
        <el-select v-model="filters.status" clearable placeholder="状态">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
        <div class="toolbar-actions">
          <el-button @click="resetFilters">重置</el-button>
        </div>
      </div>

      <el-table v-loading="loading" :data="tableData" stripe class="cards-table">
        <el-table-column prop="nameZh" label="指标卡名称" min-width="220">
          <template #default="{ row }">
            <div class="title-cell">
              <strong>{{ row.nameZh || '-' }}</strong>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="metricId" label="关联指标" min-width="180">
          <template #default="{ row }">
            {{ metricNameMap.get(row.metricId) || `#${row.metricId}` }}
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="240" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updateTime" label="更新时间" min-width="180" />
        <el-table-column label="操作" width="240">
          <template #default="{ row }">
            <div class="action-row">
              <el-button text type="primary" @click="openAnalysis(row)">分析</el-button>
              <el-button text @click="openEditDialog(row)">编辑</el-button>
              <el-button text type="danger" @click="handleDelete(row)">删除</el-button>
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

    <metric-card-save-dialog
      v-model:visible="editDialog.visible"
      mode="edit"
      :loading="editDialog.loading"
      :initial-value="editDialog.form"
      @submit="handleEditSubmit"
    />
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { debounce } from 'lodash-es'
import MetricCardSaveDialog from '@/components/metric/MetricCardSaveDialog.vue'
import {
  deleteMetricCard,
  getMetricCardDetail,
  listMetricCards,
  listMetrics,
  updateMetricCard
} from '@/api/metricApi'

const router = useRouter()

const loading = ref(false)
const tableData = ref([])
const metricOptions = ref([])

const filters = reactive({
  keyword: '',
  metricId: null,
  status: null
})

const pagination = reactive({
  pageNo: 1,
  pageSize: 10,
  total: 0
})

const editDialog = reactive({
  visible: false,
  loading: false,
  form: null,
  detail: null
})

const metricNameMap = computed(() => {
  return new Map(metricOptions.value.map((item) => [item.id, item.nameZh || item.name]))
})

const fetchMetricOptions = async () => {
  const response = await listMetrics({
    pageNo: 1,
    pageSize: 200
  })
  metricOptions.value = response.records || []
}

const fetchList = async () => {
  try {
    loading.value = true
    const response = await listMetricCards({
      keyword: filters.keyword || undefined,
      metricId: filters.metricId ?? undefined,
      status: filters.status ?? undefined,
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize
    })
    tableData.value = response.records || []
    pagination.total = Number(response.total || 0)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await fetchMetricOptions()
  fetchList()
})

const triggerFilterSearch = debounce(() => {
  pagination.pageNo = 1
  fetchList()
}, 300)

watch(() => [filters.keyword, filters.metricId, filters.status], () => {
  triggerFilterSearch()
})

onBeforeUnmount(() => {
  triggerFilterSearch.cancel()
})

const resetFilters = () => {
  filters.keyword = ''
  filters.metricId = null
  filters.status = null
  pagination.pageNo = 1
  fetchList()
}

const handleSizeChange = (pageSize) => {
  pagination.pageSize = pageSize
  pagination.pageNo = 1
  fetchList()
}

const handleCurrentChange = (pageNo) => {
  pagination.pageNo = pageNo
  fetchList()
}

const openAnalysis = (row) => {
  router.push(`/metrics/analyze/card/${row.id}`)
}

const openEditDialog = async (row) => {
  const detail = await getMetricCardDetail(row.id)
  editDialog.visible = true
  editDialog.detail = detail
  editDialog.form = {
    name: detail.name,
    nameZh: detail.nameZh,
    description: detail.description,
    status: detail.status
  }
}

const handleEditSubmit = async (formValue) => {
  if (!editDialog.detail?.id) {
    return
  }

  try {
    editDialog.loading = true
    await updateMetricCard(editDialog.detail.id, {
      sourceConfig: editDialog.detail.sourceConfig,
      metricId: editDialog.detail.metricId,
      dimensionConf: editDialog.detail.dimensionConf,
      filterConfig: editDialog.detail.filterConfig,
      dateCondition: editDialog.detail.dateCondition,
      hasDateCondition: editDialog.detail.hasDateCondition,
      ...formValue
    })
    ElMessage.success('指标卡已更新')
    editDialog.visible = false
    editDialog.detail = null
    fetchList()
  } finally {
    editDialog.loading = false
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除指标卡"${row.nameZh || row.name}"吗？`, '删除确认', {
      type: 'warning'
    })
    await deleteMetricCard(row.id)
    ElMessage.success('指标卡已删除')
    fetchList()
  } catch (error) {
    if (error && error !== 'cancel') {
      ElMessage.error(typeof error === 'string' ? error : (error.message || '删除失败'))
    }
  }
}
</script>

<style scoped>
.metric-page { display: grid; gap: 20px; }
.page-header { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; }
.header-copy { flex: 1; min-width: 0; }
.page-eyebrow { margin: 0 0 6px; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--primary-color); }
.page-header h2 { margin: 0 0 6px; font-size: 30px; }
.page-header span { color: var(--text-secondary); }
.panel-shell { display: grid; gap: 18px; min-width: 0; padding: 22px; background: rgba(15, 23, 42, 0.88); border: 1px solid rgba(148, 163, 184, 0.16); border-radius: 24px; box-shadow: var(--shadow-md); backdrop-filter: blur(14px); }
.toolbar-grid { display: grid; grid-template-columns: 1.05fr 0.8fr 0.7fr auto; gap: 12px; min-width: 0; }
.toolbar-actions { display: flex; gap: 12px; }
.cards-table { min-width: 0; }
.title-cell { display: grid; gap: 3px; }
.title-cell strong { color: var(--text-primary); }
.title-cell span { color: var(--text-secondary); font-size: 12px; }
.action-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.pagination-shell { display: flex; justify-content: flex-end; }
@media (max-width: 1280px) { .toolbar-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 768px) { .toolbar-grid { grid-template-columns: 1fr; } }
</style>
