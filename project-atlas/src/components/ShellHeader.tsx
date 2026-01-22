import { Menu, Search, X } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { ATLAS_TITLE } from '../config'

type ShellHeaderProps = {
  isMobile: boolean
  sidebarOpen: boolean
  onToggleSidebar: () => void
  onOpenSearch: () => void
}

export default function ShellHeader(props: ShellHeaderProps) {
  const location = useLocation()
  const isMac =
    typeof navigator !== 'undefined' &&
    navigator.platform.toLowerCase().includes('mac')

  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-black/25 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-3 px-4">
        {props.isMobile ? (
          <button
            type="button"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-white/10 text-white hover:bg-white/15"
            onClick={props.onToggleSidebar}
            aria-label={props.sidebarOpen ? 'Close navigation' : 'Open navigation'}
          >
            {props.sidebarOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        ) : null}

        <Link
          to="/"
          className="flex items-center gap-2 rounded-lg px-2 py-1 text-sm font-semibold text-white/90 hover:text-white"
          title={ATLAS_TITLE}
        >
          <span className="h-2.5 w-2.5 rounded-full bg-cyan shadow-[0_0_24px_rgba(0,243,255,0.35)]" />
          <span className="tracking-wide">{ATLAS_TITLE}</span>
        </Link>

        <div className="ml-auto flex items-center gap-2">
          <button
            type="button"
            className="inline-flex h-9 items-center gap-2 rounded-lg bg-white/10 px-3 text-sm text-white hover:bg-white/15"
            onClick={props.onOpenSearch}
            aria-label="Open search"
          >
            <Search size={16} />
            <span className="hidden sm:inline">Search</span>
            <span className="hidden sm:inline text-xs text-white/50">
              {isMac ? '⌘K' : 'Ctrl K'}
            </span>
          </button>

          <div className="hidden md:block text-xs text-white/45">
            <span className="rounded-md bg-white/5 px-2 py-1">{location.pathname}</span>
          </div>
        </div>
      </div>
    </header>
  )
}
