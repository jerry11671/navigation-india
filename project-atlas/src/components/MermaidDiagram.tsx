import { useEffect, useId, useState } from 'react'

type MermaidDiagramProps = {
  code: string
}

type MermaidState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'ready'; svg: string }
  | { status: 'error'; message: string }

type MermaidApi = {
  initialize?: (config: unknown) => void
  render?: (id: string, code: string) => Promise<unknown>
}

export default function MermaidDiagram(props: MermaidDiagramProps) {
  const id = useId().replace(/:/g, '')
  const [state, setState] = useState<MermaidState>(() =>
    props.code.trim() ? { status: 'loading' } : { status: 'idle' },
  )

  useEffect(() => {
    const source = props.code.trim()
    if (!source) {
      setState({ status: 'idle' })
      return
    }

    let cancelled = false
    setState({ status: 'loading' })

    const run = async () => {
      try {
        const mod = (await import('mermaid')) as unknown as {
          default?: unknown
        }
        const mermaid = (mod.default ?? mod) as MermaidApi

        if (typeof mermaid.initialize === 'function') {
          mermaid.initialize({
            startOnLoad: false,
            securityLevel: 'strict',
            theme: 'dark',
          })
        }

        if (typeof mermaid.render !== 'function') {
          throw new Error('Mermaid render function unavailable.')
        }

        const result = await mermaid.render(`atlas-${id}`, source)
        const svg =
          typeof result === 'string'
            ? result
            : result &&
                typeof result === 'object' &&
                'svg' in result &&
                typeof (result as { svg: unknown }).svg === 'string'
              ? (result as { svg: string }).svg
              : ''

        if (cancelled) return

        if (!svg) {
          setState({ status: 'error', message: 'Mermaid render returned empty SVG.' })
          return
        }

        setState({ status: 'ready', svg })
      } catch (err) {
        if (cancelled) return
        const message = err instanceof Error ? err.message : String(err)
        setState({ status: 'error', message })
      }
    }

    run()

    return () => {
      cancelled = true
    }
  }, [id, props.code])

  if (state.status === 'idle') {
    return <div className="text-sm text-white/60">No diagram available.</div>
  }

  if (state.status === 'loading') {
    return (
      <div className="h-28 overflow-hidden rounded-lg border border-white/10 bg-black/20">
        <div className="h-full w-1/2 bg-gradient-to-r from-transparent via-white/15 to-transparent animate-shimmer" />
      </div>
    )
  }

  if (state.status === 'error') {
    return (
      <div className="rounded-lg border border-white/10 bg-black/20 p-3">
        <div className="text-sm font-semibold text-cyan">Render Failure</div>
        <div className="mt-1 font-mono text-xs text-white/70">{state.message}</div>
      </div>
    )
  }

  return (
    <div
      className="overflow-x-auto rounded-lg border border-white/10 bg-black/20 p-2"
      dangerouslySetInnerHTML={{ __html: state.svg }}
    />
  )
}
