
import { ShoppingBag } from 'lucide-react'
import ProductCard from './ProductCard'

export default function PriceComparison({ products = [] }) {
  if (!products.length) return null

  return (
    <section className="mt-6">
      <div className="mb-5 flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
        <div>
          <span className="eyebrow">RETAILER COMPARISON</span>
          <h2 className="section-title mt-1">Compare available prices</h2>
          <p className="section-subtitle">
            Prices and availability collected from retailer listings.
          </p>
        </div>

        <div className="inline-flex w-fit items-center gap-2 rounded-lg bg-blue-50 px-3 py-2 text-xs font-semibold text-brand-700">
          <ShoppingBag size={14} />
          {products.length} listing{products.length === 1 ? '' : 's'} found
        </div>
      </div>

      <div className="grid grid-cols-1 items-stretch gap-4 md:grid-cols-2 xl:grid-cols-3">
        {products.map((product, index) => (
          <ProductCard
            key={`${product.source}-${product.product_url || index}`}
            product={product}
          />
        ))}
      </div>
    </section>
  )
}
