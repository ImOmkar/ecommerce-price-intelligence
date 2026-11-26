
import { useState } from 'react'
import { searchProducts } from '../services/api'

export default function useProductSearch() {
  const [results, setResults] = useState([])
  const [query, setQuery] = useState(null)
  const [retailerErrors, setRetailerErrors] = useState([])
  const [persistence, setPersistence] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const search = async (payload) => {
    setLoading(true)
    setError('')

    try {
      const response = await searchProducts(payload)

      if (!response.success) {
        throw new Error(
          response.errors
            ? Object.values(response.errors).join(' ')
            : 'Unable to complete product search.'
        )
      }

      const data = response.data || {}

      setResults(data.results || [])
      setQuery(data.query || payload)
      setRetailerErrors(data.retailer_errors || [])
      setPersistence(data.persistence || [])

      return data
    } catch (err) {
      const message =
        err.response?.data?.errors
          ? Object.values(err.response.data.errors).join(' ')
          : err.response?.data?.message ||
            err.message ||
            'Something went wrong while searching.'

      setError(message)
      setResults([])
      setRetailerErrors([])
      setPersistence([])

      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    results,
    query,
    retailerErrors,
    persistence,
    loading,
    error,
    search,
  }
}
