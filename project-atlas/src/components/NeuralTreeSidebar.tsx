import { ChevronDown, ChevronRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { type TreeNode } from '../data/projectTree'
import { readJson, writeJson } from '../lib/storage'

type NeuralTreeSidebarProps = {
  nodes: TreeNode[]
  onNavigate?: () => void
}

type NodeRowProps = {
  node: TreeNode
  depth: number
  expanded: Record<string, boolean>
  setExpanded: (next: Record<string, boolean>) => void
  onNavigate?: () => void
}

function NodeRow(props: NodeRowProps) {
  const location = useLocation()
  const hasChildren = Boolean(props.node.children && props.node.children.length > 0)
  const isExpanded = Boolean(props.expanded[props.node.id])
  const active = location.pathname === props.node.path

  const indent = Math.min(props.depth, 6) * 12

  const toggle = () =>
    props.setExpanded({
      ...props.expanded,
      [props.node.id]: !isExpanded,
    })

  return (
    <div>
      <div
        className={
          'group flex items-center gap-2 rounded-lg px-2 py-1.5 text-sm ' +
          (active
            ? 'bg-cyan/10 text-cyan shadow-[0_0_0_1px_rgba(0,243,255,0.20)_inset]'
            : 'text-white/85 hover:bg-white/5')
        }
        style={{ paddingLeft: 8 + indent }}
      >
        {hasChildren ? (
          <button
            type="button"
            onClick={toggle}
            className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-white/5 text-white/80 hover:bg-white/10"
            aria-label={isExpanded ? 'Collapse' : 'Expand'}
          >
            {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        ) : (
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-white/5" />
        )}

        <Link
          to={props.node.path}
          onClick={props.onNavigate}
          className="min-w-0 flex-1 truncate"
          title={props.node.title}
        >
          {props.node.title}
        </Link>
      </div>

      {hasChildren && isExpanded ? (
        <div className="mt-1">
          {props.node.children!.map((child) => (
            <NodeRow
              key={child.id}
              node={child}
              depth={props.depth + 1}
              expanded={props.expanded}
              setExpanded={props.setExpanded}
              onNavigate={props.onNavigate}
            />
          ))}
        </div>
      ) : null}
    </div>
  )
}

export default function NeuralTreeSidebar(props: NeuralTreeSidebarProps) {
  const storageKey = 'atlas.expandedNodes.v1'
  const [expanded, setExpanded] = useState<Record<string, boolean>>(() =>
    readJson<Record<string, boolean>>(storageKey, {}),
  )

  useEffect(() => {
    writeJson(storageKey, expanded)
  }, [expanded])

  return (
    <div className="h-full overflow-auto p-3">
      <div className="rounded-xl2 border border-white/10 bg-glass p-3 shadow-glass">
        <div className="mb-2 text-xs font-semibold tracking-wider text-white/60">
          Neural Index
        </div>

        <nav className="space-y-1">
          {props.nodes.map((node) => (
            <NodeRow
              key={node.id}
              node={node}
              depth={0}
              expanded={expanded}
              setExpanded={setExpanded}
              onNavigate={props.onNavigate}
            />
          ))}
        </nav>
      </div>
    </div>
  )
}
