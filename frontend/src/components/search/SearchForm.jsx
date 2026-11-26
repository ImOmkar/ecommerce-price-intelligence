
import { useState } from 'react'
import { Search, SlidersHorizontal } from 'lucide-react'

export default function SearchForm({ onSearch, loading }) {
  const [model, setModel] = useState('')
  const [storage, setStorage] = useState('')
  const [colour, setColour] = useState('')
  const [budget, setBudget] = useState('')
  const [downPayment, setDownPayment] = useState('')

  const handleSubmit = (event) => {
    event.preventDefault()

    const payload = {
      model: model.trim(),
    }

    if (storage) payload.storage_gb = Number(storage)
    if (colour.trim()) payload.colour = colour.trim()
    if (budget) payload.budget = Number(budget)
    if (downPayment !== '') {
        payload.down_payment = Number(downPayment)
    }

    onSearch(payload)
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-7"
    >
      {/* Heading */}
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <span className="eyebrow">PRODUCT DISCOVERY</span>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-900">
            Find the best price
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Compare smartphone prices across retailers.
          </p>
        </div>

        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-brand-600">
          <SlidersHorizontal size={21} />
        </div>
      </div>

      {/* Search fields */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <div>
          <label htmlFor="model" className="form-label">
            Smartphone model
          </label>
          <input
            id="model"
            type="text"
            placeholder="e.g. OPPO Reno16c"
            value={model}
            onChange={(event) => setModel(event.target.value)}
            className="form-control"
            required
          />
        </div>

        <div>
          <label htmlFor="storage" className="form-label">
            Storage
          </label>
          <select
            id="storage"
            value={storage}
            onChange={(event) => setStorage(event.target.value)}
            className="form-control"
          >
            <option value="">Any storage</option>
            <option value="64">64 GB</option>
            <option value="128">128 GB</option>
            <option value="256">256 GB</option>
            <option value="512">512 GB</option>
            <option value="1024">1 TB</option>
          </select>
        </div>

        <div>
          <label htmlFor="colour" className="form-label">
            Colour
          </label>
          <input
            id="colour"
            type="text"
            placeholder="Any colour"
            value={colour}
            onChange={(event) => setColour(event.target.value)}
            className="form-control"
          />
        </div>

        <div>
          <label htmlFor="budget" className="form-label">
            Maximum budget (₹)
          </label>
          <input
            id="budget"
            type="number"
            min="1"
            step="0.01"
            placeholder="e.g. 60000"
            value={budget}
            onChange={(event) => setBudget(event.target.value)}
            className="form-control"
          />
        </div>

        <div>
            <label htmlFor="downPayment" className="form-label">
                Down payment (₹)
            </label>
            <input
                id="downPayment"
                type="number"
                min="0"
                step="0.01"
                placeholder="e.g. 10000"
                value={downPayment}
                onChange={(event) => setDownPayment(event.target.value)}
                className="form-control"
            />
        </div>
      </div>

      {/* Submit */}
      <div className="mt-6 flex flex-col gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-xs text-slate-400">
          Search across available retailer listings.
        </p>

        <button
          type="submit"
          disabled={loading || !model.trim()}
          className="primary-button w-full sm:w-auto"
        >
          <Search size={17} />
          {loading ? 'Searching retailers...' : 'Compare prices'}
        </button>
      </div>
    </form>
  )
}
