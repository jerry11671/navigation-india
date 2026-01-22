import { WifiOff } from 'lucide-react'

export type SupportState = 'loading' | 'online' | 'offline' | 'unconfigured'

type SupportBadgeProps = {
  state: SupportState
}

export default function SupportBadge(props: SupportBadgeProps) {
  if (props.state === 'loading') {
    return (
      <div className="mt-3 h-3 w-24 overflow-hidden rounded-full bg-white/10">
        <div className="h-full w-1/2 bg-gradient-to-r from-transparent via-white/30 to-transparent animate-shimmer" />
      </div>
    )
  }

  if (props.state === 'online') {
    return (
      <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-cyan/10 px-3 py-1 text-xs text-cyan">
        <span className="h-1.5 w-1.5 rounded-full bg-cyan" />
        Support Online
      </div>
    )
  }

  if (props.state === 'unconfigured') {
    return (
      <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
        <WifiOff size={14} className="text-white/60" />
        Support Unconfigured
      </div>
    )
  }

  return (
    <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
      <WifiOff size={14} className="text-white/60" />
      Support Offline
    </div>
  )
}
