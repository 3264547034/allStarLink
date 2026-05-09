import httpClient from './httpClient'

export const listMetrics = (params) => httpClient.get('/v1/metrics', { params })
export const createMetric = (payload) => httpClient.post('/v1/metrics', payload)
export const updateMetric = (id, payload) => httpClient.put(`/v1/metrics/${id}`, payload)
export const getMetricDetail = (id) => httpClient.get(`/v1/metrics/${id}`)
export const deleteMetric = (id) => httpClient.delete(`/v1/metrics/${id}`)
export const executeMetric = (payload) => httpClient.post('/v1/metric-query/metrics/execute', payload)

export const previewSql = (payload) => httpClient.post('/v1/metric-sql/preview', payload)

export const listMetricCards = (params) => httpClient.get('/v1/metric-cards', { params })
export const createMetricCard = (payload) => httpClient.post('/v1/metric-cards', payload)
export const updateMetricCard = (id, payload) => httpClient.put(`/v1/metric-cards/${id}`, payload)
export const getMetricCardDetail = (id) => httpClient.get(`/v1/metric-cards/${id}`)
export const deleteMetricCard = (id) => httpClient.delete(`/v1/metric-cards/${id}`)
export const executeMetricCard = (payload) => httpClient.post('/v1/metric-query/metric-cards/execute', payload)
