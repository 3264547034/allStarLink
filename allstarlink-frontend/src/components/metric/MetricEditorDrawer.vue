<template>
  <el-drawer
    :model-value="visible"
    :title="mode === 'edit' ? '编辑指标' : '新建指标'"
    size="640px"
    @close="$emit('update:visible', false)"
  >
    <el-form label-position="top" class="metric-form">
      <div class="form-section">
        <div class="section-head">
          <h3>基础信息</h3>
          <p>基础信息只维护指标标识与说明，数据源、表和字段选择统一放入指标配置区。</p>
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
          <p>原子指标只能对应一个来源表和一个度量字段，数据源、表名和字段全部通过后端元数据接口选择。</p>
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
          <p>派生指标按单父原子指标定义收口：一个派生指标只能对应一个原子指标，数据源和来源表自动继承父原子指标。</p>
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

      <div v-if="form.type === 'SQL_METRICS'" class="form-section">
        <div class="section-head">
          <h3>SQL 配置</h3>
          <p>SQL 指标仅选择数据源并填写原始 SQL，维度、过滤和时间范围均由 SQL 自身控制。</p>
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

        <!-- 预览结果：字段映射 -->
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

    <template #footer>
      <div class="drawer-footer">
        <el-button @click="$emit('update:visible', false)">取消</el-button>
        <el-button type="primary" :loading="loading" @click="handleSubmit">保存指标</el-button>
      </div>
    </template>
  </el-drawer>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { listMetaFields, listMetaSchemas, listMetaTables } from '@/api/metaApi'
import { getMetricDetail, listMetrics, previewSql } from '@/api/metricApi'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  mode: {
    type: String,
    default: 'create'
  },
  metric: {
    type: Object,
    default: null
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:visible', 'submit'])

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
  sqlText: ''
})

const form = reactive(createEmptyForm())

const derivedSchemaLabel = computed(() => {
  if (!selectedParentMetric.value?.schemaId) {
    return ''
  }
  const matchedSchema = schemaOptions.value.find((item) => item.id === selectedParentMetric.value.schemaId)
  return matchedSchema ? displayMetaLabel(matchedSchema) : String(selectedParentMetric.value.schemaId)
})

const derivedTableLabel = computed(() => {
  return selectedParentMetric.value?.tableName || ''
})

watch(
  () => [props.visible, props.metric],
  async () => {
    if (!props.visible) {
      return
    }

    await bootstrapOptions()
    await fillForm(props.metric)
  },
  { immediate: true }
)

const bootstrapOptions = async () => {
  const [schemaResponse, atomicMetricResponse] = await Promise.all([
    listMetaSchemas({ pageNo: 1, pageSize: 500, status: 1 }),
    listMetrics({ pageNo: 1, pageSize: 500, type: 'ATOMIC_METRICS' })
  ])
  schemaOptions.value = schemaResponse.records || []
  atomicMetricOptions.value = atomicMetricResponse.records || []
}

const fillForm = async (metric) => {
  Object.assign(form, createEmptyForm())
  tableOptions.value = []
  fieldOptions.value = []
  selectedParentMetric.value = null

  if (!metric) {
    return
  }

  form.nameZh = metric.nameZh || ''
  form.name = metric.name || ''
  form.type = metric.type || 'ATOMIC_METRICS'
  form.description = metric.description || ''

  if (form.type === 'ATOMIC_METRICS') {
    form.atomicSchemaId = metric.schemaId ?? null
    form.atomicTableId = Array.isArray(metric.tableIds) ? (metric.tableIds[0] || null) : null
    form.atomicFieldId = Array.isArray(metric.fieldIds) ? (metric.fieldIds[0] || null) : null
    form.measureType = metric.measureType || 'SUM'
    if (form.atomicSchemaId) {
      await loadTables(form.atomicSchemaId)
    }
    if (form.atomicSchemaId && form.atomicTableId) {
      await loadFields(form.atomicSchemaId, form.atomicTableId)
    }
    return
  }

  if (form.type === 'DERIVED_METRICS') {
    form.derivedParentMetricId = Array.isArray(metric.parentIds) ? (metric.parentIds[0] || null) : null
    if (form.derivedParentMetricId) {
      selectedParentMetric.value = await getMetricDetail(form.derivedParentMetricId)
    }
    return
  }

  form.sqlSchemaId = metric.schemaId ?? null
  form.sqlText = metric.sqlConf?.sql || ''
  // 编辑模式下回填已选的指标字段
  // 回填 SQL 指标的指标字段
  if (metric.type === 'SQL_METRICS' && metric.sqlConf) {
    const conf = typeof metric.sqlConf === 'string'
      ? JSON.parse(metric.sqlConf).conf
      : metric.sqlConf.conf
    if (conf?.metric) {
      selectedMetricField.value = conf.metric
    }
  }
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
  fieldOptions.value = response.records || []
}

const displayMetaLabel = (item) => {
  return item?.nameZh || item?.tableComment || item?.columnComment || item?.name || ''
}

// SQL 预览：用户点击预览按钮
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
      // 自动选择第一个数值字段作为指标字段
      const numericCols = computedColumns.value.filter(c => c.numeric)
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

// 计算属性：预览结果中的列信息
const computedColumns = computed(() => {
  return previewResult.value?.columns || []
})

// 计算属性：数值类型列（可作为指标字段）
const numericColumns = computed(() => {
  return computedColumns.value.filter(c => c.numeric)
})

// 计算属性：自动归类的维度字段（用户未选为指标的字段）
const autoDimensionFields = computed(() => {
  return computedColumns.value.filter(c => c.name !== selectedMetricField.value)
})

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
}

const handleAtomicSchemaChange = async (schemaId) => {
  form.atomicTableId = null
  form.atomicFieldId = null
  fieldOptions.value = []
  await loadTables(schemaId)
}

const handleAtomicTableChange = async (tableId) => {
  form.atomicFieldId = null
  await loadFields(form.atomicSchemaId, tableId)
}

const handleDerivedParentChange = async (metricId) => {
  selectedParentMetric.value = metricId ? await getMetricDetail(metricId) : null
}

const handleSubmit = () => {
  if (!form.nameZh || !form.name) {
    ElMessage.warning('请先填写指标中英文名称')
    return
  }

  if (form.type === 'ATOMIC_METRICS') {
    if (!form.atomicSchemaId || !form.atomicTableId || !form.atomicFieldId) {
      ElMessage.warning('请完整选择数据源、来源表和指标字段')
      return
    }

    const selectedTable = tableOptions.value.find((item) => item.id === form.atomicTableId)
    emit('submit', {
      nameZh: form.nameZh.trim(),
      name: form.name.trim(),
      type: form.type,
      schemaId: form.atomicSchemaId,
      tableName: selectedTable?.name || '',
      description: form.description.trim(),
      tableIds: [form.atomicTableId],
      fieldIds: [form.atomicFieldId],
      parentIds: [],
      measureType: form.measureType,
      expression: '',
      sqlConf: null,
      filterConfig: null,
      dateCondition: null,
      hasDateCondition: false,
      status: 1
    })
    return
  }

  if (form.type === 'DERIVED_METRICS') {
    if (!form.derivedParentMetricId || !selectedParentMetric.value) {
      ElMessage.warning('请选择父原子指标')
      return
    }

    emit('submit', {
      nameZh: form.nameZh.trim(),
      name: form.name.trim(),
      type: form.type,
      schemaId: selectedParentMetric.value.schemaId,
      tableName: selectedParentMetric.value.tableName || '',
      description: form.description.trim(),
      tableIds: Array.isArray(selectedParentMetric.value.tableIds) ? selectedParentMetric.value.tableIds : [],
      fieldIds: [],
      parentIds: [form.derivedParentMetricId],
      measureType: '',
      expression: `metric_${form.derivedParentMetricId}`,
      sqlConf: null,
      filterConfig: null,
      dateCondition: null,
      hasDateCondition: false,
      status: 1
    })
    return
  }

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

  emit('submit', {
    nameZh: form.nameZh.trim(),
    name: form.name.trim(),
    type: form.type,
    schemaId: form.sqlSchemaId,
    tableName: '',
    description: form.description.trim(),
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
    hasDateCondition: false,
    status: 1
  })
}
</script>

<style scoped>
.metric-form {
  display: grid;
  gap: 20px;
  padding-bottom: 12px;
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

.section-head p {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.5;
}

.inline-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.full-width {
  width: 100%;
}

.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

:deep(.el-drawer) {
  background: rgba(15, 23, 42, 0.96);
  color: var(--text-primary);
}

:deep(.el-drawer__header) {
  margin-bottom: 0;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.18);
}

:deep(.el-drawer__title) {
  color: var(--text-primary);
}

:deep(.el-drawer__body) {
  background: rgba(2, 6, 23, 0.96);
  color: var(--text-primary);
}

:deep(.el-form-item__label) {
  color: var(--text-primary);
}

@media (max-width: 768px) {
  .inline-grid {
    grid-template-columns: 1fr;
  }
}
</style>
