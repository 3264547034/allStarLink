<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="500px"
    @close="handleClose"
  >
    <div v-if="loading" class="loading-container">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载中...</span>
    </div>

    <div v-else-if="nodeInfo" class="node-info-content">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="节点ID">
          {{ nodeInfo.nodeId }}
        </el-descriptions-item>

        <el-descriptions-item label="呼号" v-if="nodeInfo.callsign">
          {{ nodeInfo.callsign }}
        </el-descriptions-item>

        <el-descriptions-item label="节点名称" v-if="nodeInfo.nodeName">
          {{ nodeInfo.nodeName }}
        </el-descriptions-item>

        <el-descriptions-item label="位置" v-if="nodeInfo.location">
          {{ nodeInfo.location }}
        </el-descriptions-item>

        <el-descriptions-item label="国家" v-if="nodeInfo.country">
          {{ nodeInfo.country }}
        </el-descriptions-item>

        <el-descriptions-item label="坐标" v-if="nodeInfo.latitude && nodeInfo.longitude">
          {{ nodeInfo.latitude.toFixed(4) }}, {{ nodeInfo.longitude.toFixed(4) }}
        </el-descriptions-item>

        <el-descriptions-item label="频率" v-if="nodeInfo.frequency">
          {{ nodeInfo.frequency }}
        </el-descriptions-item>

        <el-descriptions-item label="亚音频" v-if="nodeInfo.tone">
          {{ nodeInfo.tone }}
        </el-descriptions-item>

        <el-descriptions-item label="当前连接数" v-if="nodeInfo.connections !== null && nodeInfo.connections !== undefined">
          <el-tag type="success">{{ nodeInfo.connections }}</el-tag>
        </el-descriptions-item>

        <el-descriptions-item label="最后在线" v-if="nodeInfo.lastSeen">
          {{ nodeInfo.lastSeen }}
        </el-descriptions-item>

        <el-descriptions-item label="运行时长" v-if="nodeInfo.uptime">
          {{ nodeInfo.uptime }}
        </el-descriptions-item>

        <el-descriptions-item label="硬件类型" v-if="nodeInfo.hardware">
          {{ nodeInfo.hardware }}
        </el-descriptions-item>

        <el-descriptions-item label="所属组织" v-if="nodeInfo.affiliation">
          {{ nodeInfo.affiliation }}
        </el-descriptions-item>

        <el-descriptions-item label="总按键次数" v-if="nodeInfo.totalKeyups">
          {{ nodeInfo.totalKeyups.toLocaleString() }}
        </el-descriptions-item>

        <el-descriptions-item label="总发射时长" v-if="nodeInfo.totalTxTime">
          {{ formatTxTime(nodeInfo.totalTxTime) }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <div v-else class="error-container">
      <el-empty description="无法加载节点信息" />
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { getNodeInfo } from '@/api/nodeApi'

const visible = ref(false)
const loading = ref(false)
const nodeInfo = ref(null)
const currentSource = ref('')
const currentNodeId = ref('')

const dialogTitle = computed(() => {
  if (nodeInfo.value) {
    return `节点详情 - ${nodeInfo.value.callsign || nodeInfo.value.nodeId}`
  }
  return '节点详情'
})

/**
 * 打开节点信息弹窗
 * @param {string} source - 数据源
 * @param {string} nodeId - 节点ID
 */
const open = async (source, nodeId) => {
  visible.value = true
  loading.value = true
  nodeInfo.value = null
  currentSource.value = source
  currentNodeId.value = nodeId

  try {
    const data = await getNodeInfo(source, nodeId)
    nodeInfo.value = data
  } catch (error) {
    console.error('获取节点信息失败:', error)
    ElMessage.error(error.message || '获取节点信息失败')
  } finally {
    loading.value = false
  }
}

/**
 * 关闭弹窗
 */
const handleClose = () => {
  visible.value = false
  nodeInfo.value = null
}

/**
 * 格式化发射时长
 * @param {number} seconds - 秒数
 * @returns {string} 格式化后的字符串
 */
const formatTxTime = (seconds) => {
  if (!seconds) return '0秒'

  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60

  const parts = []
  if (hours > 0) parts.push(`${hours}小时`)
  if (minutes > 0) parts.push(`${minutes}分钟`)
  if (secs > 0 || parts.length === 0) parts.push(`${secs}秒`)

  return parts.join(' ')
}

defineExpose({
  open
})
</script>

<style scoped>
.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 0;
  gap: 12px;
}

.loading-container .el-icon {
  font-size: 32px;
  color: var(--el-color-primary);
}

.node-info-content {
  max-height: 500px;
  overflow-y: auto;
}

.error-container {
  padding: 20px 0;
}
</style>
