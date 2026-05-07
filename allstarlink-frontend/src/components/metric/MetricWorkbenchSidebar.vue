<template>
  <aside class="metric-sidebar">
    <div class="sidebar-head">
      <div>
        <p class="sidebar-eyebrow">Metric Workspace</p>
        <h2>指标工作台</h2>
      </div>
      <el-button type="primary" @click="$emit('create')">新建指标</el-button>
    </div>

    <div class="sidebar-filters tech-card">
      <el-input
        v-model="keyword"
        clearable
        placeholder="搜索指标名称"
        style="width: 50%"
      />
      <div class="filter-row">
        <el-select v-model="typeFilter" placeholder="指标类型" clearable>
          <el-option label="全部类型" value="" />
          <el-option label="原子指标" value="ATOMIC_METRICS" />
          <el-option label="派生指标" value="DERIVED_METRICS" />
          <el-option label="自定义 SQL" value="SQL_METRICS" />
        </el-select>
        <el-select v-model="statusFilter" placeholder="状态" clearable>
          <el-option label="全部状态" value="" />
          <el-option label="启用" value="1" />
          <el-option label="停用" value="0" />
        </el-select>
      </div>
    </div>

    <div class="sidebar-count">
      <span>共 {{ filteredMetrics.length }} 个指标</span>
      <span class="count-tip">本地工作台可直接演示 CRUD 与查询链路</span>
    </div>

    <div class="metric-list">
      <div
        v-for="metric in filteredMetrics"
        :key="metric.id"
        class="metric-item"
        :class="{ active: metric.id === selectedMetricId }"
        @click="$emit('select', metric.id)"
      >
        <div class="metric-item-main">
          <div class="metric-title-row">
            <strong>{{ metric.nameZh }}</strong>
            <el-tag size="small" :type="metric.status === 1 ? 'success' : 'info'">
              {{ metric.status === 1 ? '启用' : '停用' }}
            </el-tag>
          </div>
          <div class="metric-meta">
            <span>{{ typeLabelMap[metric.type] || metric.type }}</span>
            <span>{{ metric.tableName || 'SQL 结果集' }}</span>
          </div>
          <p class="metric-desc">{{ metric.description || '暂无指标说明' }}</p>
        </div>
        <div class="metric-actions" @click.stop>
          <el-button text type="primary" @click="$emit('edit', metric)">编辑</el-button>
          <el-button text type="danger" @click="$emit('remove', metric)">删除</el-button>
        </div>
      </div>
    </div>

    <div v-if="selectedMetric" class="selected-summary tech-card">
      <div class="summary-head">
        <h3>当前指标</h3>
        <span class="sync-badge" :class="selectedMetric.syncState">{{ syncTextMap[selectedMetric.syncState] || '本地' }}</span>
      </div>
      <strong class="summary-title">{{ selectedMetric.nameZh }}</strong>
      <p class="summary-desc">{{ selectedMetric.description || '暂无指标口径说明' }}</p>
      <div class="summary-grid">
        <div>
          <span>聚合方式</span>
          <strong>{{ selectedMetric.measureType || '-' }}</strong>
        </div>
        <div>
          <span>数据源</span>
          <strong>{{ selectedMetric.schemaId || '-' }}</strong>
        </div>
        <div>
          <span>来源表</span>
          <strong>{{ selectedMetric.tableName || 'SQL' }}</strong>
        </div>
        <div>
          <span>可选维度</span>
          <strong>{{ selectedMetric.dimensionOptions?.length || 0 }}</strong>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  metrics: {
    type: Array,
    default: () => []
  },
  selectedMetricId: {
    type: [String, Number],
    default: null
  },
  selectedMetric: {
    type: Object,
    default: null
  }
})

defineEmits(['create', 'select', 'edit', 'remove'])

const keyword = ref('')
const typeFilter = ref('')
const statusFilter = ref('')

const typeLabelMap = {
  ATOMIC_METRICS: '原子指标',
  DERIVED_METRICS: '派生指标',
  COMPOSITE_METRICS: '复合指标',
  SQL_METRICS: '自定义 SQL'
}

const syncTextMap = {
  synced: '已同步',
  local: '本地草稿'
}

const filteredMetrics = computed(() => {
  return props.metrics.filter((metric) => {
    const matchesKeyword = !keyword.value
      || metric.nameZh?.toLowerCase().includes(keyword.value.toLowerCase())
      || metric.name?.toLowerCase().includes(keyword.value.toLowerCase())
    const matchesType = !typeFilter.value || metric.type === typeFilter.value
    const matchesStatus = !statusFilter.value || String(metric.status) === statusFilter.value
    return matchesKeyword && matchesType && matchesStatus
  })
})
</script>

<style scoped>
.metric-sidebar {
  display: grid;
  gap: 16px;
}

.sidebar-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.sidebar-eyebrow {
  margin: 0 0 6px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.sidebar-head h2 {
  margin: 0;
  font-size: 26px;
  color: var(--text-primary);
}

.sidebar-filters {
  display: grid;
  gap: 12px;
  padding: 16px;
}

.filter-row {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.sidebar-count {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.count-tip {
  color: var(--text-disabled);
}

.metric-list {
  display: grid;
  gap: 12px;
  max-height: 560px;
  overflow: auto;
  padding-right: 4px;
}

.metric-item {
  width: 100%;
  border: 1px solid var(--border-secondary);
  border-radius: 16px;
  padding: 16px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96) 0%, rgba(248, 250, 252, 0.96) 100%);
  box-shadow: var(--shadow-sm);
  text-align: left;
  cursor: pointer;
  transition: all var(--duration-normal);
}

.metric-item:hover,
.metric-item.active {
  border-color: rgba(37, 99, 235, 0.35);
  box-shadow: var(--shadow-lg);
  transform: translateY(-2px);
}

.metric-item.active {
  background: linear-gradient(180deg, rgba(239, 246, 255, 0.96) 0%, rgba(255, 255, 255, 1) 100%);
}

.metric-item-main {
  display: grid;
  gap: 10px;
}

.metric-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.metric-title-row strong {
  font-size: 16px;
  color: var(--text-primary);
}

.metric-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--text-secondary);
}

.metric-desc {
  margin: 0;
  min-height: 36px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.metric-actions {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 8px;
}

.selected-summary {
  display: grid;
  gap: 14px;
  padding: 18px;
}

.summary-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.summary-head h3 {
  margin: 0;
  font-size: 15px;
  color: var(--text-secondary);
}

.sync-badge {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}

.sync-badge.synced {
  color: #166534;
  background: rgba(34, 197, 94, 0.12);
}

.sync-badge.local {
  color: #1d4ed8;
  background: rgba(37, 99, 235, 0.12);
}

.summary-title {
  font-size: 20px;
  color: var(--text-primary);
}

.summary-desc {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.6;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.summary-grid div {
  display: grid;
  gap: 4px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(248, 250, 252, 0.85);
}

.summary-grid span {
  font-size: 12px;
  color: var(--text-disabled);
}

.summary-grid strong {
  color: var(--text-primary);
}

@media (max-width: 1280px) {
  .sidebar-count {
    flex-direction: column;
  }
}
</style>
