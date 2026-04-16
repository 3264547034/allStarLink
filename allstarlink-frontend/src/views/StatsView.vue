<template>
  <div class="stats-overview-page">
    <div class="page-header">
      <h2>统计概览</h2>
      <p>
        当前阶段先展示后端已提供的总体统计和三种数据源基础信息，作为后续地图、趋势分析和专题统计的基础页面。
      </p>
    </div>

    <dashboard-view />
  </div>
</template>

<script setup>
import DashboardView from './DashboardView.vue'
</script>

<style scoped>
.stats-overview-page {
  display: grid;
  gap: 16px;
}

.page-header {
  padding: 0 20px;
}

.page-header h2 {
  margin: 0 0 8px;
  font-size: 28px;
  color: #303133;
}

.page-header p {
  margin: 0;
  color: #606266;
  line-height: 1.7;
}

@media (max-width: 768px) {
  .page-header {
    padding: 0 10px;
  }

  .page-header h2 {
    font-size: 24px;
  }
}
</style>
