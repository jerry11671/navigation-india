import { useEffect, useState } from 'react'

export function useIsTouchDevice() {
  const [isTouch, setIsTouch] = useState(() => {
    if (typeof window === 'undefined') return false

    const hasTouchEvents = 'ontouchstart' in window
    const touchPoints = typeof navigator !== 'undefined' ? navigator.maxTouchPoints : 0

    return Boolean(hasTouchEvents || touchPoints > 0)
  })

  useEffect(() => {
    if (typeof window === 'undefined') return

    const onTouchStart = () => setIsTouch(true)

    window.addEventListener('touchstart', onTouchStart, {
      passive: true,
      once: true,
    })

    return () => window.removeEventListener('touchstart', onTouchStart)
  }, [])

  return isTouch
}
