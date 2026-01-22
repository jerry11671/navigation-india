import { WifiOff } from 'lucide-react'
import { type SupportState } from './SupportBadge'

type LiveStats = {
  total_tickets: number
  by_status: Record<string, number>
  by_severity: Record<string, number>
  generated_at?: string
}

type LiveStatsBadgeProps = {
  state: SupportState
  stats: LiveStats | null
}

function readCount(map: Record<string, number> | undefined, key: string) {
  if (!map) return 0
  if (key in map) return map[key] ?? 0
  const lower = key.toLowerCase()

  for (const [k, v] of Object.entries(map)) {
    if (k.toLowerCase() === lower) return v ?? 0
  }

  return 0
}

export default function LiveStatsBadge(props: LiveStatsBadgeProps) {
  if (props.state === 'loading') {
    return (
      <div className="mt-2 h-3 w-32 overflow-hidden rounded-full bg-white/10">
        <div className="h-full w-1/2 bg-gradient-to-r from-transparent via-white/30 to-transparent animate-shimmer" />
      </div>
    )
  }

  if (props.state === 'online' && props.stats) {
    const critical = readCount(props.stats.by_severity, 'critical')

    return (
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/80">
          <span className="h-1.5 w-1.5 rounded-full bg-cyan" />
          <span className="font-semibold text-cyan">{props.stats.total_tickets}</span>
          <span className="text-white/60">tickets</span>
        </div>

        {critical > 0 ? (
          <div className="inline-flex items-center gap-2 rounded-full bg-magenta/15 px-3 py-1 text-xs text-magenta">
            <span className="h-1.5 w-1.5 rounded-full bg-magenta" />
            Critical {critical}
          </div>
        ) : null}
      </div>
    )
  }

  if (props.state === 'unconfigured') {
    return (
      <div className="mt-2 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
        <WifiOff size={14} className="text-white/60" />
        Live Stats Unconfigured
      </div>
    )
  }

  return (
    <div className="mt-2 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
      <WifiOff size={14} className="text-white/60" />
      Live Stats Offline
    </div>
  )
}
