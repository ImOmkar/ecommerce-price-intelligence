
import { LoaderCircle } from 'lucide-react'

export default function LoadingState({
  message = 'Loading...',
  fullPage = false,
}) {
  return (
    <div
      className={`flex items-center justify-center ${
        fullPage ? 'min-h-[60vh]' : 'min-h-[180px]'
      }`}
      role="status"
      aria-live="polite"
    >
      <div className="flex flex-col items-center gap-3 text-center">
        <LoaderCircle
          size={30}
          className="animate-spin text-brand-600"
        />
        <p className="text-sm font-medium text-slate-500">
          {message}
        </p>
      </div>
    </div>
  )
}
