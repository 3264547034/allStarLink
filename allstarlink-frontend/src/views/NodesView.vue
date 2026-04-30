<template>
  <div class="nodes-container">
    <div class="page-header">
      <h2 class="page-title">节点查询</h2>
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

</style>
