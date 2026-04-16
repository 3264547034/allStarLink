<template>
  <div class="nodes-container">
    <div class="page-header">
      <h2 class="page-title">节点查询</h2>
      <p class="page-description">当前已接入 AllStarLink、AREDN、BrandMeister 三类节点基础信息查询能力。</p>
    </div>

    <node-list-table />
  </div>
</template>

<script setup>
import NodeListTable from '@/components/NodeListTable.vue'
</script>

<style scoped>
.nodes-container {
  padding: 0 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 24px;
  margin: 0 0 8px;
  color: #303133;
}

.page-description {
  margin: 0;
  color: #909399;
}
</style>
