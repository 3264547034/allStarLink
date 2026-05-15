<template>
  <div class="dashboard">
    <div class="page-header">
      <h1>全球无线电节点洞察平台</h1>
    </div>

    <el-row :gutter="20" class="ds-row">
      <el-col v-for="(item, index) in dataSources" :key="item.source" :xs="12" :sm="12" :md="8">
        <div class="ds-card" :style="cardStyle(index)">
          <div class="ds-icon">{{ dsInitials[index] }}</div>
          <div class="ds-content">
            <p class="ds-title">{{ SOURCE_LABEL_MAP[item.source] || item.source }}</p>
            <div class="ds-metrics">
              <div class="ds-metric">
                <span class="ds-label">总节点</span>
                <span class="ds-value">{{ item.totalNodes ?? 0 }}</span>
              </div>
              <span class="ds-divider"></span>
              <div class="ds-metric">
                <span class="ds-label">在线节点</span>
                <span class="ds-value">{{ item.onlineNodes ?? 0 }}</span>
              </div>
              <span class="ds-divider"></span>
              <div class="ds-metric">
                <span class="ds-label">在线率</span>
                <span class="ds-value">{{ formatRate(item.onlineRate) }}</span>
              </div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <home-history-map />

  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElCol, ElMessage, ElRow } from 'element-plus'
import HomeHistoryMap from '@/components/home/HomeHistoryMap.vue'
import { getNodeDataSourceOverview } from '@/api/nodeApi'

const dataSources = ref([])

const DS_COLORS = [
  { primary: '#2563EB', secondary: '#60A5FA' },
  { primary: '#16A34A', secondary: '#4ADE80' },
  { primary: '#D97706', secondary: '#FBBF24' }
]

const dsInitials = ['A', 'A', 'B']

const SOURCE_LABEL_MAP = {
  ALLSTARLINK: 'AllStarLink',
  AREDN: 'AREDN',
  BRANDMEISTER: 'BrandMeister'
}

const cardStyle = (index) => {
  const c = DS_COLORS[index] || DS_COLORS[0]
  return {
    '--ds-primary': c.primary,
    '--ds-secondary': c.secondary
  }
}

const loadDashboardData = async () => {
  try {
    const sources = await getNodeDataSourceOverview()
    dataSources.value = Array.isArray(sources) ? sources : []
  } catch (error) {
    console.error('加载首页数据失败:', error)
    ElMessage.error(error.message || '加载首页数据失败')
  }
}

const formatRate = (rate) => {
  if (rate == null || typeof rate !== 'number') return '-'
  return (rate * 100).toFixed(2) + '%'
}

onMounted(() => {
  loadDashboardData()
})
</script>

<style scoped>
.dashboard {
  width: 100%;
  max-width: none;
  padding: 24px 32px 40px;
  margin: 0;
}

.page-header {
  text-align: left;
  margin-bottom: 28px;
}

.page-header h1 {
  margin: 0 0 10px;
  font-size: 34px;
  color: var(--text-primary);
}

.ds-row {
  margin-bottom: 28px;
}

.ds-card {
  display: flex;
  align-items: center;
  gap: 18px;
  height: 100%;
  padding: 20px;
  border: 1px solid var(--border-secondary);
  border-radius: var(--radius-lg);
  background: var(--bg-card);
  box-shadow: var(--shadow-md);
  transition: transform var(--duration-normal), box-shadow var(--duration-normal), border-color var(--duration-normal);
}

.ds-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-primary);
  box-shadow: var(--shadow-lg);
}

.ds-icon {
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-size: 24px;
  font-weight: 700;
  flex-shrink: 0;
  background: linear-gradient(135deg, var(--ds-primary) 0%, var(--ds-secondary) 100%);
}

.ds-content {
  flex: 1;
  min-width: 0;
}

.ds-title {
  margin: 0 0 10px;
  color: var(--text-secondary);
  font-size: 14px;
}

.ds-metrics {
  display: flex;
  align-items: center;
  gap: 0;
}

.ds-metric {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.ds-label {
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.ds-value {
  font-size: 24px;
  line-height: 1.2;
  font-weight: 700;
  color: var(--text-primary);
  font-family: var(--font-mono);
}

.ds-divider {
  display: block;
  width: 1px;
  height: 36px;
  margin: 0 12px;
  background: var(--border-secondary);
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .dashboard {
    padding: 12px 12px 24px;
  }

  .page-header h1 {
    font-size: 24px;
  }
}
</style>
