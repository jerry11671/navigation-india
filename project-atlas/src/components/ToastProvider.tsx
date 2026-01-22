import {
  useCallback,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import { ToastContext, type ToastContextValue } from './toastContext'

type Toast = {
  id: string
  message: string
}

function makeId() {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID()
  }

  return String(Date.now() + Math.random())
}

export function ToastProvider(props: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const push = useCallback((message: string) => {
    const id = makeId()
    const toast: Toast = { id, message }

    setToasts((prev) => [toast, ...prev].slice(0, 3))

    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 2200)
  }, [])

  const value = useMemo<ToastContextValue>(() => ({ push }), [push])

  return (
    <ToastContext.Provider value={value}>
      {props.children}
      <div className="pointer-events-none fixed bottom-4 right-4 z-[60] flex w-[min(20rem,90vw)] flex-col gap-2">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="rounded-lg border border-white/10 bg-black/70 px-3 py-2 text-sm text-white/90 shadow-glass backdrop-blur"
          >
            {toast.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
