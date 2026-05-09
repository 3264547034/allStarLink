<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand-block">
        <span class="brand-badge">ASL</span>
        <div class="brand-copy">
          <strong>AllStarLink Console</strong>
          <span>节点、统计、指标与元数据统一工作台</span>
        </div>
      </div>

      <nav class="top-nav">
        <router-link to="/" active-class="active" exact-active-class="active">首页</router-link>
        <router-link to="/nodes" active-class="active">节点查询</router-link>
        <router-link to="/metrics/definitions" active-class="active">指标概览</router-link>
        <router-link to="/data-dashboard" active-class="active">数据看板</router-link>
        <router-link to="/meta/schemas" active-class="active">元数据管理</router-link>
        <router-link to="/about" active-class="active">关于</router-link>
      </nav>
    </header>

    <main class="main-shell">
      <div :class="['content-shell', { 'is-fluid': isFluidLayout }]">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const isFluidLayout = computed(() => route.matched.some((item) => item.meta?.fullWidth))
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  background: #ffffff;
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 14px 24px;
  border-bottom: 1px solid #e8e8e8;
  background: #ffffff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.brand-block {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.brand-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  background: linear-gradient(135deg, #2563eb 0%, #60a5fa 100%);
  color: #ffffff;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.brand-copy {
  display: grid;
  gap: 2px;
}

.brand-copy strong {
  color: #1f1f1f;
  font-size: 16px;
  font-weight: 700;
}

.brand-copy span {
  color: #595959;
  font-size: 12px;
}

.top-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.top-nav a {
  padding: 10px 14px;
  border-radius: 12px;
  color: #595959;
  text-decoration: none;
  transition: all var(--duration-normal);
}

.top-nav a:hover {
  background: #f5f5f5;
  color: #1f1f1f;
}

.top-nav a.active {
  background: #e6f4ff;
  color: #2563eb;
  font-weight: 600;
}

.main-shell {
  padding: 24px;
}

.content-shell {
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
}

.content-shell.is-fluid {
  width: 100%;
  max-width: none;
  margin: 0;
}

@media (max-width: 900px) {
  .app-header {
    flex-direction: column;
    align-items: stretch;
  }

  .top-nav {
    width: 100%;
  }
}

@media (max-width: 640px) {
  .main-shell {
    padding: 16px;
  }

  .top-nav a {
    padding: 8px 10px;
    font-size: 14px;
  }
}
</style>
