
import { AlertCircle, RefreshCw } from 'lucide-react'

export default function ErrorState({
  title = 'Something went wrong',
  message = 'We could not complete your request.',
  onRetry,
}) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-red-200 bg-red-50 p-5"
    >
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-red-100 text-red-600">
          <AlertCircle size={20} />
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-bold text-red-900">
            {title}
          </h3>

          <p className="mt-1 break-words text-sm leading-6 text-red-700">
            {message}
          </p>

          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex items-center gap-2 text-sm font-semibold text-red-700 transition-colors hover:text-red-900"
            >
              <RefreshCw size={14} />
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
