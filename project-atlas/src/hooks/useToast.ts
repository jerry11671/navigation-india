import { useContext } from 'react'
import { ToastContext, type ToastContextValue } from '../components/toastContext'

const noopToast: ToastContextValue = {
  push: () => {
    return
  },
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext)
  return ctx ?? noopToast
}
