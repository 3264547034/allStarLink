<template>
  <el-card class="history-map-card" shadow="hover">
    <template #header>
      <div class="card-header">
        <div>
          <span class="card-title">历史地图</span>
        </div>
        <div class="header-actions">
          <div class="source-switch" role="tablist" aria-label="地图数据源切换">
            <div class="source-switch-thumb" :style="sourceThumbStyle"></div>
            <button
              v-for="item in sourceOptions"
              :key="item.code"
              type="button"
              class="source-switch-option"
              :class="{ 'is-active': currentSource === item.code }"
              @click="handleSourceChange(item.code)"
            >
              {{ item.label }}
            </button>
          </div>
          <el-tag :type="currentSourceMeta.tagType">{{ currentSourceMeta.label }}</el-tag>
        </div>
      </div>
    </template>

    <div class="toolbar">
      <div class="toolbar-main">
        <div class="toolbar-item batch-select-item">
          <span class="label">时间批次</span>
          <el-cascader
            v-model="selectedBatchNo"
            class="batch-select"
            placeholder="选择月-日-小时"
            :options="batchPickerOptions"
            :props="batchPickerProps"
            clearable
            filterable
            :disabled="loadingBatch"
            @change="handleBatchSelect"
          >
            <template #default="{ node, data }">
              <div class="batch-option">
                <span>{{ data.label }}</span>
                <el-tag v-if="node.isLeaf" size="small" :type="data.statusType">
                  {{ data.statusText }}
                </el-tag>
              </div>
            </template>
          </el-cascader>
        </div>

        <div class="toolbar-item search-item">
          <span class="label">节点查询</span>
          <el-input
            v-model.trim="searchNodeId"
            class="node-search-input"
            placeholder="输入 nodeId"
            clearable
            @keyup.enter="handleNodeSearch"
          />
        </div>

        <div class="toolbar-item topology-mode-item">
          <span class="label">拓扑模式</span>
          <el-radio-group v-model="topologyMode" size="small">
            <el-radio-button label="N_HOP">N-hop</el-radio-button>
            <el-radio-button label="CONNECTED_NETWORK">整个网络</el-radio-button>
          </el-radio-group>
          <el-input-number
            v-if="topologyMode === 'N_HOP'"
            v-model="subgraphHop"
            class="hop-input"
            :min="1"
            :max="20"
            :step="1"
            controls-position="right"
          />
        </div>

      </div>

      <div class="toolbar-side">
        <el-button :loading="allTopologyLoading" @click="handleAllTopologyToggle">
          {{ allTopologyEnabled ? '隐藏全节点拓扑' : '全节点拓扑' }}
        </el-button>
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
            点击地图节点或下方列表中的“定位”后，可查看该节点当前批次的一跳拓扑关系。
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
              <span>渲染边数</span>
              <strong>{{ nodeEdgeCount }}</strong>
            </div>
          </template>
        </div>

        <div class="panel-block">
          <h3>颜色说明</h3>
          <div v-if="currentSource === 'brandmeister'" class="legend-list">
            <div class="legend-item">
              <span class="legend-dot legend-dot-device"></span>
              <span>Device 节点</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot legend-dot-tg"></span>
              <span>TG 节点</span>
            </div>
          </div>
          <div v-else class="legend-list">
            <div class="legend-item">
              <span class="legend-dot legend-dot-conn-0"></span>
              <span>连接数 0 或空</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot legend-dot-conn-1"></span>
              <span>连接数 1-2</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot legend-dot-conn-2"></span>
              <span>连接数 3-5</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot legend-dot-conn-3"></span>
              <span>连接数大于 5</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="topology-table-block">
        <div class="table-header">
          <div>
          <h3>{{ topTableTitle }}</h3>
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
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import maplibregl from 'maplibre-gl'
import { LineLayer, ScatterplotLayer } from '@deck.gl/layers'
import { MapboxOverlay } from '@deck.gl/mapbox'
import 'maplibre-gl/dist/maplibre-gl.css'
import {
  getAllEdges,
  getHistoryBatches,
  getNetworkByNode,
  getNodeInfo,
  getSubgraphByNode,
  getTileMeta,
  getTopConnectedNodes,
  triggerBuildBatch
} from '@/api/nodeApi'

const DEFAULT_CENTER = [-118.114014, 33.733476]
const DEFAULT_ZOOM = 5
const TILE_SOURCE_ID = 'allstarlink-history-source'
const TILE_LAYER_ID = 'allstarlink-history-points'
const MARKER_ICON_IDS = {
  conn0: 'history-marker-conn-0',
  conn1: 'history-marker-conn-1',
  conn2: 'history-marker-conn-2',
  conn3: 'history-marker-conn-3',
  device: 'history-marker-device',
  tg: 'history-marker-tg',
  muted: 'history-marker-muted'
}
const TOP_NODE_LIMIT = 20
const TOPOLOGY_MODE_N_HOP = 'N_HOP'
const TOPOLOGY_MODE_CONNECTED_NETWORK = 'CONNECTED_NETWORK'
const SOURCE_OPTIONS = [
  {
    code: 'allstarlink',
    label: 'AllStarLink',
    tagType: 'success',
    fallbackLayerName: 'allstarlink_points'
  },
  {
    code: 'aredn',
    label: 'AREDN',
    tagType: 'warning',
    fallbackLayerName: 'aredn_points'
  },
  {
    code: 'brandmeister',
    label: 'BrandMeister',
    tagType: 'danger',
    fallbackLayerName: 'brandmeister_points'
  }
]

const mapRef = ref(null)
const currentPopup = ref(null)
const currentSource = ref(SOURCE_OPTIONS[0].code)
const availableBatchItems = ref([])
const selectedBatchNo = ref('')
const currentTileMeta = ref(null)
const loadingBatch = ref(false)
const emptyMessage = ref('')
const statusMessage = ref('正在准备历史地图。')
const searchNodeId = ref('')
const topologyMode = ref(TOPOLOGY_MODE_N_HOP)
const subgraphHop = ref(1)
const allTopologyEnabled = ref(false)
const allTopologyLoading = ref(false)
const allTopologyEdges = ref([])
const selectedNode = ref(null)
const selectedGraphEdges = ref([])
const selectedGraphNodes = ref([])
const topConnectedNodes = ref([])
const topNodesLoading = ref(false)

let mapInstance = null
let deckOverlay = null
const sourceOptions = SOURCE_OPTIONS
const batchPickerProps = {
  emitPath: false
}

const currentSourceMeta = computed(() => {
  return sourceOptions.find((item) => item.code === currentSource.value) || sourceOptions[0]
})

const sourceThumbStyle = computed(() => {
  const activeIndex = Math.max(sourceOptions.findIndex((item) => item.code === currentSource.value), 0)
  return {
    width: `calc(${100 / sourceOptions.length}% - 4px)`,
    transform: `translateX(${activeIndex * 100}%)`
  }
})

const batchOptions = computed(() => {
  // 1. 以后端返回的近 7 天批次状态作为唯一数据源，不再前端自行推断状态。
  // 2. 补齐标签、状态文案和 Element Plus 标签类型，保证控件展示字段稳定。
  // 3. selectable 直接沿用后端结果，使无数据小时保持禁用。
  return availableBatchItems.value.map((item) => ({
    batchNo: item.batchNo,
    label: item.label || formatBatchLabelFromBatchNo(item.batchNo),
    generated: item.status === 'GENERATED',
    selectable: Boolean(item.selectable),
    status: item.status,
    statusText: item.statusText || resolveBatchStatusText(item.status),
    statusType: resolveBatchStatusType(item.status)
  }))
})

const batchPickerOptions = computed(() => {
  // 1. 先按 batchNo 的 MMDD 部分把小时批次归组，形成月-日层级。
  // 2. 再把每个小时作为叶子选项，并附带状态文案和禁用标记。
  // 3. 最后转换为 cascader 需要的数组结构，保持后端返回顺序。
  const groupMap = new Map()

  batchOptions.value.forEach((item) => {
    const groupKey = item.batchNo ? item.batchNo.substring(4, 8) : 'unknown'
    const groupLabel = formatBatchDayLabel(item.batchNo)

    if (!groupMap.has(groupKey)) {
      groupMap.set(groupKey, {
        value: groupKey,
        label: groupLabel,
        children: []
      })
    }

    groupMap.get(groupKey).children.push({
      value: item.batchNo,
      label: formatBatchHourLabel(item.batchNo),
      disabled: !item.selectable,
      statusText: item.statusText,
      statusType: item.statusType
    })
  })

  return Array.from(groupMap.values())
})

const currentBatchLabel = computed(() => {
  if (!selectedBatchNo.value) {
    return '暂无批次'
  }

  const matched = batchOptions.value.find((item) => item.batchNo === selectedBatchNo.value)
  return matched?.label || selectedBatchNo.value
})

const topTableTitle = computed(() => {
  if (currentSource.value === 'brandmeister') {
    return 'BrandMeister 当前批次 TG 连接数 Top 20'
  }
  return `${currentSourceMeta.value.label} 当前批次高连接节点`
})

const latestSelectableBatchNo = computed(() => {
  const item = batchOptions.value.find((option) => option.selectable)
  return item?.batchNo || ''
})

const latestGeneratedBatchNo = computed(() => {
  const item = batchOptions.value.find((option) => option.status === 'GENERATED' && option.selectable)
  return item?.batchNo || ''
})

const latestPreferredBatchNo = computed(() => {
  return latestGeneratedBatchNo.value || latestSelectableBatchNo.value
})

const nodeEdgeCount = computed(() => selectedGraphEdges.value.length)

const focusNodeCount = computed(() => selectedGraphNodes.value.length)

const currentTopologyModeLabel = computed(() => {
  if (topologyMode.value === TOPOLOGY_MODE_CONNECTED_NETWORK) {
    return '整个网络'
  }
  return `${subgraphHop.value}-hop`
})

const isFocusMode = computed(() => Boolean(selectedNode.value?.nodeId))

const focusNodeIds = computed(() => {
  const nodeIds = []

  selectedGraphNodes.value.forEach((item) => {
    if (item?.nodeId == null) {
      return
    }
    nodeIds.push(String(item.nodeId))
  })

  return nodeIds
})

function formatBatchLabelFromBatchNo(batchNo) {
  if (!batchNo || batchNo.length < 10) {
    return batchNo || '-'
  }
  return `${batchNo.substring(4, 6)}-${batchNo.substring(6, 8)} ${batchNo.substring(8, 10)}:00`
}

function formatBatchDayLabel(batchNo) {
  if (!batchNo || batchNo.length < 8) {
    return '未知日期'
  }
  return `${batchNo.substring(4, 6)}-${batchNo.substring(6, 8)}`
}

function formatBatchHourLabel(batchNo) {
  if (!batchNo || batchNo.length < 10) {
    return batchNo || '-'
  }
  return `${batchNo.substring(8, 10)}:00`
}

function resolveBatchStatusText(status) {
  if (status === 'GENERATED') {
    return '已生成'
  }
  if (status === 'BUILDABLE') {
    return '可生成'
  }
  return '无数据'
}

function resolveBatchStatusType(status) {
  if (status === 'GENERATED') {
    return 'success'
  }
  if (status === 'BUILDABLE') {
    return 'warning'
  }
  return 'info'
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

function buildDefaultPointSize() {
  return [
    'interpolate',
    ['linear'],
    ['zoom'],
    2, 0.26,
    4, 0.32,
    6, 0.4,
    10, 0.48,
    14, 0.56
  ]
}

function createMarkerSvg(fillColor) {
  return `
    <svg xmlns="http://www.w3.org/2000/svg" width="64" height="88" viewBox="0 0 64 88">
      <path fill="${fillColor}" d="M32 2C15.432 2 2 15.432 2 32c0 22.352 24.702 47.247 28.51 50.931a2.16 2.16 0 0 0 2.98 0C37.298 79.247 62 54.352 62 32 62 15.432 48.568 2 32 2z"/>
      <circle cx="32" cy="32" r="12" fill="#ffffff"/>
    </svg>
  `.trim()
}

function loadMarkerImage(svgMarkup) {
  return new Promise((resolve, reject) => {
    const image = new Image(64, 88)
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgMarkup)}`
  })
}

async function ensureMarkerImages() {
  if (!mapInstance) {
    return
  }

  const markerDefinitions = [
    { id: MARKER_ICON_IDS.conn0, color: '#2ec4b6' },
    { id: MARKER_ICON_IDS.conn1, color: '#3a86ff' },
    { id: MARKER_ICON_IDS.conn2, color: '#ffb703' },
    { id: MARKER_ICON_IDS.conn3, color: '#ff6b35' },
    { id: MARKER_ICON_IDS.device, color: '#16a34a' },
    { id: MARKER_ICON_IDS.tg, color: '#dc2626' },
    { id: MARKER_ICON_IDS.muted, color: '#94a3b8' }
  ]

  for (const marker of markerDefinitions) {
    if (mapInstance.hasImage(marker.id)) {
      continue
    }

    const image = await loadMarkerImage(createMarkerSvg(marker.color))
    mapInstance.addImage(marker.id, image, { pixelRatio: 2 })
  }
}

function buildDefaultPointIconImage() {
  if (currentSource.value === 'brandmeister') {
    return [
      'match',
      ['get', 'bmDeviceType'],
      'tg', MARKER_ICON_IDS.tg,
      MARKER_ICON_IDS.device
    ]
  }

  return [
    'match',
    ['get', 'connectionLevel'],
    3, MARKER_ICON_IDS.conn3,
    2, MARKER_ICON_IDS.conn2,
    1, MARKER_ICON_IDS.conn1,
    MARKER_ICON_IDS.conn0
  ]
}

function buildFocusNodeLayer() {
  const nodes = []

  selectedGraphNodes.value.forEach((item) => {
    if (item?.longitude == null || item?.latitude == null) {
      return
    }
    nodes.push({
      longitude: item.longitude,
      latitude: item.latitude,
      isPrimary: Boolean(item.isPrimary)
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
    data: allTopologyEdges.value,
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
    data: selectedGraphEdges.value,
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

    mapInstance.setLayoutProperty(TILE_LAYER_ID, 'icon-image', [
      'case',
      isFocusNodeExpression,
      buildDefaultPointIconImage(),
      MARKER_ICON_IDS.muted
    ])
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'icon-opacity', [
      'case',
      isFocusNodeExpression,
      0.95,
      0.18
    ])
  } else {
    mapInstance.setLayoutProperty(TILE_LAYER_ID, 'icon-image', buildDefaultPointIconImage())
    mapInstance.setPaintProperty(TILE_LAYER_ID, 'icon-opacity', 0.95)
  }
}

function clearFocusLayers() {
  selectedNode.value = null
  selectedGraphEdges.value = []
  selectedGraphNodes.value = []
  updatePointLayerAppearance()
  updateDeckLayers()
}

function normalizeGraphPayload(payload) {
  if (!payload) {
    return { primaryNode: null, graphNodes: [] }
  }

  const nodes = Array.isArray(payload.nodes) ? payload.nodes : []
  return {
    primaryNode: nodes.find((item) => item.isPrimary) || nodes[0] || null,
    graphNodes: nodes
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

function clearAllTopologyEdges() {
  allTopologyEdges.value = []
  updateDeckLayers()
}

async function loadAllTopologyEdges(batchNo) {
  if (!batchNo) {
    clearAllTopologyEdges()
    return
  }

  allTopologyLoading.value = true

  try {
    // 1. 直接读取当前批次的全量拓扑边，避免再受视口限制影响。
    // 2. 返回结果统一做坐标过滤，保证 deck 线图层只处理可绘制数据。
    // 3. 加载完成后立即刷新叠加层，让用户看到整批次的全图连接关系。
    const payload = await getAllEdges(currentSource.value, batchNo)
    allTopologyEdges.value = normalizeEdges(payload?.edges)
    updateDeckLayers()
    statusMessage.value = `已加载 ${currentSourceMeta.value.label} 批次 ${currentBatchLabel.value} 的全节点拓扑，共 ${allTopologyEdges.value.length} 条边。`
  } catch (error) {
    allTopologyEnabled.value = false
    clearAllTopologyEdges()
    statusMessage.value = error?.message || '全节点拓扑加载失败。'
  } finally {
    allTopologyLoading.value = false
  }
}

async function ensureTileSource(tileMeta) {
  if (!mapInstance || !tileMeta?.tileUrl) {
    return
  }

  await ensureMarkerImages()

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
    type: 'symbol',
    source: TILE_SOURCE_ID,
    'source-layer': tileMeta.layerName || currentSourceMeta.value.fallbackLayerName,
    layout: {
      'icon-image': buildDefaultPointIconImage(),
      'icon-size': buildDefaultPointSize(),
      'icon-allow-overlap': true,
      'icon-ignore-placement': true,
      'icon-anchor': 'bottom'
    },
    paint: {
      'icon-opacity': 0.95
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
    const payload = await getTopConnectedNodes(currentSource.value, batchNo, TOP_NODE_LIMIT)
    const nodes = Array.isArray(payload?.nodes) ? payload.nodes : []

    // 1. BrandMeister 地图下方列表只展示 TG 节点，避免 device 和 tg 混排影响阅读。
    // 2. 过滤后再按连接数降序截断到前 20，保证表格口径和产品要求一致。
    // 3. 其他数据源仍沿用后端返回顺序，保持现有行为不变。
    if (currentSource.value === 'brandmeister') {
      topConnectedNodes.value = nodes
        .filter((item) => item?.bmDeviceType === 'tg')
        .sort((left, right) => (right?.connections ?? 0) - (left?.connections ?? 0))
        .slice(0, TOP_NODE_LIMIT)
      return
    }

    topConnectedNodes.value = nodes
  } catch (error) {
    topConnectedNodes.value = []
    throw error
  } finally {
    topNodesLoading.value = false
  }
}

async function loadNodeTopology(nodeId, options = {}) {
  if (!selectedBatchNo.value || !nodeId) {
    return
  }

  const shouldFocusMap = options.focusMap !== false

  try {
    statusMessage.value = `正在加载节点 ${nodeId} 的一跳关系。`
    const payload = topologyMode.value === TOPOLOGY_MODE_CONNECTED_NETWORK
      ? await getNetworkByNode(currentSource.value, selectedBatchNo.value, nodeId)
      : await getSubgraphByNode(currentSource.value, selectedBatchNo.value, nodeId, subgraphHop.value)
    const normalizedNodes = normalizeGraphPayload(payload)

    // 1. 查询节点拓扑后，切换到聚焦态，只显示该节点及其一跳关系。
    // 2. 再更新高亮图层，让地图只突出当前节点和其一跳邻居。
    // 3. 如果主节点有坐标，再把地图移动到该节点附近，便于观察局部拓扑。
    selectedNode.value = normalizedNodes.primaryNode
    selectedGraphNodes.value = normalizedNodes.graphNodes
    selectedGraphEdges.value = normalizeEdges(payload?.edges)
    updatePointLayerAppearance()
    updateDeckLayers()

    if (shouldFocusMap
      && selectedNode.value?.longitude != null
      && selectedNode.value?.latitude != null
      && mapInstance) {
      mapInstance.easeTo({
        center: [selectedNode.value.longitude, selectedNode.value.latitude],
        zoom: Math.max(Math.floor(mapInstance.getZoom()), 8),
        duration: 800
      })
    }

    statusMessage.value = `节点 ${nodeId} 已高亮，共加载 ${selectedGraphNodes.value.length} 个节点、${selectedGraphEdges.value.length} 条边。`
  } catch (error) {
    selectedNode.value = null
    selectedGraphNodes.value = []
    selectedGraphEdges.value = []
    updatePointLayerAppearance()
    updateDeckLayers()
    statusMessage.value = error?.message || '节点关系接口暂不可用。'
  }
}

async function handleNodeSearch() {
  const nodeId = String(searchNodeId.value || '').trim()

  // 1. 鍏堟牎楠屽綋鍓嶆槸鍚﹀凡閫夋嫨鏃堕棿鎵规锛岄伩鍏嶈姹傚彛寰勪笉鏄庣‘銆?
  // 2. 鍐嶆牎楠?nodeId 杈撳叆鏄惁涓虹┖锛屼繚鎸佹墜鍔ㄦ煡璇㈠叆鍙ｇ殑浜や簰鏄庣‘銆?
  // 3. 鏈€鍚庡鐢ㄥ凡鏈夌殑鑺傜偣鎷撴墤鍔犺浇閫昏緫锛岄伩鍏嶉噸澶嶅疄鐜般€?
  if (!selectedBatchNo.value) {
    statusMessage.value = '璇峰厛閫夋嫨涓€涓皬鏃舵壒娆°€?'
    return
  }
  if (!nodeId) {
    statusMessage.value = '璇疯緭鍏ラ渶瑕佹煡璇㈢殑鑺傜偣 ID銆?'
    return
  }

  await loadNodeTopology(nodeId)
}

async function handleAllTopologyToggle() {
  // 1. 再次点击时直接关闭全图拓扑叠加层，恢复仅看点位或节点聚焦的状态。
  // 2. 首次开启前先校验当前批次，避免按钮在空批次上发起无效请求。
  // 3. 开启后复用全量边接口加载整批次边缓存，并保持开关状态供后续批次切换复用。
  if (allTopologyEnabled.value) {
    allTopologyEnabled.value = false
    clearAllTopologyEdges()
    statusMessage.value = '已关闭全节点拓扑渲染。'
    return
  }

  if (!selectedBatchNo.value) {
    statusMessage.value = '请先选择一个小时批次。'
    return
  }

  allTopologyEnabled.value = true
  await loadAllTopologyEdges(selectedBatchNo.value)
}

async function handleLocateTopNode(row) {
  if (!row?.nodeId) {
    return
  }

  await loadNodeTopology(String(row.nodeId))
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
  const nodeId = properties.nodeId || properties.nodeid || null
  if (!nodeId) {
    return null
  }

  /* 获取要素坐标用于弹窗定位 */
  let coordinates = null
  const geometry = features[0].geometry
  if (geometry && geometry.type === 'Point') {
    coordinates = geometry.coordinates.slice()
  } else if (event.lngLat) {
    coordinates = [event.lngLat.lng, event.lngLat.lat]
  }

  return { nodeId, coordinates }
}

function buildPopupContent(data) {
  if (!data) return '<div class="popup-error">无节点信息</div>'

  const rows = []

  const addRow = (label, value) => {
    if (value !== null && value !== undefined && value !== '') {
      rows.push(`<div class="popup-row"><span class="popup-label">${label}</span><span class="popup-value">${value}</span></div>`)
    }
  }

  addRow('节点 ID', data.nodeId)
  addRow('呼号', data.callsign)
  addRow('名称', data.siteName || data.name)
  addRow('位置', data.location)
  addRow('国家', data.country)
  addRow('频率', data.frequency)
  addRow('亚音频', data.tone)
  addRow('连接数', data.connections)
  addRow('最后在线', data.lastSeen)
  addRow('硬件', data.hardware)
  addRow('固件版本', data.firmware || data.firmwareVersion)

  return `<div class="popup-content">${rows.join('')}</div>`
}

function bindMapEvents() {
  if (!mapInstance) {
    return
  }

  mapInstance.on('click', async (event) => {
    const feature = resolveClickedNodeId(event)
    if (!feature || !feature.nodeId) {
      clearFocusLayers()
      statusMessage.value = '已退出节点聚焦，恢复普通地图浏览。'
      return
    }

    const { nodeId, coordinates } = feature

    /* 1. 关闭已有弹窗 */
    if (currentPopup.value) {
      currentPopup.value.remove()
      currentPopup.value = null
    }

    /* 2. 创建 MapLibre Popup 显示加载状态 */
    if (coordinates) {
      const popup = new maplibregl.Popup({
        closeButton: true,
        closeOnClick: false,
        maxWidth: '360px',
        className: 'node-info-popup'
      })
        .setLngLat(coordinates)
        .setHTML('<div class="popup-loading">加载中...</div>')
        .addTo(mapInstance)
      currentPopup.value = popup
    }

    /* 3. 获取节点详情并更新弹窗内容 */
    try {
      const data = await getNodeInfo(currentSource.value, nodeId)
      if (currentPopup.value) {
        currentPopup.value.setHTML(buildPopupContent(data))
      }
    } catch (error) {
      console.error('获取节点信息失败:', error)
      if (currentPopup.value) {
        currentPopup.value.setHTML('<div class="popup-error">加载节点信息失败</div>')
      }
    }

    /* 4. 加载节点拓扑 */
    await loadNodeTopology(nodeId)
  })

  mapInstance.on('mousemove', (event) => {
    const feature = resolveClickedNodeId(event)
    mapInstance.getCanvas().style.cursor = feature ? 'pointer' : ''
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

async function loadAvailableBatchItems() {
  try {
    // 1. 按当前数据源从后端加载近 7 天批次状态。
    // 2. 后端已完成 Neo4j 数据判断、本地文件判断和 Redis 缓存处理。
    // 3. 前端只保存原始批次项，后续展示字段由 computed 统一转换。
    const payload = await getHistoryBatches(currentSource.value)
    availableBatchItems.value = Array.isArray(payload?.batches) ? payload.batches : []
  } catch (error) {
    availableBatchItems.value = []
    statusMessage.value = error?.message || '批次状态加载失败。'
  }
}

async function loadTileMeta(batchNo) {
  currentTileMeta.value = await getTileMeta(currentSource.value, batchNo)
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
    statusMessage.value = `批次 ${selectedOption.label} 无数据，无法生成地图。`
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
      statusMessage.value = `${currentSourceMeta.value.label} 批次 ${batchNo} 尚未就绪，正在触发生成。`
      await triggerBuildBatch(currentSource.value, batchNo)
      await loadAvailableBatchItems()
      await loadTopConnectedNodes(batchNo)
    }

    const tileMeta = await loadTileMeta(batchNo)
    clearFocusLayers()
    await ensureTileSource(tileMeta)
    moveToDefaultView(tileMeta)
    if (allTopologyEnabled.value) {
      await loadAllTopologyEdges(batchNo)
    } else {
      clearAllTopologyEdges()
    }
    statusMessage.value = `已切换到 ${currentSourceMeta.value.label} 批次 ${currentBatchLabel.value}。`
    updateDeckLayers()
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

async function reloadCurrentBatch() {
  if (!selectedBatchNo.value) {
    statusMessage.value = '请先选择一个小时批次。'
    return
  }
  await renderBatch(selectedBatchNo.value)
}

async function handleSourceChange(source) {
  if (!source || source === currentSource.value) {
    return
  }

  // 1. 先切换当前数据源并清空旧批次、瓦片、表格和拓扑状态。
  // 2. 再重新加载该数据源近 7 天批次状态，并选择最新可用批次。
  // 3. 最后渲染新批次，保证地图、拓扑缓存和表格都跟随数据源同步切换。
  currentSource.value = source
  availableBatchItems.value = []
  selectedBatchNo.value = ''
  currentTileMeta.value = null
  emptyMessage.value = ''
  topConnectedNodes.value = []
  allTopologyEdges.value = []
  clearFocusLayers()
  updateDeckLayers()
  statusMessage.value = `正在切换到 ${currentSourceMeta.value.label} 地图数据源。`

  await loadAvailableBatchItems()
  selectedBatchNo.value = latestPreferredBatchNo.value
  await renderBatch(selectedBatchNo.value)
}

watch([topologyMode, subgraphHop], async ([nextMode, nextHop], [prevMode, prevHop]) => {
  if (nextMode === prevMode && nextHop === prevHop) {
    return
  }

  if (!selectedNode.value?.nodeId || !selectedBatchNo.value) {
    return
  }

  // 1. 先监听拓扑模式和 hop 级别，确保用户切换参数后立即触发当前节点的重算。
  // 2. 再复用现有节点拓扑查询逻辑，避免维护多套请求与高亮状态。
  // 3. 若当前节点已被选中，则无需再次点击，直接按新参数刷新地图聚焦结果。
  await loadNodeTopology(String(selectedNode.value.nodeId), { focusMap: false })
})

onMounted(async () => {
  // 1. 先初始化底图和 deck 叠加层，不阻塞批次加载。
  // 2. 再预加载近 30 天批次状态，用于月-日-小时控件展示”无数据 / 可生成 / 已生成”。
  // 3. 默认优先渲染最新已生成批次，否则选择最新可生成批次并触发构建。
  await nextTick()

  // 地图初始化和批次加载互相独立，任一失败不影响另一方。
  const mapInitPromise = initMap().catch((error) => {
    console.error('地图初始化失败:', error)
  })

  await loadAvailableBatchItems()

  await mapInitPromise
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

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.source-switch {
  position: relative;
  display: inline-grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: center;
  min-width: 360px;
  width: 420px;
  padding: 4px;
  border-radius: 999px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border: 1px solid rgba(37, 99, 235, 0.24);
  overflow: hidden;
}

.source-switch-thumb {
  position: absolute;
  top: 4px;
  bottom: 4px;
  left: 4px;
  border-radius: 999px;
  background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.22);
  transition: transform 0.26s ease;
}

.source-switch-option {
  position: relative;
  z-index: 1;
  min-width: 0;
  padding: 10px 18px;
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
  cursor: pointer;
  transition: color 0.2s ease;
}

.source-switch-option.is-active {
  color: #ffffff;
}

.card-title {
  display: block;
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  padding: 14px 16px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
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
  color: var(--text-primary);
  font-weight: 600;
}

.map-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 18px;
  margin-bottom: 20px;
}

.map-shell {
  position: relative;
  min-height: 720px;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid #dbe4f0;
  background: #dbeafe;
}

.map-canvas {
  width: 100%;
  height: 100%;
  min-height: 720px;
}

.map-mask {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--text-secondary);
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
  background: var(--bg-card);
}

.panel-block h3 {
  margin: 0 0 12px;
  font-size: 15px;
  color: var(--text-primary);
}

.panel-block p {
  margin: 0;
  line-height: 1.7;
  color: var(--text-primary);
}

.detail-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  color: var(--text-secondary);
}

.detail-row strong {
  color: var(--text-primary);
}

.muted {
  color: var(--text-secondary) !important;
}

.legend-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-secondary);
  font-size: 13px;
}

.legend-dot {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 999px;
  border: 1px solid rgba(15, 23, 42, 0.16);
  flex: 0 0 auto;
}

.legend-dot-device {
  background-color: #16a34a !important;
  border-color: #16a34a !important;
}

.legend-dot-tg {
  background-color: #dc2626 !important;
  border-color: #dc2626 !important;
}

.legend-dot-conn-0 {
  background-color: #2ec4b6 !important;
  border-color: #2ec4b6 !important;
}

.legend-dot-conn-1 {
  background-color: #3a86ff !important;
  border-color: #3a86ff !important;
}

.legend-dot-conn-2 {
  background-color: #ffb703 !important;
  border-color: #ffb703 !important;
}

.legend-dot-conn-3 {
  background-color: #ff6b35 !important;
  border-color: #ff6b35 !important;
}

.topology-table-block {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  background: var(--bg-card);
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
  color: var(--text-primary);
}

.table-header p {
  margin: 0;
  color: var(--text-secondary);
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
  .card-header,
  .header-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .source-switch {
    width: 100%;
    min-width: 0;
    max-width: 100%;
  }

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
    min-height: 500px;
  }
}

/* 节点信息弹窗 Popup 样式 */
.node-info-popup .maplibregl-popup-content {
  padding: 0;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.node-info-popup .popup-content {
  padding: 12px 16px;
  max-height: 400px;
  overflow-y: auto;
}

.node-info-popup .popup-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 5px 0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
  line-height: 1.5;
}

.node-info-popup .popup-row:last-child {
  border-bottom: none;
}

.node-info-popup .popup-label {
  color: #888;
  flex-shrink: 0;
  margin-right: 12px;
  font-size: 12px;
}

.node-info-popup .popup-value {
  color: #333;
  font-weight: 500;
  text-align: right;
  word-break: break-all;
  font-size: 13px;
}

.node-info-popup .popup-loading,
.node-info-popup .popup-error {
  padding: 24px 28px;
  text-align: center;
  color: #999;
  font-size: 14px;
}

.node-info-popup .popup-error {
  color: #e74c3c;
}
</style>
