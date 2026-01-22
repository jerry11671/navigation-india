import { motion, useReducedMotion } from 'framer-motion'
import { WifiOff } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import LiveStatsBadge from '../components/LiveStatsBadge'
import SupportBadge, { type SupportState } from '../components/SupportBadge'
import { DISPATCHER_SERVICE_BASE_URL, SUPPORT_SERVICE_BASE_URL } from '../config'
import { type TreeNode } from '../data/projectTree'
import { useIsTouchDevice } from '../hooks/useIsTouchDevice'

type LiveStats = {
  total_tickets: number
  by_status: Record<string, number>
  by_severity: Record<string, number>
  generated_at?: string
}

type DispatcherNegotiationResult = {
  status: string
  counter_amount: number | null
  reasoning: string
}

function isDispatcherNegotiationResult(value: unknown): value is DispatcherNegotiationResult {
  if (!value || typeof value !== 'object') return false
  const record = value as Record<string, unknown>
  if (typeof record.status !== 'string') return false
  if (typeof record.reasoning !== 'string') return false
  if ('counter_amount' in record && record.counter_amount != null && typeof record.counter_amount !== 'number') {
    return false
  }
  return true
}

type ServiceBadgeProps = {
  state: SupportState
  label: string
}

function ServiceBadge(props: ServiceBadgeProps) {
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
        {props.label} Online
      </div>
    )
  }

  if (props.state === 'unconfigured') {
    return (
      <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
        <WifiOff size={14} className="text-white/60" />
        {props.label} Unconfigured
      </div>
    )
  }

  return (
    <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
      <WifiOff size={14} className="text-white/60" />
      {props.label} Offline
    </div>
  )
}

type HomePageProps = {
  nodes: TreeNode[]
  loadState: 'loading' | 'ready' | 'error'
}

export default function HomePage(props: HomePageProps) {
  const reduceMotion = useReducedMotion()
  const isTouch = useIsTouchDevice()
  const navigate = useNavigate()

  const [expanded, setExpanded] = useState<string | null>(null)
  const [supportState, setSupportState] = useState<SupportState>('loading')
  const [statsState, setStatsState] = useState<SupportState>('loading')
  const [liveStats, setLiveStats] = useState<LiveStats | null>(null)
  const [dispatcherState, setDispatcherState] = useState<SupportState>('loading')
  const [dispatcherSimRunning, setDispatcherSimRunning] = useState(false)
  const [dispatcherLog, setDispatcherLog] = useState<string[]>([])

  useEffect(() => {
    let cancelled = false

    if (!SUPPORT_SERVICE_BASE_URL) {
      Promise.resolve().then(() => {
        if (cancelled) return
        setSupportState('unconfigured')
      })

      return () => {
        cancelled = true
      }
    }

    fetch(`${SUPPORT_SERVICE_BASE_URL}/health`)
      .then((r) => {
        if (cancelled) return
        setSupportState(r.ok ? 'online' : 'offline')
      })
      .catch(() => {
        if (cancelled) return
        setSupportState('offline')
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    if (!DISPATCHER_SERVICE_BASE_URL) {
      Promise.resolve().then(() => {
        if (cancelled) return
        setDispatcherState('unconfigured')
      })

      return () => {
        cancelled = true
      }
    }

    fetch(`${DISPATCHER_SERVICE_BASE_URL}/system/health`)
      .then((r) => {
        if (cancelled) return
        setDispatcherState(r.ok ? 'online' : 'offline')
      })
      .catch(() => {
        if (cancelled) return
        setDispatcherState('offline')
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    const scheduleReset = (nextState: SupportState) => {
      Promise.resolve().then(() => {
        if (cancelled) return
        setStatsState(nextState)
        setLiveStats(null)
      })
    }

    if (supportState === 'loading') {
      return
    }

    if (supportState === 'unconfigured') {
      scheduleReset('unconfigured')
      return () => {
        cancelled = true
      }
    }

    if (supportState === 'offline') {
      scheduleReset('offline')
      return () => {
        cancelled = true
      }
    }

    if (!SUPPORT_SERVICE_BASE_URL) {
      scheduleReset('unconfigured')
      return () => {
        cancelled = true
      }
    }

    Promise.resolve().then(() => {
      if (cancelled) return
      setStatsState('loading')
    })

    fetch(`${SUPPORT_SERVICE_BASE_URL}/support/stats/live`)
      .then((r) => {
        if (!r.ok) throw new Error('Bad response')
        return r.json() as Promise<LiveStats>
      })
      .then((json) => {
        if (cancelled) return
        setLiveStats(json)
        setStatsState('online')
      })
      .catch(() => {
        if (cancelled) return
        setLiveStats(null)
        setStatsState('offline')
      })

    return () => {
      cancelled = true
    }
  }, [supportState])

  const interactive = !reduceMotion && !isTouch

  const canRunDispatcherSimulation =
    dispatcherState === 'online' && Boolean(DISPATCHER_SERVICE_BASE_URL) && !dispatcherSimRunning

  const appendDispatcherLog = (message: string) => {
    const line = `${new Date().toLocaleTimeString()}  ${message}`
    setDispatcherLog((prev) => {
      const next = [...prev, line]
      if (next.length > 200) {
        next.splice(0, next.length - 200)
      }
      return next
    })
  }

  const runDispatcherScenario = async (scenario: 'Sunny Day' | 'Stormy Night') => {
    if (!DISPATCHER_SERVICE_BASE_URL) {
      appendDispatcherLog(`[${scenario}] Dispatcher base URL is not configured.`)
      return
    }

    const payload =
      scenario === 'Sunny Day'
        ? {
            user_id: 'atlas-sim-sunny',
            target_price: 10,
            is_premium: false,
            context: {
              is_raining: false,
              is_rush_hour: false,
              urgency_score: 1,
            },
            bid: {
              driver_id: 'driver-sim-1',
              amount: 14,
            },
          }
        : {
            user_id: 'atlas-sim-storm',
            target_price: 10,
            is_premium: false,
            context: {
              is_raining: true,
              is_rush_hour: false,
              urgency_score: 10,
            },
            bid: {
              driver_id: 'driver-sim-2',
              amount: 14,
            },
          }

    setDispatcherSimRunning(true)
    appendDispatcherLog(`[${scenario}] POST /dispatch/bid (target=$10, bid=$14)`) 

    try {
      const response = await fetch(`${DISPATCHER_SERVICE_BASE_URL}/dispatch/bid`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        appendDispatcherLog(`[${scenario}] HTTP ${response.status} from dispatcher.`)
        return
      }

      const json = (await response.json()) as unknown
      if (!isDispatcherNegotiationResult(json)) {
        appendDispatcherLog(`[${scenario}] Unexpected response: ${JSON.stringify(json)}`)
        return
      }

      appendDispatcherLog(
        `[${scenario}] status=${json.status} counter=${json.counter_amount ?? '—'}`,
      )
      appendDispatcherLog(`[${scenario}] reasoning: ${json.reasoning}`)
    } catch {
      appendDispatcherLog(`[${scenario}] Network error talking to dispatcher.`)
    } finally {
      setDispatcherSimRunning(false)
    }
  }

  const dispatcherCardBaseClass =
    'group rounded-xl2 border border-white/10 bg-black/20 p-4 shadow-glass transition-transform'

  const dispatcherCardContent = (
    <>
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-white/90">Dispatcher Service</div>
          <div className="mt-1 text-xs text-white/55">dispatcher-service</div>
        </div>

        <div className="rounded-lg bg-white/5 px-2 py-1 text-[11px] text-white/70">
          2 scenarios
        </div>
      </div>

      <ServiceBadge state={dispatcherState} label="Dispatcher" />

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          className="rounded-lg bg-white/5 px-3 py-1 text-xs text-white/80 transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={() => void runDispatcherScenario('Sunny Day')}
          disabled={!canRunDispatcherSimulation}
        >
          Sunny Day
        </button>

        <button
          type="button"
          className="rounded-lg bg-white/5 px-3 py-1 text-xs text-white/80 transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={() => void runDispatcherScenario('Stormy Night')}
          disabled={!canRunDispatcherSimulation}
        >
          Stormy Night
        </button>

        <button
          type="button"
          className="rounded-lg bg-white/5 px-3 py-1 text-xs text-white/80 transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={() => setDispatcherLog([])}
          disabled={dispatcherLog.length === 0}
        >
          Clear Log
        </button>
      </div>

      <div className="mt-3 rounded-xl border border-white/10 bg-black/20 p-3">
        <div className="text-[11px] font-semibold tracking-wider text-white/60">Simulation Log</div>
        <div className="mt-2 max-h-32 overflow-auto whitespace-pre-wrap font-mono text-xs text-white/70">
          {dispatcherLog.length > 0 ? dispatcherLog.join('\n') : 'Run a scenario to see the AI reasoning.'}
        </div>
      </div>
    </>
  )

  const dispatcherCard = interactive ? (
    <motion.div
      key="dispatcher-service"
      style={{ willChange: 'transform' }}
      className={dispatcherCardBaseClass}
      whileHover={{ y: -6 }}
      transition={{ type: 'spring', stiffness: 260, damping: 18 }}
    >
      {dispatcherCardContent}
    </motion.div>
  ) : (
    <div key="dispatcher-service" style={{ willChange: 'transform' }} className={dispatcherCardBaseClass}>
      {dispatcherCardContent}
    </div>
  )

  if (props.loadState === 'loading') {
    return (
      <div className="mx-auto max-w-7xl p-4">
        <div className="rounded-xl2 border border-white/10 bg-glass p-5 shadow-glass">
          <div className="text-xs font-semibold tracking-wider text-white/60">Loading</div>
          <h1 className="mt-1 text-2xl font-semibold text-white/90">Hydrating Atlas</h1>
          <div className="mt-2 text-sm text-white/60">Loading manifest.json…</div>
        </div>
      </div>
    )
  }

  if (props.loadState === 'error') {
    return (
      <div className="mx-auto max-w-7xl p-4">
        <div className="rounded-xl2 border border-white/10 bg-glass p-5 shadow-glass">
          <div className="text-xs font-semibold tracking-wider text-white/60">Error</div>
          <h1 className="mt-1 text-2xl font-semibold text-white/90">Atlas Offline</h1>
          <div className="mt-2 text-sm text-white/60">
            Failed to load manifest.json.
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-7xl p-4">
      <div className="rounded-xl2 border border-white/10 bg-glass p-5 shadow-glass">
        <div className="text-xs font-semibold tracking-wider text-white/60">
          Holographic Index
        </div>
        <h1 className="mt-1 text-2xl font-semibold text-white/90">
          Map the system. Navigate the shards.
        </h1>
        <div className="mt-2 text-sm text-white/60">
          Futuristic documentation portal. Zero-crash posture.
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {dispatcherCard}
          {props.nodes.map((project) => {
            const isExpanded = expanded === project.id

            const onCardClick = () => {
              if (!isTouch) {
                navigate(project.path)
                return
              }

              if (!isExpanded) {
                setExpanded(project.id)
                return
              }

              navigate(project.path)
            }

            const baseClassName =
              'group cursor-pointer rounded-xl2 border border-white/10 bg-black/20 p-4 shadow-glass transition-transform'

            const content = (
              <>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-white/90">
                      {project.title}
                    </div>
                    <div className="mt-1 text-xs text-white/55">{project.id}</div>
                  </div>

                  <div className="rounded-lg bg-white/5 px-2 py-1 text-[11px] text-white/70">
                    {project.children?.length ?? 0} nodes
                  </div>
                </div>

                {isTouch ? (
                  <div
                    className={
                      'mt-4 text-sm text-white/70 transition-all ' +
                      (isExpanded ? 'max-h-40 opacity-100' : 'max-h-0 opacity-0')
                    }
                  >
                    Tap again to open.
                  </div>
                ) : null}

                {project.id === 'support-service' ? (
                  <>
                    <SupportBadge state={supportState} />
                    <LiveStatsBadge state={statsState} stats={liveStats} />
                  </>
                ) : (
                  <SupportBadge state={supportState} />
                )}
              </>
            )

            if (interactive) {
              return (
                <motion.div
                  key={project.id}
                  style={{ willChange: 'transform' }}
                  className={baseClassName + (isExpanded ? ' ring-1 ring-cyan/30' : '')}
                  onClick={onCardClick}
                  whileHover={{ y: -6 }}
                  transition={{ type: 'spring', stiffness: 260, damping: 18 }}
                >
                  {content}
                </motion.div>
              )
            }

            return (
              <div
                key={project.id}
                style={{ willChange: 'transform' }}
                className={baseClassName + (isExpanded ? ' ring-1 ring-cyan/30' : '')}
                onClick={onCardClick}
              >
                {content}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
