import axios from 'axios'

const httpClient = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json'
  }
})

httpClient.interceptors.response.use(
  (response) => {
    const payload = response.data

    if (payload && typeof payload === 'object' && 'code' in payload) {
      if (payload.code === '0' || payload.code === 0 || payload.code === '200' || payload.code === 200) {
        return payload.data
      }
      return Promise.reject(new Error(payload.message || '请求失败'))
    }

    return payload
  },
  (error) => {
    console.error('API request failed:', error)
    return Promise.reject(error)
  }
)

export default httpClient
