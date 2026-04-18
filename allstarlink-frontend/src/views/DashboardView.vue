<template>
  <div class="dashboard">
    <div class="page-header">
      <h1>全球无线电节点洞察平台</h1>
      <p class="header-description">
        首页先聚焦 AllStarLink 历史地图与全局概览，节点查询、统计和后续拓扑分析逐步补齐。
      </p>
    </div>

    <div class="overview-cards">
      <el-row :gutter="20">
        <el-col :xs="12" :sm="12" :md="6">
          <stats-card title="总节点数" :count="statsOverview.totalNodes || 0" icon="N" color="#409EFF" />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <stats-card title="在线节点" :count="statsOverview.onlineNodes || 0" icon="O" color="#67C23A" />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <stats-card title="可映射节点" :count="statsOverview.mappableNodes || 0" icon="M" color="#E6A23C" />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <stats-card title="数据源数量" :count="statsOverview.dataSourceCount || 0" icon="S" color="#F56C6C" />
        </el-col>
      </el-row>
    </div>

    <home-history-map />

    <el-card shadow="hover" class="datasource-card">
      <template #header>
        <div class="card-header">
          <span>数据源概览</span>
          <el-button type="primary" link @click="loadDashboardData" :disabled="loading">
            刷新
          </el-button>
        </div>
      </template>

      <el-row :gutter="16" v-loading="loading">
        <el-col v-for="item in dataSources" :key="item.source" :xs="24" :sm="12" :md="8">
          <div class="datasource-item">
            <div class="datasource-head">
              <h3>{{ sourceLabel(item.source) }}</h3>
              <el-tag :type="statusTag(item.status)">{{ item.status || 'UNKNOWN' }}</el-tag>
            </div>
            <div class="datasource-metrics">
              <div class="metric-row">
                <span>总节点数</span>
                <strong>{{ item.totalNodes ?? 0 }}</strong>
              </div>
              <div class="metric-row">
                <span>在线节点数</span>
                <strong>{{ item.onlineNodes ?? 0 }}</strong>
              </div>
              <div class="metric-row">
                <span>最近同步</span>
                <strong>{{ formatDateTime(item.lastSyncTime) }}</strong>
              </div>
            </div>
            <p class="datasource-message">{{ item.message || '暂无补充说明' }}</p>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <div class="entry-section">
      <el-card shadow="hover">
        <template #header>
          <span>节点查询入口</span>
        </template>
        <p class="entry-text">
          当前首页先提供历史地图与基础概览，完整节点筛选、详情与统计能力仍然保留在节点页面中。
        </p>
        <router-link to="/nodes" class="entry-link">进入节点查询</router-link>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElButton, ElCard, ElCol, ElMessage, ElRow, ElTag } from 'element-plus'
import StatsCard from '@/components/StatsCard.vue'
import HomeHistoryMap from '@/components/home/HomeHistoryMap.vue'
import { getDataSourceOverview, getStatsOverview } from '@/api/nodeApi'

const loading = ref(false)
const dataSources = ref([])
const statsOverview = reactive({
  totalNodes: 0,
  onlineNodes: 0,
  mappableNodes: 0,
  dataSourceCount: 0
})

const loadDashboardData = async () => {
  try {
    loading.value = true
    const [stats, sources] = await Promise.all([
      getStatsOverview(),
      getDataSourceOverview()
    ])

    Object.assign(statsOverview, stats || {})
    dataSources.value = Array.isArray(sources) ? sources : []
  } catch (error) {
    console.error('加载首页数据失败:', error)
    ElMessage.error(error.message || '加载首页数据失败')
  } finally {
    loading.value = false
  }
}

const sourceLabel = (source) => {
  const labelMap = {
    ALLSTARLINK: 'AllStarLink',
    AREDN: 'AREDN',
    BRANDMEISTER: 'BrandMeister'
  }

  return labelMap[source] || source || '-'
}

const statusTag = (status) => {
  switch (status) {
    case 'SUCCESS':
      return 'success'
    case 'FAILED':
      return 'danger'
    case 'RUNNING':
      return 'warning'
    default:
      return 'info'
  }
}

const formatDateTime = (dateStr) => {
  if (!dateStr) {
    return '-'
  }

  try {
    return new Date(dateStr).toLocaleString('zh-CN')
  } catch (error) {
    return dateStr
  }
}

onMounted(() => {
  loadDashboardData()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  text-align: center;
  margin-bottom: 30px;
}

.page-header h1 {
  margin: 0 0 10px;
  font-size: 32px;
  color: var(--text-primary);
}

.header-description {
  margin: 0;
  color: #606266;
}

.overview-cards {
  margin-bottom: 24px;
}

.datasource-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.datasource-item {
  height: 100%;
  padding: 18px;
  border: 1px solid var(--border-secondary);
  border-radius: 10px;
  background: #ffffff;
  box-shadow: var(--shadow-sm);
}

.datasource-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.datasource-head h3 {
  margin: 0;
  font-size: 18px;
}

.datasource-metrics {
  display: grid;
  gap: 10px;
  margin-bottom: 12px;
}

.metric-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  color: #606266;
}

.metric-row strong {
  color: #303133;
}

.datasource-message {
  margin: 0;
  color: #909399;
  font-size: 13px;
  line-height: 1.5;
}

.entry-section .entry-text {
  color: #606266;
  line-height: 1.7;
}

.entry-link {
  display: inline-block;
  margin-top: 12px;
  color: var(--primary-color);
  text-decoration: none;
  font-weight: 600;
}

@media (max-width: 768px) {
  .dashboard {
    padding: 10px;
  }

  .page-header h1 {
    font-size: 24px;
  }
}
</style>
