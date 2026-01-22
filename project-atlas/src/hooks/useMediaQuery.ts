import { useSyncExternalStore } from 'react'

type LegacyMediaQueryList = MediaQueryList & {
  addListener?: (listener: (event: MediaQueryListEvent) => void) => void
  removeListener?: (listener: (event: MediaQueryListEvent) => void) => void
}

export function useMediaQuery(query: string) {
  return useSyncExternalStore(
    (onStoreChange) => {
      if (typeof window === 'undefined') return () => undefined
      if (!('matchMedia' in window)) return () => undefined

      const mql = window.matchMedia(query) as LegacyMediaQueryList

      const onChange = () => onStoreChange()

      try {
        mql.addEventListener('change', onChange)
        return () => mql.removeEventListener('change', onChange)
      } catch {
        mql.addListener?.(onChange)
        return () => mql.removeListener?.(onChange)
      }
    },
    () => {
      if (typeof window === 'undefined') return false
      if (!('matchMedia' in window)) return false
      return window.matchMedia(query).matches
    },
    () => false,
  )
}
