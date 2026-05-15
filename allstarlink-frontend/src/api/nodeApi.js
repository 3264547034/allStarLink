import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api',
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

  async getNodeDataSourceOverview() {
    return apiClient.get('/v1/nodes/datasource-overview')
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

  async getHistoryBatches(source, date) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/batches`, {
      params: { date }
    })
  }

  async getTileMeta(source, batchNo) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/tiles/meta`, {
      params: { batchNo }
    })
  }

  async getSubgraphByNode(source, batchNo, nodeId, hop) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/subgraph/by-node`, {
      params: { batchNo, nodeId, hop }
    })
  }

  async getNetworkByNode(source, batchNo, nodeId) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/network/by-node`, {
      params: { batchNo, nodeId }
    })
  }

  async getAllEdges(source, batchNo) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/edges/all`, {
      params: { batchNo }
    })
  }

  async getTopConnectedNodes(source, batchNo, limit = 20) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/nodes/top-connected`, {
      params: { batchNo, limit }
    })
  }

  async triggerBuildBatch(source, batchNo) {
    return apiClient.post(`/v1/map-tiles/${encodeURIComponent(source)}/build-batch`, null, {
      params: { batchNo }
    })
  }

  async getEdgesByBbox(source, params) {
    return apiClient.get(`/v1/map/history/${encodeURIComponent(source)}/edges/by-bbox`, {
      params
    })
  }

  /**
   * 获取节点详细信息（用于地图点击）
   * @param {string} source - 数据源（allstarlink/aredn/brandmeister）
   * @param {string} nodeId - 节点ID
   * @returns {Promise} 节点详细信息
   */
  async getNodeInfo(source, nodeId) {
    return apiClient.get(`/v1/nodes/info/${encodeURIComponent(source)}/${encodeURIComponent(nodeId)}`)
  }
}

export const nodeApi = new NodeApi()

export const getStatsOverview = () => nodeApi.getStatsOverview()
export const getNodeDataSourceOverview = () => nodeApi.getNodeDataSourceOverview()
export const getNodePageBySource = (source, params) => nodeApi.getNodePageBySource(source, params)
export const getNodeDetailBySource = (source, identity) => nodeApi.getNodeDetailBySource(source, identity)
export const getHistoryBatches = (source, date) => nodeApi.getHistoryBatches(source, date)
export const getTileMeta = (source, batchNo) => nodeApi.getTileMeta(source, batchNo)
export const getSubgraphByNode = (source, batchNo, nodeId, hop) =>
  nodeApi.getSubgraphByNode(source, batchNo, nodeId, hop)
export const getNetworkByNode = (source, batchNo, nodeId) =>
  nodeApi.getNetworkByNode(source, batchNo, nodeId)
export const getAllEdges = (source, batchNo) =>
  nodeApi.getAllEdges(source, batchNo)
export const getTopConnectedNodes = (source, batchNo, limit) =>
  nodeApi.getTopConnectedNodes(source, batchNo, limit)
export const triggerBuildBatch = (source, batchNo) =>
  nodeApi.triggerBuildBatch(source, batchNo)
export const getEdgesByBbox = (source, params) => nodeApi.getEdgesByBbox(source, params)
export const getNodeInfo = (source, nodeId) => nodeApi.getNodeInfo(source, nodeId)
