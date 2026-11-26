
import { Calculator, Info } from 'lucide-react'

const formatCurrency = (value) => {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return '—'
  }

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value))
}

export default function EMIComparison({ emi }) {
  if (!emi) return null

  const actual = emi.actual
  const estimated = emi.estimated

  const actualOffers = actual?.offers || []
  const estimatedOptions = estimated?.options || []

  const assumption = estimated?.assumption

  if (!actualOffers.length && !estimatedOptions.length) return null

  return (
    <div className="mt-5 border-t border-slate-100 pt-5">
      <div className="mb-3 flex items-center gap-2">
        <Calculator size={17} className="text-brand-600" />
        <h4 className="text-sm font-bold text-slate-800">EMI options</h4>
      </div>

      {actualOffers.length > 0 && (
        <div className="mb-4">
          <div className="mb-2 flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <p className="text-xs font-semibold text-emerald-700">
              Retailer-provided EMI
            </p>
          </div>

          <div className="space-y-2">
            {actualOffers.map((offer, index) => (
              <div
                key={index}
                className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-3"
              >
                <p className="text-sm font-semibold text-slate-800">
                  {offer.bank || 'EMI offer'}
                </p>

                <p className="mt-1 text-xs text-slate-600">
                  {offer.emi_tenure_months
                    ? `${offer.emi_tenure_months} months`
                    : 'Tenure not specified'}
                  {offer.emi_interest_rate != null
                    ? ` · ${offer.emi_interest_rate}% interest`
                    : ''}
                </p>

                {offer.offer_text && (
                  <p className="mt-1 text-xs text-slate-500">
                    {offer.offer_text}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {estimatedOptions.length > 0 && (
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-amber-500" />
            <p className="text-xs font-semibold text-amber-700">
              Estimated EMI
            </p>
          </div>

          {assumption && (
            <div className="mb-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                <div className="flex justify-between gap-2">
                <span>Down payment</span>
                <span className="font-semibold">
                    {formatCurrency(assumption.down_payment)}
                </span>
                </div>

                <div className="mt-1 flex justify-between gap-2">
                <span>Financed amount</span>
                <span className="font-semibold text-slate-900">
                    {formatCurrency(assumption.financed_principal)}
                </span>
                </div>

                <div className="mt-1 flex justify-between gap-2">
                <span>Annual interest</span>
                <span className="font-semibold">
                    {assumption.annual_interest_rate}%
                </span>
                </div>
            </div>
            )}

          <div className="overflow-hidden rounded-xl border border-slate-200">
            {estimatedOptions.map((option, index) => (
              <div
                key={option.tenure_months || index}
                className="flex items-center justify-between gap-3 border-b border-slate-100 px-3 py-2.5 last:border-b-0"
              >
                <span className="text-xs text-slate-600">
                  {option.tenure_months} months
                </span>

                <span className="text-sm font-bold tabular-nums text-slate-900">
                  {formatCurrency(option.monthly_emi)}
                  <span className="ml-1 text-xs font-normal text-slate-400">
                    /mo
                  </span>
                </span>
              </div>
            ))}
          </div>

          <div className="mt-2 flex items-start gap-1.5 text-xs leading-5 text-slate-400">
            <Info size={13} className="mt-0.5 shrink-0" />
            <p>
              Estimates use the configured interest rate and tenure assumptions.
              Actual bank terms may differ.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
