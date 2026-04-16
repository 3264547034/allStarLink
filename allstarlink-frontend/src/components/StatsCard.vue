<template>
  <div class="stats-card">
    <div class="card-icon" :style="{ background: iconGradient }">
      <i :class="icon"></i>
    </div>

    <div class="card-content">
      <p class="card-title">{{ title }}</p>
      <div class="card-count">
        <span v-if="isPercentage" class="count-value">{{ formatPercentage(count) }}</span>
        <span v-else class="count-value">{{ formatCount(count) }}</span>
        <span v-if="suffix" class="card-suffix">{{ suffix }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: {
    type: String,
    required: true
  },
  count: {
    type: [Number, String],
    required: true
  },
  icon: {
    type: String,
    default: 'el-icon-data-line'
  },
  color: {
    type: String,
    default: '#2563EB'
  },
  isPercentage: {
    type: Boolean,
    default: false
  },
  suffix: {
    type: String,
    default: ''
  }
})

const colorMap = {
  '#409EFF': { primary: '#2563EB', secondary: '#60A5FA' },
  '#67C23A': { primary: '#16A34A', secondary: '#4ADE80' },
  '#E6A23C': { primary: '#D97706', secondary: '#FBBF24' },
  '#F56C6C': { primary: '#DC2626', secondary: '#F87171' },
  '#909399': { primary: '#64748B', secondary: '#94A3B8' },
  '#722ED1': { primary: '#2563EB', secondary: '#93C5FD' },
  '#13C2C2': { primary: '#0891B2', secondary: '#67E8F9' }
}

const iconGradient = computed(() => {
  const colors = colorMap[props.color] || { primary: props.color, secondary: '#93C5FD' }
  return `linear-gradient(135deg, ${colors.primary} 0%, ${colors.secondary} 100%)`
})

const formatCount = (count) => {
  if (typeof count !== 'number') {
    return count
  }

  if (count >= 1000000) {
    return (count / 1000000).toFixed(2) + 'M'
  }

  if (count >= 1000) {
    return (count / 1000).toFixed(2) + 'K'
  }

  return count.toLocaleString()
}

const formatPercentage = (value) => {
  if (typeof value !== 'number') {
    return value
  }

  return value.toFixed(2) + '%'
}
</script>

<style scoped>
.stats-card {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 20px;
  border: 1px solid var(--border-secondary);
  border-radius: var(--radius-lg);
  background: var(--bg-card);
  box-shadow: var(--shadow-md);
  transition: transform var(--duration-normal), box-shadow var(--duration-normal), border-color var(--duration-normal);
}

.stats-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-primary);
  box-shadow: var(--shadow-lg);
}

.card-icon {
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-size: 24px;
  flex-shrink: 0;
}

.card-content {
  min-width: 0;
}

.card-title {
  margin: 0 0 8px;
  color: var(--text-secondary);
  font-size: 14px;
}

.card-count {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.count-value {
  font-size: 30px;
  line-height: 1;
  font-weight: 700;
  color: var(--text-primary);
  font-family: var(--font-mono);
}

.card-suffix {
  color: var(--text-secondary);
  font-size: 14px;
}

@media (max-width: 768px) {
  .stats-card {
    padding: 16px;
  }

  .card-icon {
    width: 56px;
    height: 56px;
    font-size: 20px;
  }

  .count-value {
    font-size: 26px;
  }
}
</style>
