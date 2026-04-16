<template>
  <div class="about-page">
    <div class="page-header">
      <h2>关于平台</h2>
      <p>
        当前前端基于原有 Vue 3 项目做增量改造，优先落地 AllStarLink、AREDN、BrandMeister
        三种数据源的基础查询和总览展示能力。
      </p>
    </div>

    <el-row :gutter="20" class="info-grid">
      <el-col :xs="24" :md="12">
        <el-card shadow="hover" class="info-card">
          <template #header>
            <span>当前范围</span>
          </template>
          <ul class="plain-list">
            <li>首页展示总体统计和三数据源运行概览。</li>
            <li>节点查询页支持按数据源切换、筛选、分页和详情查看。</li>
            <li>统计概览页复用当前已落地的总览接口能力。</li>
          </ul>
        </el-card>
      </el-col>

      <el-col :xs="24" :md="12">
        <el-card shadow="hover" class="info-card">
          <template #header>
            <span>技术栈</span>
          </template>
          <ul class="plain-list">
            <li>前端：Vue 3、Vite、Element Plus、Vue Router、Pinia。</li>
            <li>接口接入：Axios，统一代理到 `/api/v1/*` 新后端接口。</li>
            <li>后端协同：围绕节点基础查询模块逐步补齐地图和统计能力。</li>
          </ul>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="hover" class="info-card">
      <template #header>
        <span>后续计划</span>
      </template>
      <div class="roadmap">
        <div class="roadmap-item">
          <h3>第一阶段</h3>
          <p>完成三数据源基础信息展示、节点列表查询和详情查看。</p>
        </div>
        <div class="roadmap-item">
          <h3>第二阶段</h3>
          <p>等待后端补齐地图聚合、区域统计和趋势类接口后恢复专题视图。</p>
        </div>
        <div class="roadmap-item">
          <h3>第三阶段</h3>
          <p>在现有页面基础上细化交互、统一字段映射和异常状态展示。</p>
        </div>
      </div>
    </el-card>

    <el-card shadow="hover" class="info-card">
      <template #header>
        <span>版本信息</span>
      </template>
      <div class="meta">
        <p><strong>项目名称：</strong>Node Insight / 全球无线电节点洞察平台</p>
        <p><strong>当前版本：</strong>增量重构阶段</p>
        <p><strong>更新时间：</strong>2026-04-15</p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ElCard, ElCol, ElRow } from 'element-plus'
</script>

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

.page-header p {
  margin: 0;
  color: #606266;
  line-height: 1.7;
}

.info-grid {
  margin: 0;
}

.info-card {
  border-radius: 12px;
}

.plain-list {
  margin: 0;
  padding-left: 18px;
  color: #606266;
  line-height: 1.8;
}

.roadmap {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}

.roadmap-item {
  padding: 16px;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  background: #fafafa;
}

.roadmap-item h3 {
  margin: 0 0 8px;
  font-size: 18px;
  color: #303133;
}

.roadmap-item p,
.meta p {
  margin: 0;
  color: #606266;
  line-height: 1.7;
}

.meta {
  display: grid;
  gap: 8px;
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
