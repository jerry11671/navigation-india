import { createContext } from 'react'

type ToastContextValue = {
  push: (message: string) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

export { ToastContext, type ToastContextValue }
