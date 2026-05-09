<template>
  <section class="meta-layout">
    <aside class="meta-side-nav">
      <div class="side-nav-header">
        <p class="eyebrow">Metadata Workspace</p>
        <h1>元数据管理</h1>
      </div>

      <nav class="side-nav-menu">
        <router-link to="/meta/schemas" class="side-link" active-class="active">
          <strong>数据源管理</strong>
        </router-link>
        <router-link to="/meta/tables" class="side-link" active-class="active">
          <strong>元数据表</strong>
        </router-link>
        <router-link to="/meta/fields" class="side-link" active-class="active">
          <strong>元数据字段</strong>
        </router-link>
      </nav>
    </aside>

    <div class="meta-main-panel">
      <router-view />
    </div>
  </section>
</template>

<style scoped>
.meta-layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: calc(100vh - 128px);
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: 28px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.82);
  box-shadow: var(--shadow-lg);
}

.meta-side-nav {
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

.side-nav-header span {
  color: var(--text-secondary);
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
  color: var(--text-secondary);
  transition: all var(--duration-normal);
}

.side-link strong {
  color: var(--text-primary);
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

.meta-main-panel {
  padding: 24px;
  min-width: 0;
}

@media (max-width: 1024px) {
  .meta-layout {
    grid-template-columns: 1fr;
  }

  .meta-side-nav {
    border-right: none;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
  }
}
</style>
