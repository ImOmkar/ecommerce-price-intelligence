
import axios from 'axios'

const api = axios.create({
  baseURL: '/',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 180000,
})

// used for refresh jobs
// export const searchProducts = async (payload, refresh = true) => {
//   const response = await api.post(
//     `/api/search?refresh=${refresh}`,
//     payload
//   )
//   return response.data
// }

export const searchProducts = async (payload) => {
  const response = await api.post('/api/search', payload)
  return response.data
}

// export const getSearchRefreshStatus = async (model) => {
//   const response = await api.get('/api/search/status', {
//     params: { model },
//   })
//   return response.data
// }

export const getProductDetails = async (productId) => {
  const response = await api.get(`/api/product/${productId}`)
  return response.data
}

export const getProductOffers = async (productId) => {
  const response = await api.get(`/api/offers/${productId}`)
  return response.data
}

export const getPriceHistory = async (productId) => {
  const response = await api.get(`/api/price-history/${productId}`)
  return response.data
}

export const checkBackendHealth = async () => {
  const response = await api.get('/health')
  return response.data
}

export default api
