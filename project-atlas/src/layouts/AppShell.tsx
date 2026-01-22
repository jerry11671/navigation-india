import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import CortexSearch from '../components/CortexSearch'
import ErrorBoundary from '../components/ErrorBoundary'
import NeuralTreeSidebar from '../components/NeuralTreeSidebar'
import ShellHeader from '../components/ShellHeader'
import { type TreeItem, type TreeNode } from '../data/projectTree'
import { useMediaQuery } from '../hooks/useMediaQuery'

type AppShellProps = {
  nodes: TreeNode[]
  items: TreeItem[]
}

export default function AppShell(props: AppShellProps) {
  const isMobile = useMediaQuery('(max-width: 767px)')
  const [searchOpen, setSearchOpen] = useState(false)
  const location = useLocation()

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() !== 'k') return
      if (!event.ctrlKey && !event.metaKey) return
      event.preventDefault()
      setSearchOpen(true)
    }

    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [])

  if (isMobile) {
    return (
      <MobileAppShell
        key={location.pathname}
        nodes={props.nodes}
        items={props.items}
        searchOpen={searchOpen}
        onSearchOpenChange={setSearchOpen}
      />
    )
  }

  return (
    <DesktopAppShell
      nodes={props.nodes}
      items={props.items}
      searchOpen={searchOpen}
      onSearchOpenChange={setSearchOpen}
    />
  )
}

type AppShellContentProps = AppShellProps & {
  searchOpen: boolean
  onSearchOpenChange: (next: boolean) => void
}

function DesktopAppShell(props: AppShellContentProps) {
  const sidebar = (
    <div className="h-full border-r border-white/10 bg-black/10">
      <NeuralTreeSidebar nodes={props.nodes} onNavigate={() => undefined} />
    </div>
  )

  return (
    <div className="flex h-full flex-col">
      <ShellHeader
        isMobile={false}
        sidebarOpen={false}
        onToggleSidebar={() => undefined}
        onOpenSearch={() => props.onSearchOpenChange(true)}
      />

      <CortexSearch
        items={props.items}
        open={props.searchOpen}
        onOpenChange={props.onSearchOpenChange}
      />

      <div className="mx-auto flex w-full max-w-7xl flex-1 overflow-hidden">
        <aside className="w-80 shrink-0">{sidebar}</aside>

        <main className="min-w-0 flex-1 overflow-auto">
          <ErrorBoundary name="Data Shard">
            <Outlet />
          </ErrorBoundary>
        </main>
      </div>
    </div>
  )
}

function MobileAppShell(props: AppShellContentProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const sidebar = (
    <div className="h-full border-r border-white/10 bg-black/10">
      <NeuralTreeSidebar nodes={props.nodes} onNavigate={() => setSidebarOpen(false)} />
    </div>
  )

  return (
    <div className="flex h-full flex-col">
      <ShellHeader
        isMobile={true}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen((v) => !v)}
        onOpenSearch={() => props.onSearchOpenChange(true)}
      />

      <CortexSearch
        items={props.items}
        open={props.searchOpen}
        onOpenChange={props.onSearchOpenChange}
      />

      <div className="mx-auto flex w-full max-w-7xl flex-1 overflow-hidden">
        <>
          <div
            className={
              'fixed inset-0 z-20 bg-black/70 backdrop-blur-sm transition-opacity ' +
              (sidebarOpen ? 'opacity-100' : 'pointer-events-none opacity-0')
            }
            onClick={() => setSidebarOpen(false)}
          />
          <aside
            className={
              'fixed left-0 top-14 bottom-0 z-30 w-[min(88vw,20rem)] transform transition-transform duration-200 ' +
              (sidebarOpen ? 'translate-x-0' : '-translate-x-full')
            }
          >
            {sidebar}
          </aside>
        </>

        <main className="min-w-0 flex-1 overflow-auto">
          <ErrorBoundary name="Data Shard">
            <Outlet />
          </ErrorBoundary>
        </main>
      </div>
    </div>
  )
}
