import { Link, useLocation } from 'react-router-dom'

export default function NotFoundPage() {
  const location = useLocation()

  return (
    <div className="mx-auto max-w-3xl p-4">
      <div className="rounded-xl2 border border-white/10 bg-glass p-6 shadow-glass">
        <div className="text-xs font-semibold tracking-wider text-white/60">404</div>
        <div className="mt-1 text-2xl font-semibold text-white/90">Page Not Found</div>
        <div className="mt-2 text-sm text-white/60">{location.pathname}</div>

        <div className="mt-4">
          <Link
            to="/"
            className="inline-flex rounded-lg bg-white/10 px-3 py-2 text-sm text-white hover:bg-white/15"
          >
            Return to Home
          </Link>
        </div>
      </div>
    </div>
  )
}
