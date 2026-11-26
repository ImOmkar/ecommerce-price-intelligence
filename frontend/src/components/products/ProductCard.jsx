
import { ExternalLink, ImageOff, Tag, ArrowRight } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import RetailerBadge from './RetailerBadge'
import EMIComparison from '../emi/EMIComparison'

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

const formatAvailability = (value) => {
  const status = (value || 'unknown').toLowerCase()

  if (status === 'in_stock' || status === 'instock') return 'In stock'
  if (status === 'out_of_stock' || status === 'outofstock') return 'Out of stock'
  return 'Availability unknown'
}

export default function ProductCard({ product }) {
  const navigate = useNavigate()

  const price = product.selling_price
  const mrp = product.mrp
  const discount = product.discount_percentage
  const comparison = product.comparison || {}

  const available =
    ['in_stock', 'instock'].includes(
      (product.availability || '').toLowerCase()
    )

  return (
    <article className="relative flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-card transition-shadow hover:shadow-lg">
      {comparison.is_best_match && (
        <span className="absolute right-4 top-4 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-bold text-emerald-700">
          Best match
        </span>
      )}

      <div className="flex items-start gap-4">
        <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-slate-100 bg-slate-50">
          {product.image_url ? (
            <img
              src={product.image_url}
              alt={product.product_name || 'Smartphone'}
              className="h-full w-full object-contain p-2"
              loading="lazy"
              onError={(event) => {
                event.currentTarget.style.display = 'none'
              }}
            />
          ) : (
            <ImageOff size={25} className="text-slate-300" />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <RetailerBadge retailer={product.source} />

          <h3 className="mt-3 line-clamp-2 text-sm font-bold leading-5 text-slate-900">
            {product.product_name || 'Smartphone'}
          </h3>

          <p className="mt-1 text-xs text-slate-500">
            {[
              product.storage_gb ? `${product.storage_gb} GB` : null,
              product.colour,
            ]
              .filter(Boolean)
              .join(' · ') || 'Variant details unavailable'}
          </p>
        </div>
      </div>

      <div className="mt-5 border-t border-slate-100 pt-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-xs font-medium text-slate-400">Selling price</p>
            <p className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
              {formatCurrency(price)}
            </p>

            {mrp != null && Number(mrp) > Number(price) && (
              <div className="mt-1 flex items-center gap-2">
                <span className="text-xs text-slate-400 line-through">
                  {formatCurrency(mrp)}
                </span>

                {discount != null && (
                  <span className="text-xs font-semibold text-emerald-600">
                    {Number(discount).toFixed(1)}% off
                  </span>
                )}
              </div>
            )}
          </div>

          {comparison.rank && (
            <span className="text-xs font-medium text-slate-400">
              Rank #{comparison.rank}
            </span>
          )}
        </div>

        <div className="mt-4 flex items-center justify-between gap-2">
          <span
            className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
              available
                ? 'bg-emerald-50 text-emerald-700'
                : 'bg-slate-100 text-slate-600'
            }`}
          >
            {formatAvailability(product.availability)}
          </span>

          {product.seller && (
            <span className="max-w-[50%] truncate text-xs text-slate-400">
              Seller: {product.seller}
            </span>
          )}
        </div>

        {Number(product.discount_amount) > 0 && (
          <p className="mt-3 flex items-center gap-1.5 text-xs text-emerald-700">
            <Tag size={13} />
            You save {formatCurrency(product.discount_amount)}
          </p>
        )}
      </div>

      <EMIComparison emi={product.emi_comparison} />

      <div className="mt-auto space-y-2 pt-5">
        {product.product_id != null ? (
          <button
            type="button"
            onClick={() => navigate(`/products/${product.product_id}`)}
            className="flex min-h-11 w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-700"
          >
            View product details
            <ArrowRight size={16} />
          </button>
        ) : (
          <div className="rounded-xl bg-slate-50 px-4 py-3 text-center text-xs text-slate-400">
            Product details unavailable
          </div>
        )}

        {product.product_url ? (
          <a
            href={product.product_url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-h-11 w-full items-center justify-center gap-2 rounded-xl border border-brand-600 px-4 py-2.5 text-sm font-semibold text-brand-600 transition-colors hover:bg-brand-50"
          >
            View retailer offer
            <ExternalLink size={15} />
          </a>
        ) : (
          <div className="rounded-xl bg-slate-50 px-4 py-3 text-center text-xs text-slate-400">
            Retailer link unavailable
          </div>
        )}
      </div>
    </article>
  )
}
