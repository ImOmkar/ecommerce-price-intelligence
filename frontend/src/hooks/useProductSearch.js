// import { useState } from 'react'
// import {
//   searchProducts,
//   getSearchRefreshStatus,
// } from '../services/api'

// const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

// export default function useProductSearch() {
//   const [results, setResults] = useState([])
//   const [query, setQuery] = useState(null)
//   const [retailerErrors, setRetailerErrors] = useState([])
//   const [persistence, setPersistence] = useState([])
//   const [retailerRefreshStatus, setRetailerRefreshStatus] = useState([])
//   const [loading, setLoading] = useState(false)
//   const [refreshing, setRefreshing] = useState(false)
//   const [scrapeStatus, setScrapeStatus] = useState('not_started')
//   const [error, setError] = useState('')

//   const updateResults = (data, payload) => {
//     setResults(data.results || [])
//     setQuery(data.query || payload)
//     setRetailerErrors(data.retailer_errors || [])
//     setPersistence(data.persistence || [])
//     setRetailerRefreshStatus(data.retailer_refresh_status || [])
//   }

//   const search = async (payload) => {
//     setLoading(true)
//     setRefreshing(false)
//     setError('')

//     try {
//       const response = await searchProducts(payload)

//       if (!response.success) {
//         throw new Error(
//           response.errors
//             ? Object.values(response.errors).join(' ')
//             : 'Unable to complete product search.'
//         )
//       }

//       const data = response.data || {}
//       updateResults(data, payload)

//       let status = data.scrape_status?.status || 'not_started'
//       setScrapeStatus(status)

//       if (status === 'queued' || status === 'running') {
//         setRefreshing(true)
//         setLoading(false)

//         // Wait for the background retailer refresh.
//         for (let attempt = 0; attempt < 90; attempt += 1) {
//           await wait(2000)

//           const statusResponse = await getSearchRefreshStatus(
//             payload.model
//           )

//           status = statusResponse.data?.status || 'failed'
//           setScrapeStatus(status)

//           if (status !== 'queued' && status !== 'running') {
//             break
//           }
//         }

//         // Fetch the newly persisted database results.
//         const updatedResponse = await searchProducts(payload, false)

//         if (updatedResponse.success) {
//           updateResults(updatedResponse.data || {}, payload)
//         }

//         setRefreshing(false)
//       }

//       return data
//     } catch (err) {
//       const message =
//         err.response?.data?.errors
//           ? Object.values(err.response.data.errors).join(' ')
//           : err.response?.data?.message ||
//             err.message ||
//             'Something went wrong while searching.'

//       setError(message)

//       return null
//     } finally {
//       setLoading(false)
//       setRefreshing(false)
//     }
//   }

//   return {
//     results,
//     query,
//     retailerErrors,
//     persistence,
//     retailerRefreshStatus,
//     loading,
//     refreshing,
//     scrapeStatus,
//     error,
//     search,
//   }
// }



// import { useState } from 'react'
// import { searchProducts } from '../services/api'

// export default function useProductSearch() {
//   const [results, setResults] = useState([])
//   const [query, setQuery] = useState(null)
//   const [retailerErrors, setRetailerErrors] = useState([])
//   const [persistence, setPersistence] = useState([])
//   const [loading, setLoading] = useState(false)
//   const [error, setError] = useState('')

//   const search = async (payload) => {
//     setLoading(true)
//     setError('')

//     try {
//       const response = await searchProducts(payload)

//       if (!response.success) {
//         throw new Error(
//           response.errors
//             ? Object.values(response.errors).join(' ')
//             : 'Unable to complete product search.'
//         )
//       }

//       const data = response.data || {}

//       setResults(data.results || [])
//       setQuery(data.query || payload)
//       setRetailerErrors(data.retailer_errors || [])
//       setPersistence(data.persistence || [])

//       return data
//     } catch (err) {
//       const message =
//         err.response?.data?.errors
//           ? Object.values(err.response.data.errors).join(' ')
//           : err.response?.data?.message ||
//             err.message ||
//             'Something went wrong while searching.'

//       setError(message)
//       return null
//     } finally {
//       setLoading(false)
//     }
//   }

//   return {
//     results,
//     query,
//     retailerErrors,
//     persistence,
//     loading,
//     error,
//     search,
//   }
// }



import { useState } from 'react'
import { searchProducts } from '../services/api'

export default function useProductSearch() {
  const [results, setResults] = useState([])
  const [query, setQuery] = useState(null)
  const [retailerErrors, setRetailerErrors] = useState([])
  const [retailerStatus, setRetailerStatus] = useState([])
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
      setRetailerStatus(data.retailer_status || [])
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
      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    results,
    query,
    retailerErrors,
    retailerStatus,
    persistence,
    loading,
    error,
    search,
  }
}