import httpClient from './httpClient'

export const listDashboards = (params) => httpClient.get('/v1/dashboards', { params })

export const createDashboard = (payload) => httpClient.post('/v1/dashboards', payload)

export const updateDashboard = (id, payload) => httpClient.put(`/v1/dashboards/${id}`, payload)

export const getDashboardDetail = (id) => httpClient.get(`/v1/dashboards/${id}`)

export const deleteDashboard = (id) => httpClient.delete(`/v1/dashboards/${id}`)

export const getDefaultDashboard = () => httpClient.get('/v1/dashboards/default')