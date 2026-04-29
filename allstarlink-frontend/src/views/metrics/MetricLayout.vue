<template>
  <section class="metric-layout">
    <aside class="metric-side-nav">
      <div class="side-nav-header">
        <p class="eyebrow">Metric Workspace</p>
        <h1>指标工作台</h1>
        <span>管理指标定义、指标卡与分析结果</span>
      </div>

      <nav class="side-nav-menu">
        <router-link to="/metrics/definitions" class="side-link" active-class="active">
          <strong>指标模块</strong>
          <span>指标定义列表、删改和分析入口</span>
        </router-link>
        <router-link to="/metrics/cards" class="side-link" active-class="active">
          <strong>指标卡模块</strong>
          <span>保存后的分析视图与默认配置</span>
        </router-link>
      </nav>
    </aside>

    <div class="metric-main-panel">
      <router-view />
    </div>
  </section>
</template>

<style scoped>
.metric-layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: calc(100vh - 128px);
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: 28px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.82);
  box-shadow: var(--shadow-lg);
}

.metric-side-nav {
  padding: 28px 20px;
  border-right: 1px solid rgba(148, 163, 184, 0.18);
  background:
    radial-gradient(circle at top left, rgba(37, 99, 235, 0.12), transparent 26%),
    linear-gradient(180deg, #0f172a 0%, #111827 100%);
}

.side-nav-header {
  display: grid;
  gap: 8px;
  margin-bottom: 24px;
}

.eyebrow {
  margin: 0;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: rgba(191, 219, 254, 0.92);
}

.side-nav-header h1 {
  margin: 0;
  color: #f8fafc;
  font-size: 28px;
}

.side-nav-header span {
  color: rgba(226, 232, 240, 0.72);
  line-height: 1.6;
  font-size: 13px;
}

.side-nav-menu {
  display: grid;
  gap: 12px;
}

.side-link {
  display: grid;
  gap: 4px;
  padding: 16px;
  border-radius: 18px;
  text-decoration: none;
  color: rgba(226, 232, 240, 0.82);
  transition: all var(--duration-normal);
}

.side-link strong {
  color: #f8fafc;
  font-size: 15px;
}

.side-link span {
  font-size: 12px;
  line-height: 1.5;
}

.side-link:hover {
  background: rgba(59, 130, 246, 0.14);
}

.side-link.active {
  background: linear-gradient(135deg, rgba(29, 78, 216, 0.92) 0%, rgba(37, 99, 235, 0.82) 100%);
  box-shadow: 0 12px 28px rgba(37, 99, 235, 0.22);
}

.metric-main-panel {
  padding: 24px;
  min-width: 0;
}

@media (max-width: 1024px) {
  .metric-layout {
    grid-template-columns: 1fr;
  }

  .metric-side-nav {
    border-right: none;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
  }
}
</style>
