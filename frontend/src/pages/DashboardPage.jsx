
import { useState } from 'react'
import { Search } from 'lucide-react'

import Header from '../components/layout/Header'
import PageContainer from '../components/layout/PageContainer'
import SearchForm from '../components/search/SearchForm'
import PriceComparison from '../components/products/PriceComparison'
import LoadingState from '../components/common/LoadingState'
import EmptyState from '../components/common/EmptyState'
import ErrorState from '../components/common/ErrorState'

import useProductSearch from '../hooks/useProductSearch'

export default function DashboardPage() {
  const {
    results,
    query,
    retailerErrors,
    loading,
    error,
    search,
  } = useProductSearch()

  const [lastSearch, setLastSearch] = useState(null)

  const handleSearch = async (payload) => {
    setLastSearch(payload)
    await search(payload)
  }

  const handleRetry = () => {
    if (lastSearch) {
      search(lastSearch)
    }
  }

  return (
    <div className="min-h-screen bg-surface">
      <Header />

      <PageContainer>
        {/* Hero */}
        <section className="mb-8 flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
          <div className="max-w-2xl">
            <span className="eyebrow">
              SMARTER SHOPPING STARTS HERE
            </span>

            <h2 className="mt-3 text-3xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-4xl lg:text-5xl">
              Find the right phone.
              <br />
              <span className="text-brand-600">
                At the right price.
              </span>
            </h2>

            <p className="mt-4 max-w-xl text-sm leading-6 text-slate-500 sm:text-base">
              Compare smartphone prices, discover retailer offers and
              evaluate EMI options across leading Indian retailers.
            </p>
          </div>

          <div className="hidden h-24 w-24 shrink-0 items-center justify-center rounded-3xl border border-blue-100 bg-blue-50 text-brand-600 sm:flex">
            <Search size={42} strokeWidth={1.6} />
          </div>
        </section>

        {/* Search */}
        <SearchForm
          onSearch={handleSearch}
          loading={loading}
        />

        {/* Search error */}
        {error && (
          <div className="mt-6">
            <ErrorState
              title="Unable to complete product search"
              message={error}
              onRetry={lastSearch ? handleRetry : undefined}
            />
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="mt-6 rounded-2xl border border-slate-200 bg-white">
            <LoadingState message="Searching retailers and comparing prices..." />
          </div>
        )}

        {/* Results */}
        {!loading && !error && results.length > 0 && (
          <PriceComparison products={results} />
        )}

        {/* Empty results */}
        {!loading && !error && query && results.length === 0 && (
          <div className="mt-6">
            <EmptyState
              title="No matching products found"
              message="Try a different model, storage option or budget."
            />
          </div>
        )}

        {/* Retailer errors */}
        {!loading && retailerErrors.length > 0 && (
          <section className="mt-8 rounded-2xl border border-amber-200 bg-amber-50 p-5">
            <h3 className="text-sm font-bold text-amber-900">
              Some retailers could not be checked
            </h3>

            <div className="mt-3 space-y-2">
              {retailerErrors.map((item, index) => (
                <p
                  key={`${item.retailer}-${index}`}
                  className="text-sm text-amber-800"
                >
                  <strong>{item.retailer}:</strong> {item.error}
                </p>
              ))}
            </div>
          </section>
        )}
      </PageContainer>
    </div>
  )
}
