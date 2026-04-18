<template>
  <el-card class="history-map-card" shadow="hover">
    <template #header>
      <div class="card-header">
        <div>
          <span class="card-title">历史地图</span>
          <p class="card-subtitle">首页直接查看 AllStarLink 小时级节点分布与局部连接关系</p>
        </div>
        <el-tag type="success">AllStarLink</el-tag>
      </div>
    </template>

    <div class="toolbar">
      <div class="toolbar-main">
        <div class="toolbar-item batch-select-item">
          <span class="label">时间批次</span>
          <el-select
            v-model="selectedBatchNo"
            class="batch-select"
            placeholder="选择小时批次"
            filterable
            :disabled="loadingBatch"
            @change="handleBatchSelect"
          >
            <el-option
              v-for="item in batchOptions"
              :key="item.batchNo"
              :label="item.label"
              :value="item.batchNo"
              :disabled="!item.selectable"
            >
              <div class="batch-option">
                <span>{{ item.label }}</span>
                <el-tag size="small" :type="item.statusType">
                  {{ item.statusText }}
                </el-tag>
              </div>
            </el-option>
          </el-select>
        </div>

        <div class="toolbar-item switch-item">
          <span class="label">视口关系</span>
          <el-switch v-model="viewportEdgeEnabled" @change="handleViewportToggle" />
        </div>

        <div class="toolbar-item search-item">
          <span class="label">节点查找</span>
          <el-input
            v-model="searchNodeId"
            class="node-search-input"
            placeholder="输入 nodeId"
            clearable
            @keyup.enter="handleNodeSearch"
          />
          <el-button :disabled="loadingBatch" @click="handleNodeSearch">查询拓扑</el-button>
        </div>
      </div>

      <div class="toolbar-side">
        <el-button :loading="loadingBatch" @click="reloadCurrentBatch">刷新地图</el-button>
      </div>
    </div>

    <div class="map-layout">
      <div class="map-shell">
        <div ref="mapRef" class="map-canvas"></div>
        <div v-if="loadingBatch" class="map-mask">正在准备当前批次地图数据...</div>
        <div v-else-if="emptyMessage" class="map-mask is-empty">{{ emptyMessage }}</div>
      </div>

      <div class="info-panel">
        <div class="panel-block">
          <h3>当前批次</h3>
          <p>{{ currentBatchLabel }}</p>
          <p class="muted">
            缩放级别小于 5 时仅显示节点；5 到 7 显示视口骨架边；8 级及以上显示视口详细边。
          </p>
        </div>

        <div class="panel-block">
          <h3>节点详情</h3>
          <template v-if="selectedNode">
            <div class="detail-row">
              <span>节点 ID</span>
              <strong>{{ selectedNode.nodeId || '-' }}</strong>
            </div>
            <div class="detail-row">
              <span>呼号</span>
              <strong>{{ selectedNode.callsign || '-' }}</strong>
            </div>
            <div class="detail-row">
              <span>位置</span>
              <strong>{{ selectedNode.location || selectedNode.country || '-' }}</strong>
            </div>
            <div class="detail-row">
              <span>连接数</span>
              <strong>{{ selectedNode.connections ?? 0 }}</strong>
            </div>
            <div class="detail-row">
              <span>一跳边数</span>
              <strong>{{ nodeEdgeCount }}</strong>
            </div>
          </template>
          <p v-else class="muted">点击地图节点或下方列表中的“定位”后，这里会显示该节点的一跳拓扑信息。</p>
        </div>

        <div class="panel-block">
          <h3>状态提示</h3>
          <p class="muted">{{ statusMessage }}</p>
        </div>
      </div>
    </div>

    <div class="topology-table-block">
      <div class="table-header">
        <div>
          <h3>当前批次高连接节点</h3>
          <p>展示当前批次连接数最高的前 20 个节点，可直接定位并查看其拓扑关系。</p>
        </div>
      </div>

      <el-table
        :data="topConnectedNodes"
        v-loading="topNodesLoading"
        class="topology-table"
        empty-text="当前批次暂无高连接节点数据"
      >
        <el-table-column prop="nodeId" label="节点 ID" min-width="120" />
        <el-table-column prop="callsign" label="呼号" min-width="140" />
        <el-table-column prop="name" label="名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="country" label="国家" min-width="100" />
        <el-table-column prop="connections" label="连接数" min-width="100" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleLocateTopNode(row)">定位</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </el-card>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import maplibregl from 'maplibre-gl'
import { LineLayer, ScatterplotLayer } from '@deck.gl/layers'
import { MapboxOverlay } from '@deck.gl/mapbox'
import 'maplibre-gl/dist/maplibre-gl.css'
import {
  getAllStarLinkEdgesByBbox,
  getAllStarLinkEdgesByNode,
  getAllStarLinkHistoryBatches,
  getAllStarLinkTileMeta,
  getAllStarLinkTopConnectedNodes,
  triggerAllStarLinkBuildBatch
} from '@/api/nodeApi'

const DEFAULT_CENTER = [-118.114014, 33.733476]
const DEFAULT_ZOOM = 5
const TILE_SOURCE_ID = 'allstarlink-history-source'
const TILE_LAYER_ID = 'allstarlink-history-points'
const VIEWPORT_SUMMARY_ZOOM = 5
const VIEWPORT_DETAIL_ZOOM = 8
const VIEWPORT_SUMMARY_LIMIT = 200
const VIEWPORT_DETAIL_LIMIT = 800
const TOP_NODE_LIMIT = 20
const BATCH_PAST_HOURS = 48
const BATCH_FUTURE_HOURS = 6

const mapRef = ref(null)
const availableBatchSet = ref(new Set())
const selectedBatchNo = ref('')
const currentTileMeta = ref(null)
const loadingBatch = ref(false)
const emptyMessage = ref('')
const statusMessage = ref('正在准备历史地图。')
const viewportEdgeEnabled = ref(false)
const selectedNode = ref(null)
const selectedEdges = ref([])
const selectedRelatedNodes = ref([])
const viewportEdges = ref([])
const topConnectedNodes = ref([])
const topNodesLoading = ref(false)
const searchNodeId = ref('')

let mapInstance = null
let deckOverlay = null
let viewportRequestToken = 0

const batchOptions = computed(() => {
  const options = []
  const now = new Date()
  now.setMinutes(0, 0, 0)

  for (let offset = BATCH_FUTURE_HOURS; offset >= -BATCH_PAST_HOURS; offset -= 1) {
    const itemDate = new Date(now.getTime() + offset * 60 * 60 * 1000)
    const batchNo = formatBatchNo(itemDate)
    const generated = availableBatchSet.value.has(batchNo)
    const selectable = itemDate.getTime() <= now.getTime()
    options.push({
      batchNo,
      label: formatBatchLabel(itemDate),
      generated,
      selectable,
      statusText: generated ? '已生成' : '不可生成',
      statusType: generated ? 'success' : 'info'
    })
  }

  return options
})

const currentBatchLabel = computed(() => {
  if (!selectedBatchNo.value) {
    return '暂无批次'
  }

  const matched = batchOptions.value.find((item) => item.batchNo === selectedBatchNo.value)
  return matched?.label || selectedBatchNo.value
})

const latestSelectableBatchNo = computed(() => {
  const item = batchOptions.value.find((option) => option.selectable)
  return item?.batchNo || ''
})

const latestGeneratedBatchNo = computed(() => {
  const item = batchOptions.value.find((option) => option.generated)
  return item?.batchNo || ''
})

const latestPreferredBatchNo = computed(() => {
  return latestGeneratedBatchNo.value || latestSelectableBatchNo.value
})

const nodeEdgeCount = computed(() => selectedEdges.value.length)

const isFocusMode = computed(() => Boolean(selectedNode.value?.nodeId))

const focusNodeIds = computed(() => {
  const nodeIds = []

  if (selectedNode.value?.nodeId) {
    nodeIds.push(String(selectedNode.value.nodeId))
  }

  selectedRelatedNodes.value.forEach((item) => {
    if (item?.nodeId == null) {
      return
    }
    nodeIds.push(String(item.nodeId))
  })

  return nodeIds
})

function formatBatchNo(date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  return `${year}${month}${day}${hour}`
}

function formatBatchLabel(date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  return `${year}-${month}-${day} ${hour}:00`
}

function buildBaseStyle() {
  return {
    version: 8,
    sources: {
      osm: {
        type: 'raster',
        tiles: ['https://a.tile.openstreetmap.org/{z}/{x}/{y}.png'],
        tileSize: 256,
        attribution: '(c) OpenStreetMap contributors'
      }
    },
    layers: [
      {
        id: 'osm',
        type: 'raster',
        source: 'osm'
      }
    ]
  }
}

function buildDefaultPointColor() {
  return [
    'match',
    ['get', 'connectionLevel'],
    3, '#ff6b35',
    2, '#ffb703',
    1, '#3a86ff',
    '#2ec4b6'
  ]
}

function buildDefaultPointRadius() {
  return [
    'interpolate',
    ['linear'],
    ['zoom'],
    2, 5,
    4, 7,
    6, 9,
    10, 11,
    14, 14
  ]
}

function buildFocusNodeLayer() {
  const nodes = []

  if (selectedNode.value?.longitude != null && selectedNode.value?.latitude != null) {
    nodes.push({
      longitude: selectedNode.value.longitude,
      latitude: selectedNode.value.latitude,
      isPrimary: true
    })
  }

  selectedRelatedNodes.value.forEach((item) => {
    if (item?.longitude == null || item?.latitude == null) {
      return
    }
    nodes.push({
      longitude: item.longitude,
      latitude: item.latitude,
      isPrimary: false
    })
  })

  return new ScatterplotLayer({
    id: 'focus-node-layer',
    data: nodes,
    pickable: false,
    stroked: true,
    filled: true,
    radiusUnits: 'pixels',
    getRadius: (item) => (item.isPrimary ? 14 : 10),
    getFillColor: (item) => (item.isPrimary ? [255, 107, 53, 235] : [0, 191, 255, 210]),
    getLineColor: () => [255, 255, 255, 240],
    getLineWidth: 1.5
  })
}

function buildViewportEdgeLayer() {
  return new LineLayer({
    id: 'viewport-edge-layer',
    data: isFocusMode.value ? [] : viewportEdges.value,
    pickable: false,
    getSourcePosition: (item) => [item.sourceLng, item.sourceLat],
    getTargetPosition: (item) => [item.targetLng, item.targetLat],
    getColor: () => [58, 134, 255, 110],
    getWidth: (item) => {
      const weight = item.edgeWeight || 0
      if (weight >= 40) {
        return 4
      }
      if (weight >= 20) {
        return 3
      }
      if (weight >= 10) {
        return 2
      }
      return 1
    },
    widthUnits: 'pixels'
  })
}

function buildFocusEdgeLayer() {
  return new LineLayer({
    id: 'focus-edge-layer',
    data: selectedEdges.value,
    pickable: false,
    getSourcePosition: (item) => [item.sourceLng, item.sourceLat],
    getTargetPosition: (item) => [item.targetLng, item.targetLat],
    getColor: () => [255, 107, 53, 220],
    getWidth: (item) => ((item.edgeWeight || 0) >= 8 ? 4 : 3),
    widthUnits: 'pixels'
  })
}

function updateDeckLayers() {
  if (!deckOverlay) {
    return
  }

  deckOverlay.setProps({
    layers: [
      buildViewportEdgeLayer(),
      buildFocusEdgeLayer(),
      buildFocusNodeLayer()
    ]
  })
}

function updatePointLayerAppearance() {
  if (!mapInstance || !mapInstance.getLayer(TILE_LAYER_ID)) {
    return
  }

  // 1. 普通态时恢复原始彩色点图层，突出当前批次的节点分布。
  // 2. 聚焦态时只保留主节点和关联节点高亮，其余节点统一灰化弱化。
  // 3. 配合 deck 高亮图层，让地图上的拓扑焦点更清晰。
  if (isFocusMode.value) {
    const highlightedNodeIds = focusNodeIds.value
    const isFocusNodeExpression = ['in', ['to-string', ['get', 'nodeId']], ['literal', highlightedNodeIds]]

    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-color', [
      'case',
      isFocusNodeExpression,
      buildDefaultPointColor(),
      '#94a3b8'
    ])
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-opacity', [
      'case',
      isFocusNodeExpression,
      0.95,
      0.18
    ])
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-stroke-width', [
      'case',
      isFocusNodeExpression,
      1.5,
      0
    ])
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-stroke-color', [
      'case',
      isFocusNodeExpression,
      '#ffffff',
      '#94a3b8'
    ])
  } else {
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-color', buildDefaultPointColor())
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-opacity', 0.95)
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-stroke-width', 1.5)
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'circle-stroke-color', '#ffffff')
  }
}

function clearFocusLayers() {
  selectedNode.value = null
  selectedEdges.value = []
  selectedRelatedNodes.value = []
  updatePointLayerAppearance()
  updateDeckLayers()
}

function normalizeNodePayload(payload) {
  if (!payload) {
    return { primaryNode: null, relatedNodes: [] }
  }

  const nodes = Array.isArray(payload.nodes) ? payload.nodes : []
  return {
    primaryNode: nodes.find((item) => item.isPrimary) || nodes[0] || null,
    relatedNodes: nodes.filter((item) => !item.isPrimary)
  }
}

function normalizeEdges(edges) {
  if (!Array.isArray(edges)) {
    return []
  }

  return edges.filter((item) => {
    return item && item.sourceLng != null && item.sourceLat != null && item.targetLng != null && item.targetLat != null
  })
}

function ensureTileSource(tileMeta) {
  if (!mapInstance || !tileMeta?.tileUrl) {
    return
  }

  const existingSource = mapInstance.getSource(TILE_SOURCE_ID)
  if (existingSource) {
    if (mapInstance.getLayer(TILE_LAYER_ID)) {
      mapInstance.removeLayer(TILE_LAYER_ID)
    }
    mapInstance.removeSource(TILE_SOURCE_ID)
  }

  mapInstance.addSource(TILE_SOURCE_ID, {
    type: 'vector',
    tiles: [tileMeta.tileUrl],
    minzoom: tileMeta.minZoom ?? 0,
    maxzoom: tileMeta.maxZoom ?? 14
  })

  mapInstance.addLayer({
    id: TILE_LAYER_ID,
    type: 'circle',
    source: TILE_SOURCE_ID,
    'source-layer': tileMeta.layerName || 'allstarlink_points',
    paint: {
      'circle-radius': buildDefaultPointRadius(),
      'circle-color': buildDefaultPointColor(),
      'circle-opacity': 0.95,
      'circle-stroke-width': 1.5,
      'circle-stroke-color': '#ffffff'
    }
  })

  updatePointLayerAppearance()
}

function moveToDefaultView(tileMeta) {
  if (!mapInstance) {
    return
  }

  const center = Array.isArray(tileMeta?.defaultCenter) ? tileMeta.defaultCenter : DEFAULT_CENTER
  const zoom = tileMeta?.defaultZoom ?? DEFAULT_ZOOM

  mapInstance.easeTo({
    center,
    zoom,
    duration: 800
  })
}

function resolveViewportLimit(zoom) {
  if (zoom < VIEWPORT_SUMMARY_ZOOM) {
    return 0
  }
  if (zoom < VIEWPORT_DETAIL_ZOOM) {
    return VIEWPORT_SUMMARY_LIMIT
  }
  return VIEWPORT_DETAIL_LIMIT
}

async function loadTopConnectedNodes(batchNo) {
  if (!batchNo) {
    topConnectedNodes.value = []
    return
  }

  topNodesLoading.value = true

  try {
    // 1. 按当前批次读取后端已排序好的高连接节点列表。
    // 2. 表格始终跟随当前批次切换，确保展示口径与地图一致。
    // 3. 如果接口失败，只清空表格，不影响地图主链路。
    const payload = await getAllStarLinkTopConnectedNodes(batchNo, TOP_NODE_LIMIT)
    topConnectedNodes.value = Array.isArray(payload?.nodes) ? payload.nodes : []
  } catch (error) {
    topConnectedNodes.value = []
    throw error
  } finally {
    topNodesLoading.value = false
  }
}

async function fetchViewportEdges() {
  if (!mapInstance || !viewportEdgeEnabled.value || !selectedBatchNo.value || isFocusMode.value) {
    viewportEdges.value = []
    updateDeckLayers()
    return
  }

  const bounds = mapInstance.getBounds()
  const zoom = Math.floor(mapInstance.getZoom())
  const resolvedLimit = resolveViewportLimit(zoom)

  if (!bounds || resolvedLimit <= 0) {
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = '当前缩放级别较低，仅显示节点分布。'
    return
  }

  const requestToken = ++viewportRequestToken

  try {
    const payload = await getAllStarLinkEdgesByBbox({
      batchNo: selectedBatchNo.value,
      west: bounds.getWest(),
      south: bounds.getSouth(),
      east: bounds.getEast(),
      north: bounds.getNorth(),
      zoom,
      limit: resolvedLimit
    })

    if (requestToken !== viewportRequestToken || isFocusMode.value) {
      return
    }

    viewportEdges.value = normalizeEdges(payload?.edges)
    updateDeckLayers()

    if (zoom < VIEWPORT_DETAIL_ZOOM) {
      statusMessage.value = `当前缩放级别为 ${zoom}，已加载 ${viewportEdges.value.length} 条视口骨架边。`
    } else {
      statusMessage.value = `当前缩放级别为 ${zoom}，已加载 ${viewportEdges.value.length} 条视口详细边。`
    }
  } catch (error) {
    if (requestToken !== viewportRequestToken) {
      return
    }
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = error?.message || '视口关系接口暂不可用，本次已跳过边图层渲染。'
  }
}

async function loadNodeEdges(nodeId) {
  if (!selectedBatchNo.value || !nodeId) {
    return
  }

  try {
    statusMessage.value = `正在加载节点 ${nodeId} 的一跳关系。`
    const payload = await getAllStarLinkEdgesByNode(selectedBatchNo.value, nodeId, 200)
    const normalizedNodes = normalizeNodePayload(payload)

    // 1. 查询节点拓扑后，切换到聚焦态，只显示该节点及其一跳关系。
    // 2. 同时清空普通视口边，避免普通浏览态和聚焦态的边叠加。
    // 3. 如果主节点有坐标，再把地图移动到该节点附近，便于观察局部拓扑。
    selectedNode.value = normalizedNodes.primaryNode
    selectedRelatedNodes.value = normalizedNodes.relatedNodes
    selectedEdges.value = normalizeEdges(payload?.edges)
    viewportEdges.value = []
    updatePointLayerAppearance()
    updateDeckLayers()

    if (selectedNode.value?.longitude != null && selectedNode.value?.latitude != null && mapInstance) {
      mapInstance.easeTo({
        center: [selectedNode.value.longitude, selectedNode.value.latitude],
        zoom: Math.max(Math.floor(mapInstance.getZoom()), 8),
        duration: 800
      })
    }

    statusMessage.value = `节点 ${nodeId} 已高亮，共加载 ${selectedEdges.value.length} 条一跳关系。`
  } catch (error) {
    selectedNode.value = null
    selectedRelatedNodes.value = []
    selectedEdges.value = []
    updatePointLayerAppearance()
    updateDeckLayers()
    statusMessage.value = error?.message || '节点关系接口暂不可用。'
  }
}

async function handleNodeSearch() {
  if (!searchNodeId.value || !searchNodeId.value.trim()) {
    statusMessage.value = '请输入要查询的 nodeId。'
    return
  }

  if (!selectedBatchNo.value) {
    statusMessage.value = '当前没有可查询的历史批次。'
    return
  }

  await loadNodeEdges(searchNodeId.value.trim())
}

async function handleLocateTopNode(row) {
  if (!row?.nodeId) {
    return
  }

  searchNodeId.value = String(row.nodeId)
  await loadNodeEdges(String(row.nodeId))
}

function resolveClickedNodeId(event) {
  if (!mapInstance || !event?.point || !mapInstance.getLayer(TILE_LAYER_ID)) {
    return null
  }

  const features = mapInstance.queryRenderedFeatures(event.point, {
    layers: [TILE_LAYER_ID]
  })
  if (!features.length) {
    return null
  }

  const properties = features[0].properties || {}
  return properties.nodeId || properties.nodeid || null
}

function bindMapEvents() {
  if (!mapInstance) {
    return
  }

  mapInstance.on('click', async (event) => {
    const nodeId = resolveClickedNodeId(event)
    if (!nodeId) {
      clearFocusLayers()
      if (viewportEdgeEnabled.value) {
        await fetchViewportEdges()
      }
      statusMessage.value = '已退出节点聚焦，恢复普通地图浏览。'
      return
    }

    await loadNodeEdges(nodeId)
  })

  mapInstance.on('mousemove', (event) => {
    const nodeId = resolveClickedNodeId(event)
    mapInstance.getCanvas().style.cursor = nodeId ? 'pointer' : ''
  })

  mapInstance.on('moveend', async () => {
    if (viewportEdgeEnabled.value && !isFocusMode.value) {
      await fetchViewportEdges()
    }
  })

  mapInstance.on('zoomend', async () => {
    if (viewportEdgeEnabled.value && !isFocusMode.value) {
      await fetchViewportEdges()
    }
  })
}

async function initMap() {
  if (mapInstance || !mapRef.value) {
    return
  }

  await new Promise((resolve) => {
    mapInstance = new maplibregl.Map({
      container: mapRef.value,
      style: buildBaseStyle(),
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      attributionControl: true
    })

    mapInstance.addControl(new maplibregl.NavigationControl(), 'top-right')

    deckOverlay = new MapboxOverlay({
      interleaved: true,
      layers: []
    })
    mapInstance.addControl(deckOverlay)

    mapInstance.on('load', () => {
      bindMapEvents()
      resolve()
    })
  })
}

async function loadAvailableBatchSet() {
  const today = new Date()
  const dates = []

  for (let index = 0; index < 3; index += 1) {
    const currentDate = new Date(today.getTime() - index * 24 * 60 * 60 * 1000)
    const year = currentDate.getFullYear()
    const month = String(currentDate.getMonth() + 1).padStart(2, '0')
    const day = String(currentDate.getDate()).padStart(2, '0')
    dates.push(`${year}-${month}-${day}`)
  }

  const nextSet = new Set()

  for (const date of dates) {
    try {
      const payload = await getAllStarLinkHistoryBatches(date)
      const batches = Array.isArray(payload?.batches) ? payload.batches : []
      batches.forEach((item) => {
        if (item?.batchNo) {
          nextSet.add(item.batchNo)
        }
      })
    } catch (error) {
      // 批次探测失败时直接跳过该日期，避免影响下拉框的主体功能。
    }
  }

  availableBatchSet.value = nextSet
}

async function loadTileMeta(batchNo) {
  currentTileMeta.value = await getAllStarLinkTileMeta(batchNo)
  return currentTileMeta.value
}

async function renderBatch(batchNo) {
  if (!batchNo) {
    emptyMessage.value = '当前没有可展示的历史批次。'
    return
  }

  const selectedOption = batchOptions.value.find((item) => item.batchNo === batchNo)
  if (selectedOption && !selectedOption.selectable) {
    emptyMessage.value = ''
    statusMessage.value = `批次 ${selectedOption.label} 当前不可生成，请选择当前小时或更早的批次。`
    return
  }

  loadingBatch.value = true
  emptyMessage.value = ''

  try {
    // 1. 先读取当前批次的高连接节点缓存，把它作为“该批次地图产物是否就绪”的判断依据。
    // 2. 如果读取失败，则说明该小时批次尚未完成地图与拓扑构建，此时再触发 build-batch。
    // 3. 构建完成后重新拉取拓扑缓存和瓦片元信息，确保前端看到的是最新产物。
    try {
      await loadTopConnectedNodes(batchNo)
    } catch (error) {
      statusMessage.value = `批次 ${batchNo} 尚未就绪，正在触发生成。`
      await triggerAllStarLinkBuildBatch(batchNo)
      await loadAvailableBatchSet()
      await loadTopConnectedNodes(batchNo)
    }

    const tileMeta = await loadTileMeta(batchNo)
    clearFocusLayers()
    viewportEdges.value = []
    ensureTileSource(tileMeta)
    moveToDefaultView(tileMeta)
    statusMessage.value = `已切换到批次 ${currentBatchLabel.value}。`

    if (viewportEdgeEnabled.value) {
      await fetchViewportEdges()
    } else {
      updateDeckLayers()
    }
  } catch (error) {
    emptyMessage.value = error?.message || '当前批次渲染失败。'
    statusMessage.value = emptyMessage.value
  } finally {
    loadingBatch.value = false
  }
}

async function handleBatchSelect(batchNo) {
  await renderBatch(batchNo)
}

async function handleViewportToggle() {
  if (!viewportEdgeEnabled.value) {
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = '已关闭视口关系图层。'
    return
  }

  if (isFocusMode.value) {
    statusMessage.value = '当前处于节点聚焦态，退出聚焦后会恢复视口关系。'
    return
  }

  await fetchViewportEdges()
}

async function reloadCurrentBatch() {
  if (!selectedBatchNo.value) {
    statusMessage.value = '请先选择一个小时批次。'
    return
  }
  await renderBatch(selectedBatchNo.value)
}

onMounted(async () => {
  // 1. 先初始化底图和 deck 叠加层。
  // 2. 再预加载已生成批次集合，用于下拉框显示“已生成 / 可生成 / 不可生成”状态。
  // 3. 默认渲染当前整点小时，如无数据则自动触发生成。
  await nextTick()
  await initMap()
  await loadAvailableBatchSet()

  selectedBatchNo.value = latestPreferredBatchNo.value
  await renderBatch(selectedBatchNo.value)
})

onBeforeUnmount(() => {
  if (mapInstance) {
    mapInstance.remove()
    mapInstance = null
  }
  deckOverlay = null
})
</script>

<style scoped>
.history-map-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.card-title {
  display: block;
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
}

.card-subtitle {
  margin: 6px 0 0;
  color: #6b7280;
  font-size: 13px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  padding: 14px 16px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f8fafc 0%, #eef6ff 100%);
}

.toolbar-main {
  display: flex;
  align-items: center;
  gap: 24px;
  flex: 1;
  min-width: 0;
}

.toolbar-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.batch-select-item {
  min-width: 360px;
}

.batch-select {
  width: 240px;
}

.batch-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.search-item {
  flex-wrap: nowrap;
}

.node-search-input {
  width: 180px;
}

.toolbar-side {
  display: flex;
  align-items: center;
  gap: 8px;
}

.label {
  white-space: nowrap;
  color: #374151;
  font-weight: 600;
}

.map-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 16px;
  margin-bottom: 16px;
}

.map-shell {
  position: relative;
  min-height: 560px;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid #dbe4f0;
  background: #dbeafe;
}

.map-canvas {
  width: 100%;
  height: 100%;
  min-height: 560px;
}

.map-mask {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(255, 255, 255, 0.85);
  color: #334155;
  font-size: 15px;
}

.map-mask.is-empty {
  color: #b45309;
}

.info-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel-block {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  background: #ffffff;
}

.panel-block h3 {
  margin: 0 0 12px;
  font-size: 15px;
  color: #111827;
}

.panel-block p {
  margin: 0;
  line-height: 1.7;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  color: #475569;
}

.detail-row strong {
  color: #0f172a;
}

.muted {
  color: #64748b;
}

.topology-table-block {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  background: #ffffff;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}

.table-header h3 {
  margin: 0 0 6px;
  font-size: 16px;
  color: #111827;
}

.table-header p {
  margin: 0;
  color: #64748b;
  font-size: 13px;
}

.topology-table {
  width: 100%;
}

@media (max-width: 1200px) {
  .map-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .toolbar-main {
    flex-direction: column;
    align-items: stretch;
    gap: 16px;
  }

  .toolbar-item {
    flex-wrap: wrap;
  }

  .batch-select-item,
  .batch-select,
  .node-search-input {
    width: 100%;
    min-width: 0;
  }

  .toolbar-side {
    justify-content: flex-start;
  }

  .map-shell,
  .map-canvas {
    min-height: 420px;
  }
}
</style>
