import { useEffect, useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { fetchAtlasManifest } from './data/atlasManifest'
import { buildAtlasTreeFromManifest } from './data/atlasNavigation'
import { flattenTree, type TreeItem, type TreeNode } from './data/projectTree'
import AppShell from './layouts/AppShell'
import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'
import ProjectPage from './pages/ProjectPage'

function dedupeByPath(items: TreeItem[]) {
  const seen = new Set<string>()

  return items.filter((item) => {
    if (seen.has(item.path)) return false
    seen.add(item.path)
    return true
  })
}

export default function App() {
  const [nodes, setNodes] = useState<TreeNode[]>([])
  const [items, setItems] = useState<TreeItem[]>([])
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'error'>(
    'loading',
  )

  useEffect(() => {
    let cancelled = false
    const controller = new AbortController()

    fetchAtlasManifest({ signal: controller.signal })
      .then((manifest) => {
        if (cancelled) return
        const tree = Array.isArray(manifest)
          ? manifest
          : buildAtlasTreeFromManifest(manifest.files)
        setNodes(tree)
        setItems(dedupeByPath(flattenTree(tree)))
        setLoadState('ready')
      })
      .catch(() => {
        if (cancelled) return
        setNodes([])
        setItems([])
        setLoadState('error')
      })

    return () => {
      cancelled = true
      controller.abort()
    }
  }, [])

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell nodes={nodes} items={items} />}>
          <Route index element={<HomePage nodes={nodes} loadState={loadState} />} />
          <Route
            path="doc/*"
            element={<ProjectPage items={items} loadState={loadState} />}
          />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
