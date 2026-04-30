<template>
  <section class="meta-page">
    <header class="page-header">
      <div class="header-copy">
        <p class="page-eyebrow">Meta Fields</p>
        <h2>元数据字段</h2>
      </div>
    </header>

    <section class="panel-shell">
      <div class="toolbar-grid field-toolbar">
        <el-select v-model="filters.schemaId" clearable filterable placeholder="选择数据源">
          <el-option v-for="item in schemaOptions" :key="item.id" :label="item.nameZh || item.name" :value="item.id" />
        </el-select>
        <el-select v-model="filters.tableId" clearable filterable placeholder="选择元数据表" :disabled="!filters.schemaId">
          <el-option v-for="item in tableOptions" :key="item.id" :label="item.nameZh || item.name" :value="item.id" />
        </el-select>
        <el-select v-model="filters.status" clearable placeholder="状态">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
          <el-option label="可分析" :value="3" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="搜索字段名、中文名或描述" clearable />
      </div>

      <el-table v-loading="loading" :data="tableData" stripe class="data-table">
        <el-table-column prop="nameZh" label="字段名称" min-width="220">
          <template #default="{ row }">
            <div class="title-cell">
              <strong>{{ row.nameZh || '-' }}</strong>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="tableName" label="所属表" min-width="180" />
        <el-table-column prop="dataType" label="字段类型" min-width="140" />
        <el-table-column prop="columnComment" label="字段注释" min-width="220" show-overflow-tooltip />
        <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="120" width="120">
          <template #default="{ row }">
            <div class="action-row">
              <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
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

    <el-dialog v-model="editor.visible" title="编辑元数据字段" width="640px">
      <el-form label-position="top">
        <el-form-item label="字段英文名">
          <el-input :model-value="editor.originalName" disabled />
        </el-form-item>
        <el-form-item label="中文名">
          <el-input v-model="editor.form.nameZh" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editor.form.description" type="textarea" :rows="4" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editor.form.status" class="full-width">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
            <el-option label="可分析" :value="3" />
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-actions">
          <el-button @click="closeEditor">取消</el-button>
          <el-button type="primary" :loading="editor.submitting" @click="handleSubmit">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { debounce } from 'lodash-es'
import { getMetaFieldDetail, listMetaFields, listMetaSchemas, listMetaTables, updateMetaField } from '@/api/metaApi'

const loading = ref(false)
const tableData = ref([])
const schemaOptions = ref([])
const tableOptions = ref([])
const filters = reactive({ schemaId: null, tableId: null, status: null, keyword: '' })
const pagination = reactive({ pageNo: 1, pageSize: 10, total: 0 })
const editor = reactive({ visible: false, submitting: false, currentId: null, originalName: '', form: { nameZh: '', description: '', status: 1 } })

const fetchSchemas = async () => {
  const response = await listMetaSchemas({ pageNo: 1, pageSize: 500, status: 1 })
  schemaOptions.value = response.records || []
}

const fetchTables = async (schemaId) => {
  if (!schemaId) { tableOptions.value = []; return }
  const response = await listMetaTables({ schemaId, status: 1, isDeleted: 0, pageNo: 1, pageSize: 500 })
  tableOptions.value = response.records || []
}

const fetchList = async () => {
  try {
    loading.value = true
    const response = await listMetaFields({
      schemaId: filters.schemaId ?? undefined,
      tableId: filters.tableId ?? undefined,
      status: filters.status ?? undefined,
      keyword: filters.keyword || undefined,
      isDeleted: 0,
      pageNo: pagination.pageNo,
      pageSize: pagination.pageSize
    })
    tableData.value = response.records || []
    pagination.total = Number(response.total || 0)
  } finally {
    loading.value = false
  }
}

onMounted(async () => { await fetchSchemas(); await fetchList() })
watch(() => filters.schemaId, async (schemaId, oldSchemaId) => {
  if (schemaId === oldSchemaId) {
    return
  }
  filters.tableId = null
  await fetchTables(schemaId)
})

const triggerFilterSearch = debounce(() => {
  pagination.pageNo = 1
  fetchList()
}, 300)

watch(() => [filters.schemaId, filters.tableId, filters.status, filters.keyword], () => {
  triggerFilterSearch()
})

onBeforeUnmount(() => {
  triggerFilterSearch.cancel()
})

const handleSizeChange = (pageSize) => { pagination.pageSize = pageSize; pagination.pageNo = 1; fetchList() }
const handleCurrentChange = (pageNo) => { pagination.pageNo = pageNo; fetchList() }

const openEditDialog = async (row) => {
  const detail = await getMetaFieldDetail(row.id)
  editor.visible = true
  editor.currentId = row.id
  editor.originalName = detail.name || ''
  editor.form = { nameZh: detail.nameZh || '', description: detail.description || '', status: detail.status ?? 1 }
}

const closeEditor = () => {
  editor.visible = false
  editor.submitting = false
  editor.currentId = null
  editor.originalName = ''
  editor.form = { nameZh: '', description: '', status: 1 }
}

const handleSubmit = async () => {
  try {
    editor.submitting = true
    await updateMetaField(editor.currentId, {
      nameZh: editor.form.nameZh.trim(),
      description: editor.form.description.trim(),
      status: editor.form.status
    })
    ElMessage.success('元数据字段已更新')
    closeEditor()
    fetchList()
  } finally {
    editor.submitting = false
  }
}

const statusLabel = (status) => ({ 0: '停用', 1: '启用', 3: '可分析' }[status] || '-')
const statusTagType = (status) => ({ 0: 'info', 1: 'success', 3: 'warning' }[status] || 'info')
</script>

<style scoped>
.meta-page { display: grid; gap: 20px; }
.page-header { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; }
.header-copy { flex: 1; min-width: 0; }
.page-eyebrow { margin: 0 0 6px; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--primary-color); }
.page-header h2 { margin: 0 0 6px; font-size: 30px; }
.page-header span { color: var(--text-secondary); }
.panel-shell { display: flex; flex-direction: column; gap: 18px; min-width: 0; min-height: 680px; padding: 22px; background: rgba(255,255,255,.92); border: 1px solid rgba(148,163,184,.16); border-radius: 24px; box-shadow: var(--shadow-md); }
.toolbar-grid { display: grid; gap: 12px; min-width: 0; }
.field-toolbar { grid-template-columns: minmax(0, 200px) minmax(0, 200px) 150px minmax(0, 0.9fr); }
.dialog-actions { display: flex; gap: 12px; }
.data-table { flex: 1; min-width: 0; }
.title-cell { display: grid; gap: 3px; }
.title-cell span { color: var(--text-secondary); font-size: 12px; }
.action-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.pagination-shell { display: flex; justify-content: flex-end; margin-top: auto; padding-top: 8px; }
.full-width { width: 100%; }
@media (max-width: 1280px) { .field-toolbar { grid-template-columns: 1fr 1fr; } }
@media (max-width: 768px) { .page-header { flex-direction: column; align-items: stretch; } .field-toolbar { grid-template-columns: 1fr; } }
</style>
