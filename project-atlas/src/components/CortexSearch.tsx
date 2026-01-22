import Fuse from 'fuse.js'
import { motion, useReducedMotion } from 'framer-motion'
import { Search, WifiOff, X } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { type TreeItem } from '../data/projectTree'

type CortexSearchProps = {
  items: TreeItem[]
  open: boolean
  onOpenChange: (next: boolean) => void
}

function focusTrap(container: HTMLElement | null, event: KeyboardEvent) {
  if (!container) return

  const focusables = Array.from(
    container.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => !el.hasAttribute('disabled') && el.tabIndex !== -1)

  if (focusables.length === 0) return

  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  const active = document.activeElement as HTMLElement | null

  if (event.shiftKey) {
    if (active === first || !active || !container.contains(active)) {
      event.preventDefault()
      last.focus()
    }
    return
  }

  if (active === last) {
    event.preventDefault()
    first.focus()
  }
}

export default function CortexSearch(props: CortexSearchProps) {
  if (!props.open) return null

  return <CortexSearchModal {...props} />
}

function CortexSearchModal(props: CortexSearchProps) {
  const { items, onOpenChange } = props

  const navigate = useNavigate()
  const reduceMotion = useReducedMotion()
  const [query, setQuery] = useState('')

  const inputRef = useRef<HTMLInputElement | null>(null)
  const modalRef = useRef<HTMLDivElement | null>(null)

  const fuse = useMemo(
    () =>
      new Fuse(items, {
        keys: ['title', 'breadcrumbs'],
        threshold: 0.35,
        ignoreLocation: true,
      }),
    [items],
  )

  const suggestions = useMemo(
    () => items.filter((i) => i.breadcrumbs.length === 1).slice(0, 12),
    [items],
  )

  const results = useMemo(() => {
    const q = query.trim()
    if (!q) return suggestions
    return fuse.search(q).slice(0, 12).map((r) => r.item)
  }, [fuse, query, suggestions])

  useEffect(() => {
    const previouslyFocused = document.activeElement as HTMLElement | null

    const focusTimer = window.setTimeout(() => {
      inputRef.current?.focus()
    }, 0)

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        onOpenChange(false)
        return
      }

      if (event.key === 'Tab') {
        focusTrap(modalRef.current, event)
      }
    }

    document.addEventListener('keydown', onKeyDown)

    return () => {
      window.clearTimeout(focusTimer)
      document.removeEventListener('keydown', onKeyDown)
      previouslyFocused?.focus?.()
    }
  }, [onOpenChange])

  const onPick = (item: TreeItem) => {
    onOpenChange(false)
    navigate(item.path)
  }

  return (
    <div className="fixed inset-0 z-50">
      <div
        className="absolute inset-0 bg-black/70 backdrop-blur-sm"
        onClick={() => onOpenChange(false)}
      />

      <div className="absolute inset-0 flex items-start justify-center p-4 pt-20">
        <motion.div
          ref={modalRef}
          className="w-full max-w-2xl overflow-hidden rounded-xl2 border border-white/10 bg-glass shadow-glass"
          initial={reduceMotion ? false : { opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.18 }}
        >
          <div className="flex items-center gap-2 border-b border-white/10 bg-black/20 px-3 py-2">
            <Search size={16} className="text-white/70" />
            <input
              ref={inputRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search the Atlas…"
              className="w-full bg-transparent py-2 text-sm text-white/90 placeholder:text-white/40 focus:outline-none"
            />
            <button
              type="button"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-white/10 text-white hover:bg-white/15"
              onClick={() => onOpenChange(false)}
              aria-label="Close search"
            >
              <X size={16} />
            </button>
          </div>

          <div className="max-h-[60vh] overflow-auto p-2">
            {results.length === 0 ? (
              <div className="p-10 text-center">
                <div className="mx-auto inline-flex h-12 w-12 items-center justify-center rounded-xl bg-white/5">
                  <WifiOff className="text-white/60" size={20} />
                </div>
                <div className="mt-3 text-sm font-semibold text-white/80">
                  System Void
                </div>
                <div className="mt-1 text-xs text-white/50">
                  No matches found.
                </div>
              </div>
            ) : (
              <div className="space-y-1">
                {results.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="w-full rounded-lg border border-transparent bg-white/0 px-3 py-2 text-left hover:border-white/10 hover:bg-white/5"
                    onClick={() => onPick(item)}
                  >
                    <div className="text-sm font-semibold text-white/90">
                      {item.title}
                    </div>
                    <div className="mt-0.5 text-xs text-white/50">
                      {item.breadcrumbs.join('  /  ')}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </div>
  )
}
