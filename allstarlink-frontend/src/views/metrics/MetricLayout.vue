<template>
  <section class="metric-layout">
    <aside class="metric-side-nav">
      <div class="side-nav-header">
        <p class="eyebrow">Metric Workspace</p>
        <h1>指标工作台</h1>
      </div>

      <nav class="side-nav-menu">
        <router-link to="/metrics/definitions" class="side-link" active-class="active">
          <strong>指标模块</strong>
        </router-link>
        <router-link to="/metrics/cards" class="side-link" active-class="active">
          <strong>指标卡模块</strong>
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
  background: rgba(255, 255, 255, 0.92);
  box-shadow: var(--shadow-lg);
}

.metric-side-nav {
  padding: 28px 20px;
  border-right: 1px solid rgba(148, 163, 184, 0.18);
  background:
    radial-gradient(circle at top left, rgba(37, 99, 235, 0.08), transparent 26%),
    linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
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
  color: var(--text-secondary);
}

.side-nav-header h1 {
  margin: 0;
  color: var(--text-primary);
  font-size: 28px;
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
  color: var(--text-secondary);
  transition: all var(--duration-normal);
}

.side-link strong {
  color: var(--text-primary);
  font-size: 15px;
}

.side-link:hover {
  background: rgba(59, 130, 246, 0.14);
}

.side-link.active {
  background: linear-gradient(135deg, rgba(29, 78, 216, 0.92) 0%, rgba(37, 99, 235, 0.82) 100%);
  box-shadow: 0 12px 28px rgba(37, 99, 235, 0.22);
}

.metric-main-panel {
  display: flex;
  flex-direction: column;
  padding: 24px;
  min-width: 0;
  min-height: 0;
  background: transparent;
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
