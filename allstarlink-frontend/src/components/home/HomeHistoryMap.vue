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
        <div class="toolbar-item slider-item">
          <span class="label">时间批次</span>
          <el-slider
            v-model="batchIndex"
            :min="0"
            :max="sliderMax"
            :step="1"
            :show-tooltip="false"
            :disabled="!availableBatches.length || loadingBatch"
            @change="handleBatchChange"
          />
          <span class="batch-label">{{ currentBatchLabel }}</span>
        </div>

        <div class="toolbar-item switch-item">
          <span class="label">视口关系</span>
          <el-switch v-model="viewportEdgeEnabled" @change="handleViewportToggle" />
        </div>
      </div>

      <div class="toolbar-side">
        <el-button @click="renderDefaultBatch">默认渲染</el-button>
        <el-button :loading="loadingBatch" @click="reloadCurrentBatch">刷新地图</el-button>
      </div>
    </div>

    <div class="map-layout">
      <div class="map-shell">
        <div ref="mapRef" class="map-canvas"></div>
        <div v-if="loadingBatch" class="map-mask">正在加载历史地图...</div>
        <div v-else-if="emptyMessage" class="map-mask is-empty">{{ emptyMessage }}</div>
      </div>

      <div class="info-panel">
        <div class="panel-block">
          <h3>当前批次</h3>
          <p>{{ currentBatchLabel }}</p>
          <p class="muted">缩放到城市级后可查看更多细节，点击节点会加载一跳连接。</p>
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
          <p v-else class="muted">点击地图上的节点后，这里会显示该节点和一跳关系摘要。</p>
        </div>

        <div class="panel-block">
          <h3>状态提示</h3>
          <p class="muted">{{ statusMessage }}</p>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import maplibregl from 'maplibre-gl'
import { ScatterplotLayer, LineLayer } from '@deck.gl/layers'
import { MapboxOverlay } from '@deck.gl/mapbox'
import 'maplibre-gl/dist/maplibre-gl.css'
import {
  getAllStarLinkEdgesByBbox,
  getAllStarLinkEdgesByNode,
  getAllStarLinkHistoryBatches,
  getAllStarLinkTileMeta
} from '@/api/nodeApi'

const DEFAULT_CENTER = [-118.114014, 33.733476]
const DEFAULT_ZOOM = 5
const DEFAULT_RENDER_BATCH_NO = '2026041723'
const TILE_SOURCE_ID = 'allstarlink-history-source'
const TILE_LAYER_ID = 'allstarlink-history-points'
const VIEWPORT_EDGE_LIMIT = 300

const mapRef = ref(null)
const availableBatches = ref([])
const batchIndex = ref(0)
const currentTileMeta = ref(null)
const loadingBatch = ref(false)
const emptyMessage = ref('')
const statusMessage = ref('正在准备历史地图。')
const viewportEdgeEnabled = ref(false)
const selectedNode = ref(null)
const selectedEdges = ref([])
const viewportEdges = ref([])

let mapInstance = null
let deckOverlay = null

const sliderMax = computed(() => Math.max(availableBatches.value.length - 1, 0))

const currentBatch = computed(() => {
  return availableBatches.value[batchIndex.value] || null
})

const currentBatchLabel = computed(() => {
  if (!currentBatch.value) {
    return '暂无批次'
  }

  return currentBatch.value.label || currentBatch.value.batchNo || '未知批次'
})

const nodeEdgeCount = computed(() => selectedEdges.value.length)

const buildBaseStyle = () => {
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

const buildHighlightLayer = () => {
  const nodes = []

  if (selectedNode.value?.longitude != null && selectedNode.value?.latitude != null) {
    nodes.push({
      longitude: selectedNode.value.longitude,
      latitude: selectedNode.value.latitude,
      isPrimary: true
    })
  }

  selectedEdges.value.forEach((item) => {
    if (item.sourceNodeId === selectedNode.value?.nodeId) {
      nodes.push({
        longitude: item.targetLng,
        latitude: item.targetLat,
        isPrimary: false
      })
      return
    }

    if (item.targetNodeId === selectedNode.value?.nodeId) {
      nodes.push({
        longitude: item.sourceLng,
        latitude: item.sourceLat,
        isPrimary: false
      })
    }
  })

  return new ScatterplotLayer({
    id: 'selected-node-layer',
    data: nodes,
    pickable: false,
    stroked: true,
    filled: true,
    radiusUnits: 'pixels',
    getRadius: (item) => (item.isPrimary ? 12 : 8),
    getFillColor: (item) => (item.isPrimary ? [255, 107, 53, 220] : [255, 214, 10, 180]),
    getLineColor: () => [255, 255, 255, 240],
    getLineWidth: 1
  })
}

const buildNodeEdgeLayer = () => {
  return new LineLayer({
    id: 'selected-edge-layer',
    data: selectedEdges.value,
    pickable: false,
    getSourcePosition: (item) => [item.sourceLng, item.sourceLat],
    getTargetPosition: (item) => [item.targetLng, item.targetLat],
    getColor: () => [255, 159, 28, 220],
    getWidth: 2,
    widthUnits: 'pixels'
  })
}

const buildViewportEdgeLayer = () => {
  return new LineLayer({
    id: 'viewport-edge-layer',
    data: viewportEdges.value,
    pickable: false,
    getSourcePosition: (item) => [item.sourceLng, item.sourceLat],
    getTargetPosition: (item) => [item.targetLng, item.targetLat],
    getColor: () => [0, 191, 255, 120],
    getWidth: 1,
    widthUnits: 'pixels'
  })
}

const updateDeckLayers = () => {
  if (!deckOverlay) {
    return
  }

  deckOverlay.setProps({
    layers: [
      buildViewportEdgeLayer(),
      buildNodeEdgeLayer(),
      buildHighlightLayer()
    ]
  })
}

const clearRelationLayers = () => {
  selectedNode.value = null
  selectedEdges.value = []
  viewportEdges.value = []
  updateDeckLayers()
}

const normalizeNodePayload = (payload) => {
  if (!payload) {
    return null
  }

  const primaryNode = Array.isArray(payload.nodes)
    ? payload.nodes.find((item) => item.isPrimary) || payload.nodes[0]
    : null

  if (!primaryNode) {
    return null
  }

  return {
    nodeId: primaryNode.nodeId,
    callsign: primaryNode.callsign,
    location: primaryNode.location,
    country: primaryNode.country,
    connections: primaryNode.connections,
    longitude: primaryNode.longitude,
    latitude: primaryNode.latitude
  }
}

const normalizeEdges = (edges) => {
  if (!Array.isArray(edges)) {
    return []
  }

  return edges.filter((item) => {
    return item && item.sourceLng != null && item.sourceLat != null && item.targetLng != null && item.targetLat != null
  })
}

const ensureTileSource = (tileMeta) => {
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
      'circle-radius': [
        'interpolate',
        ['linear'],
        ['zoom'],
        2, 5,
        4, 7,
        6, 9,
        10, 11,
        14, 14
      ],
      'circle-color': [
        'match',
        ['get', 'connectionLevel'],
        3, '#ff6b35',
        2, '#ffb703',
        1, '#3a86ff',
        '#2ec4b6'
      ],
      'circle-opacity': 0.95,
      'circle-stroke-width': 1.5,
      'circle-stroke-color': '#ffffff'
    }
  })
}

const moveToDefaultView = (tileMeta) => {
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

const fetchViewportEdges = async () => {
  if (!mapInstance || !viewportEdgeEnabled.value || !currentBatch.value) {
    viewportEdges.value = []
    updateDeckLayers()
    return
  }

  const bounds = mapInstance.getBounds()
  const zoom = Math.floor(mapInstance.getZoom())

  if (!bounds || zoom < 4) {
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = '当前缩放级别较低，已暂停视口关系线渲染。'
    return
  }

  try {
    const payload = await getAllStarLinkEdgesByBbox({
      batchNo: currentBatch.value.batchNo,
      west: bounds.getWest(),
      south: bounds.getSouth(),
      east: bounds.getEast(),
      north: bounds.getNorth(),
      zoom,
      limit: VIEWPORT_EDGE_LIMIT
    })

    viewportEdges.value = normalizeEdges(payload?.edges)
    updateDeckLayers()
    statusMessage.value = `当前视口已加载 ${viewportEdges.value.length} 条关系线。`
  } catch (error) {
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = error?.message || '视口关系接口暂不可用，已跳过本次加载。'
  }
}

const loadNodeEdges = async (nodeId) => {
  if (!currentBatch.value?.batchNo || !nodeId) {
    return
  }

  try {
    statusMessage.value = `正在加载节点 ${nodeId} 的一跳关系。`
    const payload = await getAllStarLinkEdgesByNode(currentBatch.value.batchNo, nodeId, 100)
    selectedNode.value = normalizeNodePayload(payload)
    selectedEdges.value = normalizeEdges(payload?.edges)
    updateDeckLayers()
    statusMessage.value = `节点 ${nodeId} 已加载 ${selectedEdges.value.length} 条一跳关系。`
  } catch (error) {
    selectedNode.value = null
    selectedEdges.value = []
    updateDeckLayers()
    statusMessage.value = error?.message || '节点关系接口暂不可用。'
  }
}

const resolveClickedNodeId = (event) => {
  if (!mapInstance || !event?.point) {
    return null
  }

  if (!mapInstance.getLayer(TILE_LAYER_ID)) {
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

const bindMapEvents = () => {
  if (!mapInstance) {
    return
  }

  mapInstance.on('click', async (event) => {
    const nodeId = resolveClickedNodeId(event)
    if (!nodeId) {
      return
    }

    await loadNodeEdges(nodeId)
  })

  mapInstance.on('mousemove', (event) => {
    const nodeId = resolveClickedNodeId(event)
    mapInstance.getCanvas().style.cursor = nodeId ? 'pointer' : ''
  })

  mapInstance.on('moveend', () => {
    if (viewportEdgeEnabled.value) {
      fetchViewportEdges()
    }
  })

  mapInstance.on('zoomend', () => {
    if (viewportEdgeEnabled.value) {
      fetchViewportEdges()
    }
  })
}

const initMap = async () => {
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

const loadTileMeta = async (batchNo) => {
  const payload = await getAllStarLinkTileMeta(batchNo)
  currentTileMeta.value = payload || null
  return currentTileMeta.value
}

const loadBatchList = async () => {
  try {
    const currentDate = new Date().toISOString().slice(0, 10)
    const payload = await getAllStarLinkHistoryBatches(currentDate)
    availableBatches.value = Array.isArray(payload?.batches) ? payload.batches : []
    batchIndex.value = availableBatches.value.length ? availableBatches.value.length - 1 : 0
  } catch (error) {
    availableBatches.value = []
    batchIndex.value = 0
    emptyMessage.value = error?.message || '历史批次接口暂不可用。'
  }
}

const switchBatch = async () => {
  if (!currentBatch.value?.batchNo) {
    emptyMessage.value = '当前没有可展示的历史批次。'
    return
  }

  loadingBatch.value = true
  emptyMessage.value = ''

  try {
    // 1. 先按当前批次读取瓦片元信息，确保前端知道应该加载哪组 tiles。
    // 2. 再把旧关系图层清空，避免切换批次后仍然显示上一个小时的节点关系。
    // 3. 最后更新 MapLibre 的矢量瓦片 source/layer，并把视角移动到该批次默认范围。
    const tileMeta = await loadTileMeta(currentBatch.value.batchNo)
    clearRelationLayers()
    ensureTileSource(tileMeta)
    moveToDefaultView(tileMeta)
    statusMessage.value = `已切换到批次 ${currentBatchLabel.value}。`

    if (viewportEdgeEnabled.value) {
      await fetchViewportEdges()
    }
  } catch (error) {
    emptyMessage.value = error?.message || '历史地图接口暂不可用。'
    statusMessage.value = emptyMessage.value
  } finally {
    loadingBatch.value = false
  }
}

const handleBatchChange = async () => {
  await switchBatch()
}

const handleViewportToggle = async () => {
  if (!viewportEdgeEnabled.value) {
    viewportEdges.value = []
    updateDeckLayers()
    statusMessage.value = '已关闭视口关系线图层。'
    return
  }

  await fetchViewportEdges()
}

const reloadCurrentBatch = async () => {
  await switchBatch()
}

const renderDefaultBatch = async () => {
  loadingBatch.value = true
  emptyMessage.value = ''

  try {
    // 1. 先固定使用默认批次号，便于联调时直接验证指定切片是否可访问。
    // 2. 再主动拉取该批次的瓦片元信息，并替换当前地图的矢量瓦片 source/layer。
    // 3. 最后把该批次同步到滑条和状态区，保证页面显示和实际渲染目标一致。
    const tileMeta = await loadTileMeta(DEFAULT_RENDER_BATCH_NO)
    currentTileMeta.value = tileMeta

    const existingIndex = availableBatches.value.findIndex((item) => item.batchNo === DEFAULT_RENDER_BATCH_NO)
    if (existingIndex >= 0) {
      batchIndex.value = existingIndex
    } else {
      availableBatches.value.push({
        batchNo: DEFAULT_RENDER_BATCH_NO,
        label: DEFAULT_RENDER_BATCH_NO,
        hasPoints: true,
        hasEdges: true
      })
      batchIndex.value = availableBatches.value.length - 1
    }

    clearRelationLayers()
    ensureTileSource(tileMeta)
    moveToDefaultView(tileMeta)
    statusMessage.value = `已按默认批次 ${DEFAULT_RENDER_BATCH_NO} 渲染地图。`

    if (viewportEdgeEnabled.value) {
      await fetchViewportEdges()
    }
  } catch (error) {
    emptyMessage.value = error?.message || '默认批次渲染失败。'
    statusMessage.value = emptyMessage.value
  } finally {
    loadingBatch.value = false
  }
}

onMounted(async () => {
  // 1. 先初始化底图容器和 deck overlay，保证后续切换批次时地图实例已就绪。
  await nextTick()
  await initMap()

  // 2. 再加载批次列表，用于保留滑条和页面状态。
  await loadBatchList()

  // 3. 测试阶段首次进入页面直接渲染固定批次，避免先落到当天无瓦片批次。
  await renderDefaultBatch()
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

.slider-item {
  flex: 1;
  min-width: 0;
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

.batch-label {
  min-width: 88px;
  color: #2563eb;
  font-weight: 600;
}

.map-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 16px;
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

  .toolbar-side {
    justify-content: flex-start;
  }

  .map-shell,
  .map-canvas {
    min-height: 420px;
  }
}
</style>
