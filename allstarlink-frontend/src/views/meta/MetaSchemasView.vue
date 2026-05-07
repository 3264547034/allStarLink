<template>
  <section class="meta-page">
    <header class="page-header">
      <div class="header-copy">
        <p class="page-eyebrow">Meta Schemas</p>
        <h2>数据源管理</h2>
      </div>
    </header>

    <section class="panel-shell">
      <div class="toolbar-row">
        <div class="toolbar-grid schema-toolbar">
          <el-input v-model="filters.keyword" placeholder="搜索名称或中文名" clearable />
          <el-select v-model="filters.engine" clearable placeholder="引擎类型">
            <el-option label="MYSQL" value="MYSQL" />
            <el-option label="CLICKHOUSE" value="CLICKHOUSE" />
          </el-select>
          <el-select v-model="filters.status" clearable placeholder="状态">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
          </el-select>
        </div>
        <div class="primary-actions">
          <el-button type="primary" @click="openCreateDialog">新增数据源</el-button>
        </div>
      </div>

      <el-table v-loading="loading" :data="tableData" stripe class="schema-table">
        <el-table-column prop="nameZh" label="数据源名称" min-width="220">
          <template #default="{ row }">
            <div class="title-cell">
              <strong>{{ row.nameZh || '-' }}</strong>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="engine" label="引擎" min-width="120" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="syncStatus" label="同步状态" min-width="130">
          <template #default="{ row }">
            <el-tag :type="syncTagType(row.syncStatus)">{{ row.syncStatus || '未同步' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="syncTime" label="最近同步" min-width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.syncTime) }}
          </template>
        </el-table-column>
        <el-table-column prop="syncMessage" label="同步说明" min-width="240" show-overflow-tooltip />
        <el-table-column label="操作" min-width="280" width="280">
          <template #default="{ row }">
            <div class="action-row">
              <el-button size="small" type="primary" plain :loading="syncingId === row.id" @click="handleSync(row)">同步</el-button>
              <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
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

    <el-dialog v-model="editor.visible" :title="editor.mode === 'create' ? '新增数据源' : '编辑数据源'" width="760px">
      <el-form label-position="top" class="editor-form">
        <div class="form-grid">
          <el-form-item label="英文名称">
            <el-input v-model="editor.form.name" placeholder="例如：ods_trade" />
          </el-form-item>
          <el-form-item label="中文名称">
            <el-input v-model="editor.form.nameZh" placeholder="例如：交易库" />
          </el-form-item>
        </div>
        <div class="form-grid">
          <el-form-item label="引擎类型">
            <el-select v-model="editor.form.engine" class="full-width">
              <el-option label="MYSQL" value="MYSQL" />
              <el-option label="CLICKHOUSE" value="CLICKHOUSE" />
            </el-select>
          </el-form-item>
          <el-form-item label="状态">
            <el-select v-model="editor.form.status" class="full-width">
              <el-option label="启用" :value="1" />
              <el-option label="停用" :value="0" />
            </el-select>
          </el-form-item>
        </div>
        <div class="form-grid">
          <el-form-item label="Host">
            <el-input v-model="editor.form.schemaConfig.host" placeholder="127.0.0.1" />
          </el-form-item>
          <el-form-item label="Port">
            <el-input-number v-model="editor.form.schemaConfig.port" class="full-width" :min="1" :max="65535" />
          </el-form-item>
        </div>
        <div class="form-grid">
          <el-form-item label="用户名">
            <el-input v-model="editor.form.schemaConfig.username" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="editor.form.schemaConfig.password" type="password" show-password />
          </el-form-item>
        </div>
        <el-form-item label="数据库名称">
          <el-input v-model="editor.form.schemaConfig.databaseName" />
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { debounce } from 'lodash-es'
import { createMetaSchema, deleteMetaSchema, getMetaSchemaDetail, listMetaSchemas, syncMetaSchema, updateMetaSchema } from '@/api/metaApi'

const loading = ref(false)
const syncingId = ref(null)
const tableData = ref([])
const filters = reactive({ keyword: '', engine: '', status: null })
const pagination = reactive({ pageNo: 1, pageSize: 10, total: 0 })
const createEmptyForm = () => ({ name: '', nameZh: '', engine: 'MYSQL', status: 1, schemaConfig: { host: '', port: 3306, username: '', password: '', databaseName: '', params: {} } })
const editor = reactive({ visible: false, mode: 'create', submitting: false, currentId: null, form: createEmptyForm() })

const fetchList = async () => {
  try {
    loading.value = true
    const response = await listMetaSchemas({ keyword: filters.keyword || undefined, engine: filters.engine || undefined, status: filters.status ?? undefined, pageNo: pagination.pageNo, pageSize: pagination.pageSize })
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

watch(() => [filters.keyword, filters.engine, filters.status], () => {
  triggerFilterSearch()
})

onBeforeUnmount(() => {
  triggerFilterSearch.cancel()
})

const handleSizeChange = (pageSize) => { pagination.pageSize = pageSize; pagination.pageNo = 1; fetchList() }
const handleCurrentChange = (pageNo) => { pagination.pageNo = pageNo; fetchList() }
const openCreateDialog = () => { editor.visible = true; editor.mode = 'create'; editor.currentId = null; editor.form = createEmptyForm() }

const openEditDialog = async (row) => {
  const detail = await getMetaSchemaDetail(row.id)
  editor.visible = true
  editor.mode = 'edit'
  editor.currentId = row.id
  editor.form = { name: detail.name || '', nameZh: detail.nameZh || '', engine: detail.engine || 'MYSQL', status: detail.status ?? 1, schemaConfig: { host: detail.schemaConfig?.host || '', port: detail.schemaConfig?.port || 3306, username: detail.schemaConfig?.username || '', password: detail.schemaConfig?.password || '', databaseName: detail.schemaConfig?.databaseName || '', params: detail.schemaConfig?.params || {} } }
}

const closeEditor = () => { editor.visible = false; editor.submitting = false; editor.currentId = null; editor.form = createEmptyForm() }
const buildPayload = () => ({ name: editor.form.name.trim(), nameZh: editor.form.nameZh.trim(), engine: editor.form.engine, status: editor.form.status, schemaConfig: { host: editor.form.schemaConfig.host.trim(), port: Number(editor.form.schemaConfig.port), username: editor.form.schemaConfig.username.trim(), password: editor.form.schemaConfig.password, databaseName: editor.form.schemaConfig.databaseName.trim(), params: editor.form.schemaConfig.params || {} } })

const handleSubmit = async () => {
  if (!editor.form.name.trim() || !editor.form.schemaConfig.host.trim() || !editor.form.schemaConfig.databaseName.trim()) { ElMessage.warning('请填写完整的数据源基础信息和连接配置'); return }
  try {
    editor.submitting = true
    const payload = buildPayload()
    if (editor.mode === 'create') { await createMetaSchema(payload); ElMessage.success('数据源已创建') } else { await updateMetaSchema(editor.currentId, payload); ElMessage.success('数据源已更新') }
    closeEditor(); fetchList()
  } finally { editor.submitting = false }
}

const handleSync = async (row) => { try { syncingId.value = row.id; const response = await syncMetaSchema(row.id); ElMessage.success(`同步完成：表新增 ${response.tableInserted || 0}，字段新增 ${response.fieldInserted || 0}`); fetchList() } finally { syncingId.value = null } }
const handleDelete = async (row) => { try { await ElMessageBox.confirm(`确认删除数据源“${row.nameZh || row.name}”吗？`, '删除确认', { type: 'warning' }); await deleteMetaSchema(row.id); ElMessage.success('数据源已删除'); fetchList() } catch (error) { if (error !== 'cancel') throw error } }
const syncTagType = (status) => ({ SUCCESS: 'success', FAILED: 'danger', RUNNING: 'warning' }[status] || 'info')
const formatDateTime = (value) => !value ? '-' : new Date(value).toLocaleString('zh-CN')
</script>

<style scoped>
.meta-page { display: grid; gap: 20px; }
.page-header { display: flex; gap: 16px; align-items: flex-start; }
.header-copy { flex: 1; min-width: 0; }
.page-eyebrow { margin: 0 0 6px; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--primary-color); }
.page-header h2 { margin: 0 0 6px; font-size: 30px; }
.page-header span { color: var(--text-secondary); }
.panel-shell { display: flex; flex-direction: column; gap: 18px; min-width: 0; min-height: 680px; padding: 22px; background: rgba(255,255,255,.92); border: 1px solid rgba(148,163,184,.16); border-radius: 24px; box-shadow: var(--shadow-md); }
.toolbar-row { display: grid; gap: 12px; min-width: 0; }
.toolbar-grid { display: grid; gap: 12px; min-width: 0; }
.schema-toolbar { min-width: 0; grid-template-columns: minmax(0, 0.92fr) 168px 168px; }
.dialog-actions { display: flex; gap: 12px; }
.primary-actions { display: flex; justify-content: flex-end; }
.schema-table { flex: 1; min-width: 0; }
.title-cell { display: grid; gap: 3px; }
.title-cell span { color: var(--text-secondary); font-size: 12px; }
.action-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.pagination-shell { display: flex; justify-content: flex-end; margin-top: auto; padding-top: 8px; }
.editor-form { display: grid; gap: 8px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.full-width { width: 100%; }
@media (max-width: 1280px) { .schema-toolbar, .form-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 768px) { .page-header { flex-direction: column; align-items: stretch; } .schema-toolbar, .form-grid { grid-template-columns: 1fr; } .primary-actions { justify-content: flex-start; } }
</style>
