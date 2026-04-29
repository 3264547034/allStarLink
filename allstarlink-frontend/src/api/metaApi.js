import httpClient from './httpClient'

export const listMetaSchemas = (params) => httpClient.get('/v1/meta/schemas', { params })
export const listMetaTables = (params) => httpClient.get('/v1/meta/tables', { params })
export const listMetaFields = (params) => httpClient.get('/v1/meta/fields', { params })
