<template>
  <el-dialog
    :model-value="visible"
    :title="mode === 'edit' ? '编辑指标卡' : '另存为指标卡'"
    width="520px"
    @close="$emit('update:visible', false)"
  >
    <el-form label-position="top" class="metric-card-form">
      <el-form-item label="指标卡中文名">
        <el-input v-model="form.nameZh" placeholder="例如：交易金额按渠道趋势" />
      </el-form-item>
      <el-form-item label="指标卡英文名">
        <el-input v-model="form.name" placeholder="例如：gmv_by_channel_trend" />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="3" placeholder="说明默认分析视角或适用场景" />
      </el-form-item>
      <el-form-item label="状态">
        <el-radio-group v-model="form.status">
          <el-radio :label="1">启用</el-radio>
          <el-radio :label="0">停用</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="$emit('update:visible', false)">取消</el-button>
        <el-button type="primary" :loading="loading" @click="handleSubmit">
          {{ mode === 'edit' ? '更新指标卡' : '保存指标卡' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  loading: {
    type: Boolean,
    default: false
  },
  mode: {
    type: String,
    default: 'create'
  },
  initialValue: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:visible', 'submit'])

const createEmptyForm = () => ({
  name: '',
  nameZh: '',
  description: '',
  status: 1
})

const form = reactive(createEmptyForm())

watch(
  () => [props.visible, props.initialValue],
  () => {
    if (!props.visible) {
      return
    }

    Object.assign(form, createEmptyForm(), {
      name: props.initialValue?.name || '',
      nameZh: props.initialValue?.nameZh || '',
      description: props.initialValue?.description || '',
      status: props.initialValue?.status ?? 1
    })
  },
  { immediate: true }
)

const handleSubmit = () => {
  if (!form.name || !form.nameZh) {
    ElMessage.warning('请填写指标卡中英文名称')
    return
  }

  emit('submit', {
    name: form.name.trim(),
    nameZh: form.nameZh.trim(),
    description: form.description.trim(),
    status: form.status
  })
}
</script>

<style scoped>
.metric-card-form {
  display: grid;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
