
import axios from 'axios'

const api = axios.create({
  baseURL: '/',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
})

export const searchProducts = async (payload) => {
  const response = await api.post('/api/search', payload)
  return response.data
}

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
