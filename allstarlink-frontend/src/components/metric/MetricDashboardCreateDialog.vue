<template>
  <el-dialog
    :model-value="effectiveVisible"
    title="新建数据看板"
    width="440px"
    append-to-body
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
      <el-form-item label="看板名称" prop="title">
        <el-input
          v-model="form.title"
          placeholder="例如：月度运营看板"
          maxlength="100"
          show-word-limit
        />
      </el-form-item>
      <el-form-item label="描述（可选）">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="描述这个看板的用途"
          maxlength="512"
        />
      </el-form-item>
      <el-form-item>
        <el-checkbox v-model="form.defaultFlag">
          创建后设为默认看板
        </el-checkbox>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useMetricDashboardStore } from '@/stores/metricDashboardStore'

const props = defineProps({
  visible: Boolean,
  modelValue: Boolean
})
const effectiveVisible = computed(() => props.modelValue ?? props.visible ?? false)
const emit = defineEmits(['update:modelValue', 'created'])

const store = useMetricDashboardStore()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({
  title: '',
  description: '',
  defaultFlag: false
})

const rules = {
  title: [
    { required: true, message: '请输入看板名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度不超过 100 个字符', trigger: 'blur' }
  ]
}

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const dashboard = await store.createNewDashboard(form.title, {
      description: form.description,
      defaultFlag: form.defaultFlag ? 1 : 0
    })
    ElMessage.success('看板已创建')
    emit('created', dashboard)
    emit('update:modelValue', false)
    // 重置表单
    form.title = ''
    form.description = ''
    form.defaultFlag = false
  } finally {
    loading.value = false
  }
}

watch(() => props.visible ?? props.modelValue, (val) => {
  if (!val) {
    formRef.value?.resetFields()
    form.description = ''
    form.defaultFlag = false
  }
})
</script>