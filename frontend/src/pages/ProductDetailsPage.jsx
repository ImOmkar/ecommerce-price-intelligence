
import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  ExternalLink,
  ImageOff,
  Package,
  RefreshCw,
  Tag,
  TrendingUp,
} from 'lucide-react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import Header from '../components/layout/Header'
import PageContainer from '../components/layout/PageContainer'
import RetailerBadge from '../components/products/RetailerBadge'

import {
  getProductDetails,
  getProductOffers,
  getPriceHistory,
} from '../services/api'

const formatCurrency = (value) => {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return 'Price unavailable'
  }

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value))
}

const formatDate = (value) => {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return date.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const formatAvailability = (value) => {
  const status = (value || 'unknown').toLowerCase()

  if (['in_stock', 'instock'].includes(status)) return 'In stock'
  if (['out_of_stock', 'outofstock'].includes(status)) return 'Out of stock'

  return 'Availability unknown'
}

function SectionHeading({ eyebrow, title, description }) {
  return (
    <div className="mb-5">
      <p className="eyebrow">{eyebrow}</p>
      <h2 className="section-title mt-1">{title}</h2>
      {description && (
        <p className="section-subtitle mt-1">{description}</p>
      )}
    </div>
  )
}

function LoadingMessage({ label }) {
  return (
    <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
      <RefreshCw size={16} className="animate-spin" />
      {label}
    </div>
  )
}

function EmptyMessage({ children }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-5 py-8 text-center text-sm text-slate-500">
      {children}
    </div>
  )
}

function RetailerCard({ listing }) {
  const price = listing.latest_price
  const retailer = listing.retailer
  const available = ['in_stock', 'instock'].includes(
    (price?.availability || '').toLowerCase()
  )

  return (
    <article className="flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <RetailerBadge retailer={retailer?.name} />
          <p className="mt-2 text-xs text-slate-400">
            Product ID: {listing.retailer_product_id || 'Not available'}
          </p>
        </div>

        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
            available
              ? 'bg-emerald-50 text-emerald-700'
              : 'bg-slate-100 text-slate-600'
          }`}
        >
          {formatAvailability(price?.availability)}
        </span>
      </div>

      <div className="mt-5">
        <p className="text-xs font-medium text-slate-400">Current selling price</p>
        <p className="mt-1 text-3xl font-extrabold tracking-tight text-slate-900">
          {formatCurrency(price?.selling_price)}
        </p>

        {price?.mrp != null && (
          <p className="mt-1 text-sm text-slate-400">
            MRP: <span className="line-through">{formatCurrency(price.mrp)}</span>
          </p>
        )}
      </div>

      <div className="mt-4 space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-500">
        <p>Last checked: {formatDate(price?.scraped_at || listing.last_seen_at)}</p>
        {listing.seller && <p>Seller: {listing.seller}</p>}
        {listing.rating > 0 && (
          <p>Rating: {listing.rating} {listing.review_count ? `(${listing.review_count} reviews)` : ''}</p>
        )}
      </div>

      {listing.product_url && (
        <a
          href={listing.product_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-5 flex min-h-10 items-center justify-center gap-2 rounded-xl border border-brand-600 px-4 py-2 text-sm font-semibold text-brand-600 transition-colors hover:bg-brand-50"
        >
          Visit retailer
          <ExternalLink size={14} />
        </a>
      )}
    </article>
  )
}

function OfferCard({ offer }) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-6">
      <div className="flex items-start gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
          <Tag size={17} />
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-sm font-bold text-slate-900">
            {offer.bank || offer.offer_type || 'Retailer offer'}
          </p>

          <p className="mt-1 text-sm text-slate-600">
            {offer.offer_text}
          </p>

          {offer.discount_amount != null && (
            <p className="mt-2 text-sm font-semibold text-emerald-700">
              Discount: {formatCurrency(offer.discount_amount)}
            </p>
          )}

          {offer.discount_percentage != null && (
            <p className="mt-1 text-xs text-slate-500">
              {offer.discount_percentage}% discount
            </p>
          )}

          {offer.emi_available && (
            <p className="mt-2 text-xs font-semibold text-brand-600">
              EMI available
              {offer.emi_tenure_months
                ? ` · ${offer.emi_tenure_months} months`
                : ''}
            </p>
          )}

          {offer.terms && (
            <p className="mt-2 text-xs leading-5 text-slate-400">
              Terms: {offer.terms}
            </p>
          )}
        </div>
      </div>
    </article>
  )
}

export default function ProductDetailsPage() {
  const { productId } = useParams()
  const navigate = useNavigate()

  const [product, setProduct] = useState(null)
  const [offersData, setOffersData] = useState(null)
  const [historyData, setHistoryData] = useState(null)

  const [loading, setLoading] = useState(true)
  const [detailsError, setDetailsError] = useState('')
  const [offersError, setOffersError] = useState('')
  const [historyError, setHistoryError] = useState('')

  useEffect(() => {
    let active = true

    const loadProduct = async () => {
      setLoading(true)
      setDetailsError('')
      setOffersError('')
      setHistoryError('')

      const [detailsResult, offersResult, historyResult] =
        await Promise.allSettled([
          getProductDetails(productId),
          getProductOffers(productId),
          getPriceHistory(productId),
        ])

      if (!active) return

      if (detailsResult.status === 'fulfilled' && detailsResult.value?.success) {
        setProduct({
          ...detailsResult.value.data,
          ...detailsResult.value.data.product,
        })
      } else {
        setProduct(null)
        setDetailsError(
          detailsResult.status === 'rejected'
            ? 'Unable to load product details.'
            : 'Product details were not found.'
        )
      }

      if (offersResult.status === 'fulfilled' && offersResult.value?.success) {
        setOffersData(offersResult.value.data)
      } else {
        setOffersData(null)
        setOffersError('Unable to load retailer offers.')
      }

      if (historyResult.status === 'fulfilled' && historyResult.value?.success) {
        setHistoryData(historyResult.value.data)
      } else {
        setHistoryData(null)
        setHistoryError('Unable to load price history.')
      }

      setLoading(false)
    }

    loadProduct()

    return () => {
      active = false
    }
  }, [productId])

  const variants = useMemo(
    () => product?.variants || [],
    [product?.variants]
  )

  const listings = useMemo(
    () => variants.flatMap((variant) =>
      (variant.listings || []).map((listing) => ({
        ...listing,
        storage_gb: variant.storage_gb,
        colour: variant.colour,
        variant_id: variant.variant_id,
      }))
    ),
    [variants]
  )

  const offers = useMemo(() => {
    const listingOffers = listings.flatMap((listing) => listing.offers || [])

    const apiOffers = (offersData?.listings || []).flatMap(
      (listing) => listing.offers || []
    )

    const uniqueOffers = new Map()

    for (const offer of [...listingOffers, ...apiOffers]) {
      const key = [
        offer.offer_type,
        offer.bank,
        offer.offer_text,
        offer.source_url,
      ].join('|')

      uniqueOffers.set(key, offer)
    }

    return Array.from(uniqueOffers.values())
  }, [listings, offersData])

  const historyRecords = useMemo(
    () => (historyData?.retailers || []).flatMap((retailer) =>
      (retailer.listings || []).flatMap((listing) =>
        (listing.price_history || []).map((record) => ({
          ...record,
          retailer: retailer.retailer,
          listing_id: listing.listing_id,
          variant: listing.variant,
        }))
      )
    ).sort(
      (a, b) => new Date(a.scraped_at) - new Date(b.scraped_at)
    ),
    [historyData]
  )

  // const chartData = useMemo(
  //   () => historyRecords.map((record) => ({
  //     date: formatDate(record.scraped_at),
  //     price: Number(record.selling_price),
  //     retailer: record.retailer,
  //   })).filter((record) => Number.isFinite(record.price)),
  //   [historyRecords]
  // )

  const historySeries = useMemo(() => {
    const seriesByListing = new Map()

    const colors = [
      '#2457d6',
      '#16a34a',
      '#ea580c',
      '#9333ea',
      '#0891b2',
      '#db2777',
    ]

    historyRecords.forEach((record) => {
      const dataKey = `listing_${record.listing_id}`

      if (!seriesByListing.has(dataKey)) {
        const storage = record.variant?.storage_gb
          ? `${record.variant.storage_gb}GB`
          : 'Storage unknown'

        const colour = record.variant?.colour || 'Colour unknown'

        seriesByListing.set(dataKey, {
          dataKey,
          name: `${record.retailer} · ${storage} · ${colour}`,
        })
      }
    })

    return Array.from(seriesByListing.values()).map((series, index) => ({
      ...series,
      color: colors[index % colors.length],
    }))
  }, [historyRecords])

  const chartData = useMemo(() => {
    const rows = new Map()

    historyRecords.forEach((record) => {
      const price = Number(record.selling_price)
      const timestamp = record.scraped_at
      const time = new Date(timestamp).getTime()

      if (!Number.isFinite(price) || !Number.isFinite(time)) return

      const dataKey = `listing_${record.listing_id}`

      if (!rows.has(timestamp)) {
        rows.set(timestamp, {
          timestamp,
          time,
        })
      }

      rows.get(timestamp)[dataKey] = price
    })

    return Array.from(rows.values()).sort((a, b) => a.time - b.time)
  }, [historyRecords])

  const latestPrices = listings
    .map((listing) => listing.latest_price?.selling_price)
    .filter((price) => price != null && Number.isFinite(Number(price)))

  const lowestPrice = latestPrices.length
    ? Math.min(...latestPrices.map(Number))
    : null

  if (loading) {
    return (
      <>
        <Header />
        <PageContainer>
          <LoadingMessage label="Loading product information..." />
        </PageContainer>
      </>
    )
  }

  if (detailsError || !product) {
    return (
      <>
        <Header />
        <PageContainer>
          <button
            onClick={() => navigate('/')}
            className="mb-6 flex items-center gap-2 text-sm font-semibold text-brand-600 hover:text-brand-700"
          >
            <ArrowLeft size={16} />
            Back to search
          </button>

          <div className="rounded-2xl border border-red-100 bg-red-50 p-6">
            <h2 className="font-bold text-red-800">Product unavailable</h2>
            <p className="mt-2 text-sm text-red-700">{detailsError}</p>
          </div>
        </PageContainer>
      </>
    )
  }

  return (
    <>
      <Header />

      <PageContainer>
        <button
          onClick={() => navigate('/')}
          className="mb-6 flex items-center gap-2 text-sm font-semibold text-brand-600 transition-colors hover:text-brand-700"
        >
          <ArrowLeft size={16} />
          Back to search results
        </button>

        {/* Product overview */}
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
          <div className="grid items-center gap-5 p-4 sm:gap-7 sm:p-7 md:grid-cols-[200px_minmax(0,1fr)] lg:grid-cols-[240px_minmax(0,1fr)]">
            <div className="mx-auto flex h-40 w-full max-w-[200px] items-center justify-center overflow-hidden rounded-xl bg-slate-50 p-4 sm:h-48 md:h-52">
              {listings[0]?.image_url ? (
                <img
                  src={listings[0].image_url}
                  alt={`${product.brand} ${product.model}`}
                  className="max-h-full max-w-full object-contain"
                />
              ) : (
                <ImageOff size={48} className="text-slate-300" />
              )}
            </div>

            <div className="flex flex-col justify-center">
              <p className="eyebrow">Product overview</p>

              <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
                {product.brand} {product.model}
              </h1>

              <p className="mt-2 text-sm text-slate-500">
                {product.description || 'Compare retailer prices and availability for this product.'}
              </p>

              <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-400">Variants</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {variants.length}
                  </p>
                </div>

                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-400">Retailer listings</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {listings.length}
                  </p>
                </div>

                <div className="col-span-2 rounded-xl bg-emerald-50 p-3 sm:col-span-1">
                  <p className="text-xs text-emerald-700">Lowest listed price</p>
                  <p className="mt-1 text-lg font-extrabold text-emerald-800">
                    {formatCurrency(lowestPrice)}
                  </p>
                </div>
              </div>

              {product.model_number && (
                <p className="mt-4 text-xs text-slate-400">
                  Model number: {product.model_number}
                </p>
              )}
            </div>
          </div>
        </section>

        {/* Variants */}
        <section className="mt-10 sm:mt-12">
          <SectionHeading
            eyebrow="Product configuration"
            title="Available variants"
            description="Storage and colour configurations found across retailer listings."
          />

          {variants.length ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 sm:gap-5 xl:grid-cols-3">
              {variants.map((variant) => (
                <article
                  key={variant.variant_id}
                  className="min-h-[130px] rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-6"
                >
                  <div className="flex items-center gap-3">
                    <Package size={19} className="text-brand-600" />
                    <p className="font-bold text-slate-900">
                      {variant.storage_gb
                        ? `${variant.storage_gb} GB`
                        : 'Storage unspecified'}
                    </p>
                  </div>

                  <p className="mt-2 text-sm text-slate-500">
                    Colour: {variant.colour || 'Not specified'}
                  </p>

                  <p className="mt-2 text-xs text-slate-400">
                    {variant.listings?.length || 0} retailer listing(s)
                  </p>
                </article>
              ))}
            </div>
          ) : (
            <EmptyMessage>No variants are currently available.</EmptyMessage>
          )}
        </section>

        {/* Retailer comparison */}
        <section className="mt-9">
          <SectionHeading
            eyebrow="Price comparison"
            title="Retailer prices"
            description="Latest prices recorded from available retailer listings."
          />

          {listings.length ? (
            <div className="grid grid-cols-1 gap-4 sm:gap-5 md:grid-cols-2 xl:grid-cols-3">
              {listings.map((listing) => (
                <RetailerCard
                  key={listing.listing_id}
                  listing={listing}
                />
              ))}
            </div>
          ) : (
            <EmptyMessage>No retailer listings are available for this product.</EmptyMessage>
          )}
        </section>

        {/* Offers */}
        <section className="mt-9">
          <SectionHeading
            eyebrow="Additional savings"
            title="Bank offers and promotions"
            description="Verified offers extracted from retailer product information."
          />

          {offersError ? (
            <EmptyMessage>{offersError}</EmptyMessage>
          ) : offers.length ? (
            <div className="grid grid-cols-1 gap-4 sm:gap-5 md:grid-cols-2">
              {offers.map((offer, index) => (
                <OfferCard
                  key={`${offer.offer_type}-${offer.bank}-${index}`}
                  offer={offer}
                />
              ))}
            </div>
          ) : (
            <EmptyMessage>
              No verified bank discounts, promotional offers or retailer EMI
              terms were found for this product.
            </EmptyMessage>
          )}
        </section>

        {/* Price history */}
        <section className="mt-9">
          <SectionHeading
            eyebrow="Historical tracking"
            title="Price history"
            description="Recorded price observations across retailer searches."
          />

          {historyError ? (
            <EmptyMessage>{historyError}</EmptyMessage>
          ) : chartData.length ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-7">
              <div className="mb-5 flex items-center gap-2">
                <TrendingUp size={18} className="text-brand-600" />
                <p className="text-sm font-semibold text-slate-700">
                  Selling price observations
                </p>
              </div>

              <div className="h-[420px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={chartData}
                    margin={{ top: 10, right: 20, left: 5, bottom: 10 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />

                    <XAxis
                      dataKey="time"
                      type="number"
                      scale="time"
                      domain={['dataMin', 'dataMax']}
                      tickCount={5}
                      tickFormatter={(value) =>
                        new Date(value).toLocaleDateString('en-IN', {
                          day: '2-digit',
                          month: 'short',
                        })
                      }
                      tick={{ fontSize: 11, fill: '#64748b' }}
                      tickLine={false}
                      axisLine={{ stroke: '#cbd5e1' }}
                      minTickGap={25}
                    />

                    <YAxis
                      tickFormatter={(value) =>
                        `₹${Math.round(Number(value) / 1000)}k`
                      }
                      tick={{ fontSize: 11, fill: '#64748b' }}
                      tickLine={false}
                      axisLine={false}
                      width={55}
                      domain={['auto', 'auto']}
                    />

                    <Tooltip
                      formatter={(value, name) => [
                        formatCurrency(value),
                        name,
                      ]}
                      labelFormatter={(value) =>
                        formatDate(new Date(value).toISOString())
                      }
                      contentStyle={{
                        borderRadius: '12px',
                        border: '1px solid #e2e8f0',
                        fontSize: '12px',
                      }}
                    />

                    <Legend
                      verticalAlign="bottom"
                      align="center"
                      iconType="plainline"
                      iconSize={10}
                      wrapperStyle={{
                        fontSize: '11px',
                        paddingTop: '18px',
                        maxHeight: '100px',
                        overflowY: 'auto',
                      }}
                    />

                    {historySeries.map((series) => (
                      <Line
                        key={series.dataKey}
                        type="monotone"
                        dataKey={series.dataKey}
                        name={series.name}
                        stroke={series.color}
                        strokeWidth={1.8}
                        dot={{ r: 2 }}
                        activeDot={{ r: 5 }}
                        connectNulls
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <p className="mt-2 text-xs text-slate-400">
                Each point represents a recorded scrape observation. Repeated
                prices are retained and do not necessarily indicate a price change.
              </p>

              <div className="mt-6 overflow-x-auto">
                <table className="w-full min-w-[520px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 text-xs text-slate-400">
                      <th className="px-3 py-3 font-semibold">Date recorded</th>
                      <th className="px-3 py-3 font-semibold">Retailer</th>
                      <th className="px-3 py-3 font-semibold">Selling price</th>
                      <th className="px-3 py-3 font-semibold">Availability</th>
                    </tr>
                  </thead>

                  <tbody>
                    {[...historyRecords].reverse().map((record, index) => (
                      <tr
                        key={record.price_record_id || `${record.scraped_at}-${index}`}
                        className="border-b border-slate-50 last:border-0"
                      >
                        <td className="px-3 py-3 text-slate-600">
                          {formatDate(record.scraped_at)}
                        </td>
                        <td className="px-3 py-3 font-medium text-slate-700">
                          {record.retailer}
                        </td>
                        <td className="px-3 py-3 font-bold text-slate-900">
                          {formatCurrency(record.selling_price)}
                        </td>
                        <td className="px-3 py-3 text-slate-500">
                          {formatAvailability(record.availability)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <EmptyMessage>No historical price observations are available yet.</EmptyMessage>
          )}
        </section>

        <div className="mt-10 border-t border-slate-200 pt-5 text-center text-xs text-slate-400">
          PriceIntel · Product ID: {product.id}
        </div>
      </PageContainer>
    </>
  )
}
