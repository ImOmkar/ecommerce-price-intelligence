
import { Store } from 'lucide-react'

const retailerStyles = {
  croma: 'bg-violet-50 text-violet-700 border-violet-100',
  vijay_sales: 'bg-orange-50 text-orange-700 border-orange-100',
  reliance_digital: 'bg-blue-50 text-blue-700 border-blue-100',
}

const formatRetailer = (value = '') =>
  value
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase())

export default function RetailerBadge({ retailer }) {
  const key = retailer?.toLowerCase() || ''
  const style =
    retailerStyles[key] || 'bg-slate-50 text-slate-700 border-slate-200'

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold ${style}`}
    >
      <Store size={13} />
      {formatRetailer(retailer || 'Unknown retailer')}
    </span>
  )
}
