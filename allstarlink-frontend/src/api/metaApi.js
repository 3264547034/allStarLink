import httpClient from './httpClient'

export const listMetaSchemas = (params) => httpClient.get('/v1/meta/schemas', { params })
export const getMetaSchemaDetail = (id) => httpClient.get(`/v1/meta/schemas/${id}`)
export const createMetaSchema = (payload) => httpClient.post('/v1/meta/schemas', payload)
export const updateMetaSchema = (id, payload) => httpClient.put(`/v1/meta/schemas/${id}`, payload)
export const deleteMetaSchema = (id) => httpClient.delete(`/v1/meta/schemas/${id}`)
export const syncMetaSchema = (id) => httpClient.post(`/v1/meta/schemas/${id}/sync`)

export const listMetaTables = (params) => httpClient.get('/v1/meta/tables', { params })
export const getMetaTableDetail = (id) => httpClient.get(`/v1/meta/tables/${id}`)
export const updateMetaTable = (id, payload) => httpClient.put(`/v1/meta/tables/${id}`, payload)

export const listMetaFields = (params) => httpClient.get('/v1/meta/fields', { params })
export const getMetaFieldDetail = (id) => httpClient.get(`/v1/meta/fields/${id}`)
export const updateMetaField = (id, payload) => httpClient.put(`/v1/meta/fields/${id}`, payload)
