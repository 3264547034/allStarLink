<template>
  <div class="node-list-container">
    <el-card shadow="hover">
      <template #header>
        <div class="table-header">
          <div>
            <h3>节点基础信息</h3>
            <p class="header-tip">按数据源分别查看 AllStarLink、AREDN、BrandMeister 节点基础信息</p>
          </div>
          <el-button type="primary" size="small" @click="fetchData" :loading="loading">
            刷新数据
          </el-button>
        </div>
      </template>

      <el-tabs v-model="activeSource" @tab-change="handleSourceChange" class="source-tabs">
        <el-tab-pane label="AllStarLink" name="allstarlink" />
        <el-tab-pane label="AREDN" name="aredn" />
        <el-tab-pane label="BrandMeister" name="brandmeister" />
      </el-tabs>

      <div class="query-form">
        <el-form :model="queryForm" inline size="small">
          <el-form-item label="关键字">
            <el-input
              v-model="queryForm.keyword"
              placeholder="搜索呼号、名称、节点标识"
              clearable
              @keyup.enter="handleSearch"
            />
          </el-form-item>
          <el-form-item label="国家">
            <el-input v-model="queryForm.country" placeholder="国家" clearable @keyup.enter="handleSearch" />
          </el-form-item>
          <el-form-item label="城市">
            <el-input v-model="queryForm.city" placeholder="城市" clearable @keyup.enter="handleSearch" />
          </el-form-item>
          <el-form-item label="坐标">
            <el-select v-model="queryForm.hasValidLocation" placeholder="是否包含坐标" clearable>
              <el-option label="全部" :value="undefined" />
              <el-option label="有坐标" :value="true" />
              <el-option label="无坐标" :value="false" />
            </el-select>
          </el-form-item>

          <template v-if="activeSource === 'allstarlink'">
            <el-form-item label="节点类型">
              <el-input v-model="queryForm.nodeType" placeholder="节点类型" clearable @keyup.enter="handleSearch" />
            </el-form-item>
            <el-form-item label="在线状态">
              <el-select v-model="queryForm.active" placeholder="是否在线" clearable>
                <el-option label="在线" :value="true" />
                <el-option label="离线" :value="false" />
              </el-select>
            </el-form-item>
            <el-form-item label="桥接节点">
              <el-select v-model="queryForm.bridge" placeholder="是否桥接" clearable>
                <el-option label="是" :value="true" />
                <el-option label="否" :value="false" />
              </el-select>
            </el-form-item>
          </template>

          <template v-else-if="activeSource === 'aredn'">
            <el-form-item label="在线状态">
              <el-select v-model="queryForm.online" placeholder="是否在线" clearable>
                <el-option label="在线" :value="true" />
                <el-option label="离线" :value="false" />
              </el-select>
            </el-form-item>
            <el-form-item label="RF状态">
              <el-input v-model="queryForm.rfStatus" placeholder="如 on/off" clearable @keyup.enter="handleSearch" />
            </el-form-item>
            <el-form-item label="Supernode">
              <el-select v-model="queryForm.meshSupernode" placeholder="是否Supernode" clearable>
                <el-option label="是" :value="true" />
                <el-option label="否" :value="false" />
              </el-select>
            </el-form-item>
          </template>

          <template v-else>
            <el-form-item label="设备类型">
              <el-select v-model="queryForm.deviceType" placeholder="设备类型" clearable>
                <el-option label="中继台" :value="1" />
                <el-option label="热点" :value="2" />
                <el-option label="终端" :value="3" />
              </el-select>
            </el-form-item>
            <el-form-item label="在线状态">
              <el-select v-model="queryForm.online" placeholder="是否在线" clearable>
                <el-option label="在线" :value="true" />
                <el-option label="离线" :value="false" />
              </el-select>
            </el-form-item>
            <el-form-item label="主服务器">
              <el-input v-model="queryForm.masterId" placeholder="masterId" clearable @keyup.enter="handleSearch" />
            </el-form-item>
          </template>

          <el-form-item>
            <el-button type="primary" @click="handleSearch">查询</el-button>
            <el-button @click="handleReset">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <el-table :data="tableData" v-loading="loading" border stripe class="node-table">
        <el-table-column v-if="activeSource !== 'aredn'" prop="nodeId" label="节点ID" min-width="120" show-overflow-tooltip />
        <el-table-column v-if="activeSource === 'aredn'" prop="name" label="节点名称" min-width="220" show-overflow-tooltip />
        <el-table-column prop="displayName" label="展示名" min-width="180" show-overflow-tooltip />
        <el-table-column prop="country" label="国家" min-width="100" />
        <el-table-column prop="city" label="城市" min-width="140" show-overflow-tooltip />
        <el-table-column prop="statusText" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.statusTag">{{ row.statusText }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lastSeen" label="最近在线" min-width="170">
          <template #default="{ row }">
            {{ formatDateTime(row.lastSeen) }}
          </template>
        </el-table-column>
        <el-table-column prop="updateTime" label="更新时间" min-width="170">
          <template #default="{ row }">
            {{ formatDateTime(row.updateTime) }}
          </template>
        </el-table-column>

        <el-table-column v-if="activeSource === 'allstarlink'" prop="nodeType" label="节点类型" min-width="120" />
        <el-table-column v-if="activeSource === 'allstarlink'" prop="frequency" label="频率" min-width="110" />
        <el-table-column v-if="activeSource === 'allstarlink'" prop="currentLinkCount" label="当前连接数" min-width="110" />

        <el-table-column v-if="activeSource === 'aredn'" prop="deviceModel" label="设备型号" min-width="140" show-overflow-tooltip />
        <el-table-column v-if="activeSource === 'aredn'" prop="firmwareVersion" label="固件版本" min-width="140" show-overflow-tooltip />
        <el-table-column v-if="activeSource === 'aredn'" prop="rfStatus" label="RF状态" min-width="100" />

        <el-table-column v-if="activeSource === 'brandmeister'" prop="deviceTypeText" label="设备类型" min-width="110" />
        <el-table-column v-if="activeSource === 'brandmeister'" prop="masterId" label="主服务器" min-width="110" />
        <el-table-column v-if="activeSource === 'brandmeister'" prop="continent" label="大洲" min-width="100" />

        <el-table-column label="操作" width="100" fixed="right" align="center">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="handleViewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.pageNo"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="detailDialogVisible" :title="detailTitle" width="760px">
      <div v-loading="detailLoading">
        <el-descriptions v-if="detailItems.length" :column="2" border>
          <el-descriptions-item v-for="item in detailItems" :key="item.label" :label="item.label" :span="item.span || 1">
            {{ item.value }}
          </el-descriptions-item>
        </el-descriptions>
        <el-empty v-else description="暂无详情数据" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getNodeDetailBySource, getNodePageBySource } from '@/api/nodeApi'

const SOURCE_LABEL_MAP = {
  allstarlink: 'AllStarLink',
  aredn: 'AREDN',
  brandmeister: 'BrandMeister'
}

const activeSource = ref('allstarlink')
const loading = ref(false)
const detailLoading = ref(false)
const tableData = ref([])
const detailDialogVisible = ref(false)
const currentDetail = ref(null)

const baseQueryForm = () => ({
  keyword: '',
  country: '',
  city: '',
  hasValidLocation: undefined,
  nodeType: '',
  active: undefined,
  bridge: undefined,
  online: undefined,
  rfStatus: '',
  meshSupernode: undefined,
  deviceType: undefined,
  masterId: ''
})

const queryForm = reactive(baseQueryForm())

const pagination = reactive({
  pageNo: 1,
  pageSize: 20,
  total: 0
})

const detailTitle = computed(() => `${SOURCE_LABEL_MAP[activeSource.value]} 节点详情`)

const detailItems = computed(() => {
  if (!currentDetail.value) {
    return []
  }

  const detail = currentDetail.value

  if (activeSource.value === 'allstarlink') {
    return [
      { label: '节点ID', value: fallback(detail.nodeId) },
      { label: '节点类型', value: fallback(detail.nodeType) },
      { label: '呼号', value: fallback(detail.callsign) },
      { label: '站点名称', value: fallback(detail.siteName) },
      { label: '频率', value: fallback(detail.frequency) },
      { label: '亚音', value: fallback(detail.tone) },
      { label: '所有者', value: fallback(detail.owner) },
      { label: '所属组织', value: fallback(detail.affiliation) },
      { label: '国家', value: fallback(detail.country) },
      { label: '大洲', value: fallback(detail.continent) },
      { label: '城市', value: fallback(detail.city) },
      { label: '在线状态', value: detail.active ? '在线' : '离线' },
      { label: '最近在线', value: formatDateTime(detail.lastSeen) },
      { label: '更新时间', value: formatDateTime(detail.updateTime) },
      { label: '当前位置', value: formatLocation(detail.latitude, detail.longitude), span: 2 },
      { label: '当前连接数', value: fallback(detail.currentLinkCount) },
      { label: '硬件类型', value: fallback(detail.hardwareType) },
      { label: '节点等级', value: fallback(detail.nodeRank) }
    ]
  }

  if (activeSource.value === 'aredn') {
    return [
      { label: '节点名称', value: fallback(detail.name), span: 2 },
      { label: '呼号', value: fallback(detail.callsign) },
      { label: '在线状态', value: detail.online ? '在线' : '离线' },
      { label: '国家', value: fallback(detail.country) },
      { label: '大洲', value: fallback(detail.continent) },
      { label: '城市', value: fallback(detail.city) },
      { label: '设备型号', value: fallback(detail.deviceModel) },
      { label: '固件版本', value: fallback(detail.firmwareVersion) },
      { label: 'RF状态', value: fallback(detail.rfStatus) },
      { label: 'RF模式', value: fallback(detail.rfMode) },
      { label: 'Mesh网关', value: booleanText(detail.meshGateway) },
      { label: 'Supernode', value: booleanText(detail.meshSupernode) },
      { label: '活跃隧道数', value: fallback(detail.activeTunnelCount) },
      { label: '最近在线', value: formatDateTime(detail.lastSeen) },
      { label: '更新时间', value: formatDateTime(detail.updateTime) },
      { label: '展示坐标', value: formatLocation(detail.latitude, detail.longitude), span: 2 }
    ]
  }

  return [
    { label: '节点ID', value: fallback(detail.nodeId) },
    { label: '呼号', value: fallback(detail.callsign) },
    { label: '设备类型', value: deviceTypeText(detail.deviceType) },
    { label: '在线状态', value: detail.online ? '在线' : '离线' },
    { label: '国家', value: fallback(detail.country) },
    { label: '大洲', value: fallback(detail.continent) },
    { label: '城市', value: fallback(detail.city) },
    { label: '主服务器', value: fallback(detail.masterId) },
    { label: '固件版本', value: fallback(detail.firmware) },
    { label: '硬件类型', value: fallback(detail.hardware) },
    { label: '状态文本', value: fallback(detail.statusText) },
    { label: '客户端', value: fallback(detail.agent) },
    { label: '更新时间', value: formatDateTime(detail.updateTime) },
    { label: '位置坐标', value: formatLocation(detail.lat, detail.lon), span: 2 }
  ]
})

const normalizeSummaryRecord = (record) => {
  if (activeSource.value === 'allstarlink') {
    return {
      ...record,
      displayName: record.callsign || `${record.nodeType}-${record.nodeId}`,
      statusText: record.active ? '在线' : '离线',
      statusTag: record.active ? 'success' : 'info'
    }
  }

  if (activeSource.value === 'aredn') {
    return {
      ...record,
      displayName: record.callsign || record.name,
      statusText: record.online ? '在线' : '离线',
      statusTag: record.online ? 'success' : 'info'
    }
  }

  return {
    ...record,
    displayName: record.callsign || record.nodeId,
    statusText: record.online ? '在线' : '离线',
    statusTag: record.online ? 'success' : 'info',
    deviceTypeText: deviceTypeText(record.deviceType)
  }
}

const buildPageParams = () => {
  const params = {
    pageNo: pagination.pageNo,
    pageSize: pagination.pageSize
  }

  ;['keyword', 'country', 'city', 'hasValidLocation'].forEach((key) => appendParam(params, key, queryForm[key]))

  if (activeSource.value === 'allstarlink') {
    appendParam(params, 'nodeType', queryForm.nodeType)
    appendParam(params, 'active', queryForm.active)
    appendParam(params, 'bridge', queryForm.bridge)
  } else if (activeSource.value === 'aredn') {
    appendParam(params, 'online', queryForm.online)
    appendParam(params, 'rfStatus', queryForm.rfStatus)
    appendParam(params, 'meshSupernode', queryForm.meshSupernode)
  } else {
    appendParam(params, 'deviceType', queryForm.deviceType)
    appendParam(params, 'online', queryForm.online)
    appendParam(params, 'masterId', queryForm.masterId)
  }

  return params
}

const fetchData = async () => {
  try {
    loading.value = true
    const result = await getNodePageBySource(activeSource.value, buildPageParams())
    tableData.value = (result.records || []).map(normalizeSummaryRecord)
    pagination.total = Number(result.total || 0)
  } catch (error) {
    console.error('获取节点列表失败:', error)
    ElMessage.error(error.message || '获取节点列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.pageNo = 1
  fetchData()
}

const handleReset = () => {
  Object.assign(queryForm, baseQueryForm())
  pagination.pageNo = 1
  fetchData()
}

const handleSourceChange = () => {
  Object.assign(queryForm, baseQueryForm())
  pagination.pageNo = 1
  pagination.total = 0
  tableData.value = []
  fetchData()
}

const handleSizeChange = (size) => {
  pagination.pageSize = size
  pagination.pageNo = 1
  fetchData()
}

const handleCurrentChange = (pageNo) => {
  pagination.pageNo = pageNo
  fetchData()
}

const handleViewDetail = async (row) => {
  try {
    detailLoading.value = true
    detailDialogVisible.value = true

    let identity
    if (activeSource.value === 'allstarlink') {
      identity = { nodeType: row.nodeType, nodeId: row.nodeId }
    } else if (activeSource.value === 'aredn') {
      identity = { name: row.name }
    } else {
      identity = { deviceType: row.deviceType, nodeId: row.nodeId }
    }

    currentDetail.value = await getNodeDetailBySource(activeSource.value, identity)
  } catch (error) {
    console.error('获取节点详情失败:', error)
    currentDetail.value = null
    ElMessage.error(error.message || '获取节点详情失败')
  } finally {
    detailLoading.value = false
  }
}

const appendParam = (params, key, value) => {
  if (value !== '' && value !== undefined && value !== null) {
    params[key] = value
  }
}

const deviceTypeText = (deviceType) => {
  switch (Number(deviceType)) {
    case 1:
      return '中继台'
    case 2:
      return '热点'
    case 3:
      return '终端'
    default:
      return fallback(deviceType)
  }
}

const booleanText = (value) => {
  if (value === true) return '是'
  if (value === false) return '否'
  return '-'
}

const fallback = (value) => {
  if (value === undefined || value === null || value === '') {
    return '-'
  }
  return value
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return '-'
  try {
    return new Date(dateStr).toLocaleString('zh-CN')
  } catch {
    return dateStr
  }
}

const formatLocation = (latitude, longitude) => {
  if (latitude === undefined || latitude === null || longitude === undefined || longitude === null) {
    return '-'
  }
  return `${latitude}, ${longitude}`
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.node-list-container {
  width: 100%;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.table-header h3 {
  margin: 0 0 4px;
  font-size: 18px;
}

.header-tip {
  margin: 0;
  color: var(--text-secondary);
  font-size: 13px;
}

.source-tabs {
  margin-bottom: 16px;
}

.query-form {
  margin-bottom: 20px;
  padding: 16px;
  background: var(--surface-secondary);
  border: 1px solid var(--border-secondary);
  border-radius: 8px;
}

.node-list-container :deep(.el-dialog) {
  background: var(--bg-card);
  border: 1px solid var(--border-secondary);
}

.node-list-container :deep(.el-dialog__title),
.node-list-container :deep(.el-dialog__body),
.node-list-container :deep(.el-descriptions__label),
.node-list-container :deep(.el-descriptions__content) {
  color: var(--text-primary) !important;
}

.node-list-container :deep(.el-descriptions) {
  --el-descriptions-table-border: rgba(148, 163, 184, 0.24);
}

.node-list-container :deep(.el-descriptions__label.el-descriptions__cell) {
  background: var(--surface-secondary) !important;
  color: var(--text-primary) !important;
  font-weight: 600;
}

.node-list-container :deep(.el-descriptions__content.el-descriptions__cell) {
  background: var(--bg-card) !important;
  color: var(--text-primary) !important;
}

.node-table {
  margin-bottom: 20px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
}

@media (max-width: 768px) {
  .table-header {
    flex-direction: column;
  }

  .pagination-container {
    justify-content: center;
  }

  .query-form :deep(.el-form--inline .el-form-item) {
    display: block;
    margin-right: 0;
  }
}
</style>
