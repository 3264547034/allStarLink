<template>
  <div class="about-page">
    <div class="page-header">
      <h2>关于平台</h2>
    </div>
  </div>
</template>

<style scoped>
.about-page {
  display: grid;
  gap: 20px;
  padding: 0 20px;
}

.page-header h2 {
  margin: 0 0 8px;
  font-size: 28px;
  color: #303133;
}

@media (max-width: 768px) {
  .about-page {
    padding: 0 10px;
  }

  .page-header h2 {
    font-size: 24px;
  }
}
</style>
