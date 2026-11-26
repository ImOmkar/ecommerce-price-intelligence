import { Activity, Smartphone } from 'lucide-react'

export default function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-[68px] max-w-[1440px] items-center justify-between px-4 sm:px-6 lg:px-8">
        <a href="/" className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
            <Smartphone size={21} strokeWidth={2.2} />
          </div>

          <div>
            <h1 className="text-lg font-extrabold leading-tight tracking-tight text-slate-900">
              PriceIntel
            </h1>
            <p className="text-[10px] font-bold tracking-[0.16em] text-slate-400">
              PRICE INTELLIGENCE
            </p>
          </div>
        </a>

        <div className="flex items-center gap-2 rounded-full border border-emerald-100 bg-emerald-50 px-3 py-2">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          <span className="hidden text-xs font-semibold text-emerald-700 sm:inline">
            Price comparison platform
          </span>
          <Activity size={15} className="text-emerald-600 sm:hidden" />
        </div>
      </div>
    </header>
  )
}
