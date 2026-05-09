<template>
  <section class="create-page">
    <header class="page-header">
      <div>
        <p class="page-eyebrow">Create Metric</p>
        <h2>新建指标</h2>
      </div>
      <div class="header-actions">
        <el-button @click="goBack">返回列表</el-button>
      </div>
    </header>

    <section class="panel-shell" v-loading="booting">
      <el-form label-position="top" class="metric-form">
        <div class="form-section">
          <div class="section-head">
            <h3>基础信息</h3>
          </div>

          <el-form-item label="中文名称">
            <el-input v-model="form.nameZh" placeholder="例如：交易总金额" />
          </el-form-item>
          <el-form-item label="英文名称">
            <el-input v-model="form.name" placeholder="例如：gmv_total" />
          </el-form-item>
          <el-form-item label="指标类型">
            <el-select v-model="form.type" class="full-width" @change="handleTypeChange">
              <el-option label="原子指标" value="ATOMIC_METRICS" />
              <el-option label="派生指标" value="DERIVED_METRICS" />
              <el-option label="自定义 SQL" value="SQL_METRICS" />
            </el-select>
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="form.description" type="textarea" :rows="3" placeholder="描述指标口径或适用场景" />
          </el-form-item>
        </div>

        <div v-if="form.type === 'ATOMIC_METRICS'" class="form-section">
          <div class="section-head">
            <h3>原子指标配置</h3>
          </div>

          <div class="inline-grid">
            <el-form-item label="数据源">
              <el-select
                v-model="form.atomicSchemaId"
                class="full-width"
                filterable
                placeholder="选择数据源"
                @change="handleAtomicSchemaChange"
              >
                <el-option
                  v-for="schema in schemaOptions"
                  :key="schema.id"
                  :label="displayMetaLabel(schema)"
                  :value="schema.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="来源表">
              <el-select
                v-model="form.atomicTableId"
                class="full-width"
                filterable
                placeholder="先选择数据源"
                :disabled="!form.atomicSchemaId"
                @change="handleAtomicTableChange"
              >
                <el-option
                  v-for="table in tableOptions"
                  :key="table.id"
                  :label="displayMetaLabel(table)"
                  :value="table.id"
                />
              </el-select>
            </el-form-item>
          </div>

          <div class="inline-grid">
            <el-form-item label="指标字段">
              <el-select
                v-model="form.atomicFieldId"
                class="full-width"
                filterable
                placeholder="先选择来源表"
                :disabled="!form.atomicTableId"
              >
                <el-option
                  v-for="field in fieldOptions"
                  :key="field.id"
                  :label="displayMetaLabel(field)"
                  :value="field.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="聚合方式">
              <el-select v-model="form.measureType" class="full-width">
                <el-option label="SUM" value="SUM" />
                <el-option label="AVG" value="AVG" />
                <el-option label="COUNT" value="COUNT" />
                <el-option label="DISTINCT_COUNT" value="DISTINCT_COUNT" />
                <el-option label="MAX" value="MAX" />
                <el-option label="MIN" value="MIN" />
              </el-select>
            </el-form-item>
          </div>
        </div>

        <div v-if="form.type === 'DERIVED_METRICS'" class="form-section">
          <div class="section-head">
            <h3>派生指标配置</h3>
          </div>

          <el-form-item label="父原子指标">
            <el-select
              v-model="form.derivedParentMetricId"
              class="full-width"
              filterable
              placeholder="选择父原子指标"
              @change="handleDerivedParentChange"
            >
              <el-option
                v-for="metricItem in atomicMetricOptions"
                :key="metricItem.id"
                :label="metricItem.nameZh || metricItem.name"
                :value="metricItem.id"
              />
            </el-select>
          </el-form-item>

          <div class="inline-grid">
            <el-form-item label="继承数据源">
              <el-input :model-value="derivedSchemaLabel" disabled />
            </el-form-item>

            <el-form-item label="继承来源表">
              <el-input :model-value="derivedTableLabel" disabled />
            </el-form-item>
          </div>
        </div>

        <div v-if="showFilterConfig" class="form-section">
          <div class="section-head">
            <h3>过滤配置</h3>
          </div>

          <div class="filter-list">
            <div v-for="(filterItem, index) in form.filters" :key="`create-filter-${index}`" class="filter-row">
              <el-select
                v-model="filterItem.fieldId"
                class="filter-field"
                clearable
                filterable
                placeholder="字段"
                @change="handleFilterFieldChange(filterItem)"
              >
                <el-option
                  v-for="field in conditionFieldOptions"
                  :key="field.fieldId"
                  :label="`${field.nameZh} (${field.name})`"
                  :value="field.fieldId"
                />
              </el-select>

              <el-select v-model="filterItem.opt" class="filter-operator" placeholder="操作符">
                <el-option
                  v-for="operator in resolveOperatorsByDataType(filterItem.dataType)"
                  :key="operator.value"
                  :label="operator.label"
                  :value="operator.value"
                />
              </el-select>

              <div class="filter-value-shell">
                <template v-if="filterItem.opt === 'IS_NULL' || filterItem.opt === 'IS_NOT_NULL'">
                  <span class="empty-value-text">无需填写值</span>
                </template>

                <template v-else-if="filterItem.dataType === 'BOOLEAN'">
                  <el-select v-model="filterItem.value[0]" placeholder="请选择">
                    <el-option
                      v-for="option in BOOLEAN_VALUE_OPTIONS"
                      :key="option.value"
                      :label="option.label"
                      :value="option.value"
                    />
                  </el-select>
                </template>

                <template v-else-if="filterItem.opt === 'BETWEEN'">
                  <template v-if="filterItem.dataType === 'DATETIME'">
                    <el-date-picker
                      v-model="filterItem.value[0]"
                      type="date"
                      value-format="YYYY-MM-DD"
                      placeholder="开始时间"
                    />
                    <el-date-picker
                      v-model="filterItem.value[1]"
                      type="date"
                      value-format="YYYY-MM-DD"
                      placeholder="结束时间"
                    />
                  </template>
                  <template v-else>
                    <el-input v-model="filterItem.value[0]" placeholder="起始值" />
                    <el-input v-model="filterItem.value[1]" placeholder="结束值" />
                  </template>
                </template>

                <template v-else-if="['IN', 'NOT_IN'].includes(filterItem.opt)">
                  <el-select v-model="filterItem.value" multiple filterable allow-create default-first-option placeholder="输入多个值" />
                </template>

                <template v-else-if="filterItem.dataType === 'DATETIME'">
                  <el-date-picker
                    v-model="filterItem.value[0]"
                    type="date"
                    value-format="YYYY-MM-DD"
                    placeholder="选择日期"
                  />
                </template>

                <template v-else>
                  <el-input v-model="filterItem.value[0]" placeholder="输入值" />
                </template>
              </div>

              <el-button text type="danger" @click="removeFilter(index)">删除</el-button>
            </div>
          </div>

          <div class="section-actions">
            <el-button plain @click="addFilter">添加条件</el-button>
          </div>
        </div>

        <div v-if="showDateConditionConfig" class="form-section">
          <div class="section-head">
            <h3>时间范围</h3>
          </div>

          <div class="inline-grid">
            <el-form-item label="时间字段">
              <el-select v-model="form.dateCondition.fieldId" clearable filterable placeholder="选择时间字段" @change="handleDateFieldChange">
                <el-option
                  v-for="field in dateFieldOptions"
                  :key="field.fieldId"
                  :label="field.nameZh"
                  :value="field.fieldId"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="时间范围">
              <el-select v-model="form.dateCondition.dateType" placeholder="选择时间范围">
                <el-option
                  v-for="item in DATE_TYPE_OPTIONS"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </div>

          <div v-if="form.dateCondition.dateType === 'CUSTOM'" class="inline-grid">
            <el-form-item label="开始时间">
              <el-date-picker
                v-model="form.dateCondition.startTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="开始时间"
              />
            </el-form-item>

            <el-form-item label="结束时间">
              <el-date-picker
                v-model="form.dateCondition.endTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="结束时间"
              />
            </el-form-item>
          </div>
        </div>

        <div v-if="form.type === 'SQL_METRICS'" class="form-section">
          <div class="section-head">
            <h3>SQL 配置</h3>
          </div>

          <el-form-item label="数据源">
            <el-select v-model="form.sqlSchemaId" class="full-width" filterable placeholder="选择数据源">
              <el-option
                v-for="schema in schemaOptions"
                :key="schema.id"
                :label="displayMetaLabel(schema)"
                :value="schema.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="SQL 文本">
            <el-input
              v-model="form.sqlText"
              type="textarea"
              :rows="8"
              placeholder="select 'North' as region, 1280 as metric_value"
            />
          </el-form-item>

          <el-form-item>
            <el-button
              type="info"
              :loading="previewLoading"
              :disabled="!form.sqlSchemaId || !form.sqlText.trim()"
              @click="handlePreview"
            >
              预览 SQL
            </el-button>
          </el-form-item>

          <!-- 预览错误提示 -->
          <div v-if="previewError" class="preview-error">
            <el-alert type="error" :title="previewError" :closable="false" show-icon />
          </div>

          <!-- 预览结果 -->
          <div v-if="previewResult && !previewError" class="preview-result">
            <el-form-item label="字段映射">
              <div class="section-label">指标值字段（必选）</div>
              <el-select
                v-model="selectedMetricField"
                placeholder="选择一个数值字段作为指标值"
                class="full-width"
              >
                <el-option
                  v-for="col in numericColumns"
                  :key="col.name"
                  :label="`${col.name} (示例值: ${col.sampleValue ?? 'null'})`"
                  :value="col.name"
                />
              </el-select>

              <div class="section-label" style="margin-top: 12px;">维度字段（自动）</div>
              <div class="dimension-tags">
                <el-tag
                  v-for="dim in autoDimensionFields"
                  :key="dim.name"
                  type="info"
                  size="small"
                  class="dimension-tag"
                >
                  {{ dim.name }}
                </el-tag>
                <span v-if="autoDimensionFields.length === 0" class="text-muted">无</span>
              </div>
            </el-form-item>

            <el-form-item label="示例数据（前 10 条）">
              <el-table :data="previewResult.sampleData" size="small" max-height="200" border stripe>
                <el-table-column
                  v-for="col in computedColumns"
                  :key="col.name"
                  :prop="col.name"
                  :label="col.name"
                  show-overflow-tooltip
                />
              </el-table>
            </el-form-item>
          </div>
        </div>
      </el-form>

      <div class="page-actions">
        <el-button @click="goBack">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">保存指标</el-button>
      </div>
    </section>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listMetaFields, listMetaSchemas, listMetaTables } from '@/api/metaApi'
import { createMetric, getMetricDetail, listMetrics, previewSql } from '@/api/metricApi'
import {
  BOOLEAN_VALUE_OPTIONS,
  DATE_TYPE_OPTIONS,
  buildFilterPayload,
  createEmptyDateCondition,
  createEmptyFilter,
  normalizeDateCondition,
  normalizeFieldOption,
  resolveOperatorsByDataType
} from '@/utils/metricAnalysis'

const router = useRouter()

const booting = ref(false)
const submitting = ref(false)
const schemaOptions = ref([])
const tableOptions = ref([])
const fieldOptions = ref([])
const atomicMetricOptions = ref([])
const selectedParentMetric = ref(null)

// SQL 预览相关状态
const previewLoading = ref(false)
const previewResult = ref(null)
const previewError = ref('')
const selectedMetricField = ref('')

const createEmptyForm = () => ({
  nameZh: '',
  name: '',
  type: 'ATOMIC_METRICS',
  description: '',
  atomicSchemaId: null,
  atomicTableId: null,
  atomicFieldId: null,
  measureType: 'SUM',
  derivedParentMetricId: null,
  sqlSchemaId: null,
  sqlText: '',
  filters: [],
  dateCondition: createEmptyDateCondition()
})

const form = reactive(createEmptyForm())

const showFilterConfig = computed(() => form.type === 'ATOMIC_METRICS' || form.type === 'DERIVED_METRICS')
const showDateConditionConfig = computed(() => form.type === 'DERIVED_METRICS')

const conditionFieldOptions = computed(() => fieldOptions.value)
const dateFieldOptions = computed(() => fieldOptions.value.filter((item) => item.dataType === 'DATETIME'))

const derivedSchemaLabel = computed(() => {
  if (!selectedParentMetric.value?.schemaId) {
    return ''
  }
  const matchedSchema = schemaOptions.value.find((item) => item.id === selectedParentMetric.value.schemaId)
  return matchedSchema ? displayMetaLabel(matchedSchema) : String(selectedParentMetric.value.schemaId)
})

const derivedTableLabel = computed(() => selectedParentMetric.value?.tableName || '')

// 计算属性：预览结果中的列信息
const computedColumns = computed(() => previewResult.value?.columns || [])

// 计算属性：数值类型列（可作为指标字段）
const numericColumns = computed(() => computedColumns.value.filter(c => c.numeric))

// 计算属性：自动归类的维度字段
const autoDimensionFields = computed(() =>
  computedColumns.value.filter(c => c.name !== selectedMetricField.value)
)

// SQL 预览
const handlePreview = async () => {
  if (!form.sqlSchemaId || !form.sqlText.trim()) {
    ElMessage.warning('请先选择数据源并填写 SQL')
    return
  }
  previewLoading.value = true
  previewError.value = ''
  previewResult.value = null
  selectedMetricField.value = ''
  try {
    const res = await previewSql({
      schemaId: form.sqlSchemaId,
      sql: form.sqlText.trim()
    })
    if (res.valid) {
      previewResult.value = res
      const numericCols = numericColumns.value
      if (numericCols.length > 0) {
        selectedMetricField.value = numericCols[0].name
      }
      ElMessage.success('SQL 预览成功')
    } else {
      previewError.value = res.errorMessage || 'SQL 执行失败'
      previewResult.value = null
    }
  } catch (err) {
    previewError.value = err.message || '预览请求失败'
    previewResult.value = null
  } finally {
    previewLoading.value = false
  }
}

onMounted(async () => {
  try {
    booting.value = true
    const [schemaResponse, atomicMetricResponse] = await Promise.all([
      listMetaSchemas({ pageNo: 1, pageSize: 500, status: 1 }),
      listMetrics({ pageNo: 1, pageSize: 500, type: 'ATOMIC_METRICS' })
    ])
    schemaOptions.value = schemaResponse.records || []
    atomicMetricOptions.value = atomicMetricResponse.records || []
  } finally {
    booting.value = false
  }
})

const displayMetaLabel = (item) => item?.nameZh || item?.tableComment || item?.columnComment || item?.name || ''

const resetConditionConfig = () => {
  form.filters = []
  form.dateCondition = createEmptyDateCondition()
}

const handleTypeChange = () => {
  form.atomicSchemaId = null
  form.atomicTableId = null
  form.atomicFieldId = null
  form.derivedParentMetricId = null
  form.sqlSchemaId = null
  form.sqlText = ''
  tableOptions.value = []
  fieldOptions.value = []
  selectedParentMetric.value = null
  // 重置 SQL 预览状态
  previewResult.value = null
  previewError.value = ''
  selectedMetricField.value = ''
  resetConditionConfig()
}

const loadTables = async (schemaId) => {
  if (!schemaId) {
    tableOptions.value = []
    return
  }
  const response = await listMetaTables({
    schemaId,
    status: 3,
    pageNo: 1,
    pageSize: 500
  })
  tableOptions.value = response.records || []
}

const loadFields = async (schemaId, tableId) => {
  if (!schemaId || !tableId) {
    fieldOptions.value = []
    return
  }
  const response = await listMetaFields({
    schemaId,
    tableId,
    status: 3,
    pageNo: 1,
    pageSize: 500
  })
  fieldOptions.value = (response.records || []).map(normalizeFieldOption)
}

const handleAtomicSchemaChange = async (schemaId) => {
  form.atomicTableId = null
  form.atomicFieldId = null
  fieldOptions.value = []
  resetConditionConfig()
  await loadTables(schemaId)
}

const handleAtomicTableChange = async (tableId) => {
  form.atomicFieldId = null
  resetConditionConfig()
  await loadFields(form.atomicSchemaId, tableId)
}

const handleDerivedParentChange = async (metricId) => {
  selectedParentMetric.value = metricId ? await getMetricDetail(metricId) : null
  resetConditionConfig()
  if (selectedParentMetric.value?.schemaId && Array.isArray(selectedParentMetric.value.tableIds) && selectedParentMetric.value.tableIds[0]) {
    await loadFields(selectedParentMetric.value.schemaId, selectedParentMetric.value.tableIds[0])
  } else {
    fieldOptions.value = []
  }
}

const addFilter = () => {
  form.filters.push(createEmptyFilter())
}

const removeFilter = (index) => {
  form.filters.splice(index, 1)
}

const handleFilterFieldChange = (filterItem) => {
  const fieldMeta = conditionFieldOptions.value.find((item) => item.fieldId === filterItem.fieldId)
  if (!fieldMeta) {
    Object.assign(filterItem, createEmptyFilter())
    return
  }

  filterItem.fieldName = fieldMeta.name
  filterItem.fieldNameZh = fieldMeta.nameZh
  filterItem.dataType = fieldMeta.dataType
  filterItem.opt = resolveOperatorsByDataType(fieldMeta.dataType)[0]?.value || 'EQ'
  filterItem.value = filterItem.opt === 'BETWEEN' ? ['', ''] : ['']
}

const handleDateFieldChange = (fieldId) => {
  const fieldMeta = conditionFieldOptions.value.find((item) => item.fieldId === fieldId)
  if (!fieldMeta) {
    form.dateCondition = createEmptyDateCondition()
    return
  }

  form.dateCondition.fieldId = fieldMeta.fieldId
  form.dateCondition.fieldName = fieldMeta.name
  form.dateCondition.fieldNameZh = fieldMeta.nameZh
}

const buildCommonPayload = () => ({
  nameZh: form.nameZh.trim(),
  name: form.name.trim(),
  description: form.description.trim(),
  filterConfig: buildFilterPayload(form.filters),
  dateCondition: normalizeDateCondition(form.dateCondition),
  hasDateCondition: Boolean(form.dateCondition?.fieldId),
  status: 1
})

const handleSubmit = async () => {
  if (!form.nameZh || !form.name) {
    ElMessage.warning('请先填写指标中英文名称')
    return
  }

  let payload = null

  if (form.type === 'ATOMIC_METRICS') {
    if (!form.atomicSchemaId || !form.atomicTableId || !form.atomicFieldId) {
      ElMessage.warning('请完整选择数据源、来源表和指标字段')
      return
    }

    const selectedTable = tableOptions.value.find((item) => item.id === form.atomicTableId)
    payload = {
      ...buildCommonPayload(),
      type: form.type,
      schemaId: form.atomicSchemaId,
      tableName: selectedTable?.name || '',
      tableIds: [form.atomicTableId],
      fieldIds: [form.atomicFieldId],
      parentIds: [],
      measureType: form.measureType,
      expression: '',
      sqlConf: null,
      dateCondition: null,
      hasDateCondition: false
    }
  } else if (form.type === 'DERIVED_METRICS') {
    if (!form.derivedParentMetricId || !selectedParentMetric.value) {
      ElMessage.warning('请选择父原子指标')
      return
    }

    payload = {
      ...buildCommonPayload(),
      type: form.type,
      schemaId: selectedParentMetric.value.schemaId,
      tableName: selectedParentMetric.value.tableName || '',
      tableIds: Array.isArray(selectedParentMetric.value.tableIds) ? selectedParentMetric.value.tableIds : [],
      fieldIds: [],
      parentIds: [form.derivedParentMetricId],
      measureType: '',
      expression: `metric_${form.derivedParentMetricId}`,
      sqlConf: null
    }
  } else {
    if (!form.sqlSchemaId || !form.sqlText.trim()) {
      ElMessage.warning('请选择数据源并填写 SQL')
      return
    }

    if (!previewResult.value) {
      ElMessage.warning('请先点击「预览 SQL」按钮验证 SQL 并选择指标字段')
      return
    }

    if (!selectedMetricField.value) {
      ElMessage.warning('请从预览结果中选择一个指标值字段')
      return
    }

    payload = {
      ...buildCommonPayload(),
      type: form.type,
      schemaId: form.sqlSchemaId,
      tableName: '',
      tableIds: [],
      fieldIds: [],
      parentIds: [],
      measureType: '',
      expression: '',
      sqlConf: {
        sql: form.sqlText.trim(),
        conf: {
          metric: selectedMetricField.value,
          dimensions: autoDimensionFields.value.map(d => d.name),
          timeField: ''
        }
      },
      filterConfig: null,
      dateCondition: null,
      hasDateCondition: false
    }
  }

  try {
    submitting.value = true
    await createMetric(payload)
    ElMessage.success('指标已创建')
    router.push('/metrics/definitions')
  } finally {
    submitting.value = false
  }
}

const goBack = () => {
  router.push('/metrics/definitions')
}
</script>

<style scoped>
.create-page {
  display: grid;
  gap: 20px;
}

.preview-error {
  margin-bottom: 12px;
}

.preview-result {
  margin-top: 12px;
  padding: 12px;
  background: rgba(30, 41, 59, 0.4);
  border-radius: 8px;
}

.preview-result .section-label {
  font-size: 14px;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.preview-result .dimension-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.dimension-tag {
  margin-bottom: 0;
}

.text-muted {
  color: var(--text-secondary);
  font-size: 13px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.page-eyebrow {
  margin: 0 0 6px;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.page-header h2 {
  margin: 0 0 6px;
  font-size: 30px;
}

.page-header span {
  color: var(--text-secondary);
}

.panel-shell {
  display: grid;
  gap: 20px;
  padding: 24px;
  background: rgba(15, 23, 42, 0.9);
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 24px;
  box-shadow: var(--shadow-md);
}

.metric-form {
  display: grid;
  gap: 20px;
}

.form-section {
  padding: 18px;
  border: 1px solid var(--border-secondary);
  border-radius: 16px;
  background: linear-gradient(180deg, rgba(30, 41, 59, 0.82) 0%, rgba(15, 23, 42, 0.96) 100%);
}

.section-head {
  margin-bottom: 12px;
}

.section-head h3 {
  margin: 0 0 6px;
  font-size: 16px;
  color: var(--text-primary);
}


.inline-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.full-width {
  width: 100%;
}

.filter-list {
  display: grid;
  gap: 12px;
}

.filter-row {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr 1.6fr auto;
  gap: 10px;
  align-items: start;
}

.filter-value-shell {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.empty-value-text {
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--surface-secondary);
  color: var(--text-secondary);
  font-size: 13px;
}

.section-actions,
.page-actions {
  display: flex;
  gap: 12px;
}

.page-actions {
  justify-content: flex-end;
}

@media (max-width: 860px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .inline-grid,
  .filter-row {
    grid-template-columns: 1fr;
  }
}
</style>
