import { useEffect, useMemo, useState } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import ErrorBoundary from '../components/ErrorBoundary'
import MarkdownShard from '../components/MarkdownShard'
import { loadAtlasContent } from '../data/atlasContent'
import { type TreeItem } from '../data/projectTree'
import NotFoundPage from './NotFoundPage'

type ProjectPageProps = {
  items: TreeItem[]
  loadState: 'loading' | 'ready' | 'error'
}

function safeDecodeURIComponent(value: string) {
  try {
    return decodeURIComponent(value)
  } catch {
    return value
  }
}

export default function ProjectPage(props: ProjectPageProps) {
  const location = useLocation()
  const params = useParams()

  const relativePath = useMemo(() => {
    const raw = params['*'] ?? ''
    if (!raw) return ''
    return safeDecodeURIComponent(raw).replace(/^\/+/, '')
  }, [params])

  const [markdown, setMarkdown] = useState<string | null>(null)
  const [contentState, setContentState] = useState<'loading' | 'ready' | 'missing'>(
    'loading',
  )

  useEffect(() => {
    let cancelled = false

    const scheduleReset = (nextState: 'loading' | 'missing') => {
      Promise.resolve().then(() => {
        if (cancelled) return
        setMarkdown(null)
        setContentState(nextState)
      })
    }

    if (!relativePath) {
      scheduleReset('missing')
      return () => {
        cancelled = true
      }
    }

    scheduleReset('loading')

    loadAtlasContent(relativePath).then((raw) => {
      if (cancelled) return
      if (raw == null) {
        setMarkdown(null)
        setContentState('missing')
        return
      }

      setMarkdown(raw)
      setContentState('ready')
    })

    return () => {
      cancelled = true
    }
  }, [relativePath])

  const current = props.items.find((i) => i.path === location.pathname)

  if (contentState === 'missing') {
    return <NotFoundPage />
  }

  const title = current?.title ?? relativePath.split('/').pop() ?? 'Document'
  const breadcrumbs = current?.breadcrumbs ?? (relativePath ? relativePath.split('/') : [])

  return (
    <div className="mx-auto max-w-5xl p-4">
      <div className="rounded-xl2 border border-white/10 bg-glass p-5 shadow-glass">
        <div className="text-xs font-semibold tracking-wider text-white/60">
          {breadcrumbs.join('  /  ')}
        </div>
        <h1 className="mt-1 text-2xl font-semibold text-white/90">{title}</h1>
        {props.loadState === 'error' ? (
          <div className="mt-2 text-sm text-white/60">Navigation unavailable.</div>
        ) : null}
      </div>

      <ErrorBoundary name="Content Shard">
        <div className="mt-4 rounded-xl2 border border-white/10 bg-black/20 p-4 shadow-glass">
          {contentState === 'loading' ? (
            <div className="text-sm text-white/60">Loading document…</div>
          ) : (
            <MarkdownShard markdown={markdown ?? ''} />
          )}
        </div>
      </ErrorBoundary>
    </div>
  )
}
