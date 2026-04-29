<template>
  <section class="analysis-panel tech-card">
    <div class="panel-head">
      <div>
        <p class="panel-eyebrow">Analysis Setup</p>
        <h3>分析配置</h3>
      </div>
      <el-tag :type="metric.type === 'SQL_METRICS' ? 'warning' : 'primary'">
        {{ metricTypeLabel }}
      </el-tag>
    </div>

    <div class="metric-summary">
      <div class="summary-primary">
        <strong>{{ metric.nameZh }}</strong>
        <span>{{ metric.name }}</span>
      </div>
      <p>{{ metric.description || '暂无指标描述' }}</p>
      <div class="summary-tags">
        <span>数据源 {{ metric.schemaId || '-' }}</span>
        <span>{{ metric.tableName || 'SQL 结果集' }}</span>
        <span v-if="metric.measureType">{{ metric.measureType }}</span>
      </div>
    </div>

    <div v-if="metric.type !== 'SQL_METRICS'" class="config-grid">
      <div class="config-block">
        <label>分析维度</label>
        <el-select
          v-model="analysisState.dimensionFieldIds"
          class="full-width"
          multiple
          collapse-tags
          collapse-tags-tooltip
          :multiple-limit="2"
          placeholder="选择 0~2 个维度"
        >
          <el-option
            v-for="dimension in metric.dimensionOptions || []"
            :key="dimension.id"
            :label="`${dimension.label} (${dimension.key})`"
            :value="dimension.id"
          />
        </el-select>
      </div>
    </div>

    <div v-else class="sql-notice">
      <strong>SQL 指标说明</strong>
      <p>当前查询不会叠加维度、过滤和时间条件，页面仅负责选择展示方式并渲染 SQL 返回结果。</p>
    </div>

    <div class="config-block">
      <label>展示形式</label>
      <el-radio-group v-model="analysisState.displayType" class="display-switch">
        <el-radio-button label="table">表格</el-radio-button>
        <el-radio-button label="metric">指标卡</el-radio-button>
        <el-radio-button label="line">折线图</el-radio-button>
      </el-radio-group>
    </div>

    <div v-if="analysisState.displayType === 'table'" class="config-block">
      <div class="config-headline">
        <label>表格配置 source_config</label>
        <el-button text type="primary" @click="$emit('save-source-config')">保存为默认配置</el-button>
      </div>
      <el-input
        v-model="analysisState.sourceConfig"
        type="textarea"
        :rows="9"
        placeholder="表格展示配置 JSON"
      />
    </div>

    <div v-if="analysisState.drillPath.length" class="config-block">
      <div class="config-headline">
        <label>钻取路径</label>
        <el-button text @click="$emit('clear-drill')">清空</el-button>
      </div>
      <div class="drill-path">
        <button
          v-for="(item, index) in analysisState.drillPath"
          :key="`${item.key}-${item.value}-${index}`"
          type="button"
          class="drill-chip"
          @click="$emit('rollback-drill', index)"
        >
          {{ item.label }} = {{ item.value }}
        </button>
      </div>
    </div>

    <div class="panel-actions">
      <el-button :loading="loading" type="primary" @click="$emit('query')">查询</el-button>
      <el-button @click="$emit('reset')">重置</el-button>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  metric: {
    type: Object,
    required: true
  },
  analysisState: {
    type: Object,
    required: true
  },
  loading: {
    type: Boolean,
    default: false
  }
})

defineEmits(['query', 'reset', 'save-source-config', 'clear-drill', 'rollback-drill'])

const metricTypeLabel = computed(() => {
  const labelMap = {
    ATOMIC_METRICS: '原子指标',
    DERIVED_METRICS: '派生指标',
    COMPOSITE_METRICS: '复合指标',
    SQL_METRICS: '自定义 SQL'
  }
  return labelMap[props.metric.type] || props.metric.type
})
</script>

<style scoped>
.analysis-panel {
  display: grid;
  gap: 18px;
  padding: 24px;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.panel-eyebrow {
  margin: 0 0 6px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--primary-color);
}

.panel-head h3 {
  margin: 0;
  font-size: 24px;
  color: var(--text-primary);
}

.metric-summary {
  display: grid;
  gap: 10px;
  padding: 18px;
  border-radius: 18px;
  background:
    radial-gradient(circle at top right, rgba(96, 165, 250, 0.18), transparent 36%),
    linear-gradient(180deg, rgba(248, 250, 252, 0.9) 0%, rgba(255, 255, 255, 1) 100%);
  border: 1px solid rgba(37, 99, 235, 0.12);
}

.summary-primary {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.summary-primary strong {
  font-size: 22px;
  color: var(--text-primary);
}

.summary-primary span,
.metric-summary p {
  margin: 0;
  color: var(--text-secondary);
}

.summary-tags {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.summary-tags span {
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid var(--border-secondary);
  color: var(--text-secondary);
  font-size: 12px;
}

.config-grid,
.config-block {
  display: grid;
  gap: 10px;
}

.config-block label {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.full-width {
  width: 100%;
}

.display-switch {
  justify-content: flex-start;
}

.config-headline {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.sql-notice {
  display: grid;
  gap: 8px;
  padding: 16px 18px;
  border-radius: 16px;
  border: 1px solid rgba(217, 119, 6, 0.2);
  background: rgba(255, 251, 235, 0.92);
}

.sql-notice strong {
  color: #92400e;
}

.sql-notice p {
  margin: 0;
  color: #b45309;
  line-height: 1.6;
}

.drill-path {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.drill-chip {
  border: 1px solid rgba(37, 99, 235, 0.16);
  border-radius: 999px;
  padding: 8px 14px;
  background: rgba(239, 246, 255, 0.9);
  color: var(--primary-dark);
  cursor: pointer;
  transition: all var(--duration-normal);
}

.drill-chip:hover {
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

.panel-actions {
  display: flex;
  gap: 12px;
}

@media (max-width: 768px) {
  .panel-head,
  .config-headline {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
