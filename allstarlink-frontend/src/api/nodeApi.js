import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

apiClient.interceptors.response.use(
  (response) => {
    const payload = response.data

    if (payload && typeof payload === 'object' && 'code' in payload) {
      if (payload.code === '0' || payload.code === 0 || payload.code === 200 || payload.code === '200') {
        return payload.data
      }

      return Promise.reject(new Error(payload.message || '请求失败'))
    }

    return payload
  },
  (error) => {
    console.error('API请求错误:', error)
    return Promise.reject(error)
  }
)

const SOURCE_MAP = {
  allstarlink: {
    page: '/v1/nodes/allstarlink',
    detail: ({ nodeType, nodeId }) => `/v1/nodes/allstarlink/${encodeURIComponent(nodeType)}/${nodeId}`
  },
  aredn: {
    page: '/v1/nodes/aredn',
    detail: ({ name }) => `/v1/nodes/aredn/${encodeURIComponent(name)}`
  },
  brandmeister: {
    page: '/v1/nodes/brandmeister',
    detail: ({ deviceType, nodeId }) => `/v1/nodes/brandmeister/${deviceType}/${nodeId}`
  }
}

class NodeApi {
  async getStatsOverview() {
    return apiClient.get('/v1/stats/overview')
  }

  async getDataSourceOverview() {
    return apiClient.get('/v1/datasources/overview')
  }

  async getNodePageBySource(source, params) {
    const sourceConfig = SOURCE_MAP[source]
    if (!sourceConfig) {
      throw new Error(`不支持的数据源: ${source}`)
    }

    return apiClient.get(sourceConfig.page, { params })
  }

  async getNodeDetailBySource(source, identity) {
    const sourceConfig = SOURCE_MAP[source]
    if (!sourceConfig) {
      throw new Error(`不支持的数据源: ${source}`)
    }

    return apiClient.get(sourceConfig.detail(identity))
  }

  async getAllStarLinkHistoryBatches(date) {
    return apiClient.get('/v1/map/history/allstarlink/batches', {
      params: { date }
    })
  }

  async getAllStarLinkTileMeta(batchNo) {
    return apiClient.get('/v1/map/history/allstarlink/tiles/meta', {
      params: { batchNo }
    })
  }

  async getAllStarLinkEdgesByNode(batchNo, nodeId, limit = 100) {
    return apiClient.get('/v1/map/history/allstarlink/edges/by-node', {
      params: { batchNo, nodeId, limit }
    })
  }

  async getAllStarLinkTopConnectedNodes(batchNo, limit = 20) {
    return apiClient.get('/v1/map/history/allstarlink/nodes/top-connected', {
      params: { batchNo, limit }
    })
  }

  async triggerAllStarLinkBuildBatch(batchNo) {
    return apiClient.post('/v1/map-tiles/allstarlink/build-batch', null, {
      params: { batchNo }
    })
  }

  async getAllStarLinkEdgesByBbox(params) {
    return apiClient.get('/v1/map/history/allstarlink/edges/by-bbox', {
      params
    })
  }
}

export const nodeApi = new NodeApi()

export const getStatsOverview = () => nodeApi.getStatsOverview()
export const getDataSourceOverview = () => nodeApi.getDataSourceOverview()
export const getNodePageBySource = (source, params) => nodeApi.getNodePageBySource(source, params)
export const getNodeDetailBySource = (source, identity) => nodeApi.getNodeDetailBySource(source, identity)
export const getAllStarLinkHistoryBatches = (date) => nodeApi.getAllStarLinkHistoryBatches(date)
export const getAllStarLinkTileMeta = (batchNo) => nodeApi.getAllStarLinkTileMeta(batchNo)
export const getAllStarLinkEdgesByNode = (batchNo, nodeId, limit) =>
  nodeApi.getAllStarLinkEdgesByNode(batchNo, nodeId, limit)
export const getAllStarLinkTopConnectedNodes = (batchNo, limit) =>
  nodeApi.getAllStarLinkTopConnectedNodes(batchNo, limit)
export const triggerAllStarLinkBuildBatch = (batchNo) =>
  nodeApi.triggerAllStarLinkBuildBatch(batchNo)
export const getAllStarLinkEdgesByBbox = (params) => nodeApi.getAllStarLinkEdgesByBbox(params)
