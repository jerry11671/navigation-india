import React from 'react'

type ErrorBoundaryState = {
  hasError: boolean
  error: Error | null
}

type ErrorBoundaryProps = {
  name?: string
  children: React.ReactNode
  fallback?:
    | React.ReactNode
    | ((args: { error: Error; reset: () => void; name?: string }) => React.ReactNode)
}

export default class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = {
    hasError: false,
    error: null,
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error) {
    console.error('Project Atlas render crash:', this.props.name ?? 'Unnamed boundary', error)
  }

  private reset = () => {
    this.setState({ hasError: false, error: null })
  }

  render() {
    if (!this.state.hasError || !this.state.error) return this.props.children

    const { fallback, name } = this.props
    const error = this.state.error

    if (typeof fallback === 'function') {
      return fallback({ error, reset: this.reset, name })
    }

    if (fallback) return fallback

    return (
      <div className="p-6">
        <div className="max-w-2xl rounded-xl2 border border-white/10 bg-glass p-5 shadow-glass">
          <div className="text-sm font-semibold text-cyan">Render Failure</div>
          <div className="mt-1 text-xs text-white/60">{name ?? 'Project Atlas'}</div>
          <div className="mt-3 rounded-lg border border-white/10 bg-black/30 p-3 font-mono text-xs text-white/80">
            {error.message || 'Unknown error'}
          </div>
          <div className="mt-4 flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg bg-white/10 px-3 py-2 text-sm text-white hover:bg-white/15"
              onClick={this.reset}
            >
              Retry
            </button>
            <button
              type="button"
              className="rounded-lg bg-cyan/15 px-3 py-2 text-sm text-cyan hover:bg-cyan/20"
              onClick={() => window.location.reload()}
            >
              Reload
            </button>
          </div>
        </div>
      </div>
    )
  }
}
