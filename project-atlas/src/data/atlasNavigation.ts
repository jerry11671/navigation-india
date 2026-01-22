import { type TreeNode } from './projectTree'

type BuildNode = {
  segment: string
  filePath?: string
  children: Map<string, BuildNode>
}

function normalizeRelativePath(value: string) {
  return value.trim().replace(/\\/g, '/').replace(/^\/+/, '')
}

function isSupportedDoc(path: string) {
  const normalized = normalizeRelativePath(path).toLowerCase()
  return normalized.endsWith('.md') || normalized.endsWith('.txt')
}

function stripExtension(name: string) {
  return name.replace(/\.[^/.]+$/, '')
}

function formatWord(word: string) {
  if (!word) return word
  if (word.toUpperCase() === word) {
    if (word.length <= 3) return word
    if (word === 'README') return 'README'
    return word[0].toUpperCase() + word.slice(1).toLowerCase()
  }
  return word[0].toUpperCase() + word.slice(1)
}

function humanizeSegment(segment: string, isFile: boolean) {
  const base = isFile ? stripExtension(segment) : segment
  if (base.toUpperCase() === 'README') return 'README'

  const normalized = base.replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim()
  if (!normalized) return base

  return normalized
    .split(' ')
    .map((word) => formatWord(word))
    .join(' ')
}

function toDocPath(relativePath: string) {
  const normalized = normalizeRelativePath(relativePath)
  return `/doc/${encodeURI(normalized)}`
}

function isReadmeNodeId(id: string) {
  const last = id.split('/').pop()?.toLowerCase() ?? ''
  return last === 'readme.md' || last === 'readme.txt'
}

function pickDirectoryPath(children: TreeNode[]) {
  const readme = children.find((n) => isReadmeNodeId(n.id))
  return readme?.path ?? children[0]?.path ?? '/'
}

function compareBuildNodes(a: BuildNode, b: BuildNode) {
  const aIsFile = Boolean(a.filePath)
  const bIsFile = Boolean(b.filePath)
  const aKey = a.segment.toLowerCase()
  const bKey = b.segment.toLowerCase()

  const aIsReadme = aKey === 'readme.md' || aKey === 'readme.txt'
  const bIsReadme = bKey === 'readme.md' || bKey === 'readme.txt'
  if (aIsReadme !== bIsReadme) return aIsReadme ? -1 : 1

  if (aIsFile !== bIsFile) return aIsFile ? 1 : -1

  return aKey.localeCompare(bKey)
}

function insertPath(root: BuildNode, relativePath: string) {
  const normalized = normalizeRelativePath(relativePath)
  const parts = normalized.split('/').filter(Boolean)
  if (parts.length === 0) return

  let current = root
  for (let i = 0; i < parts.length; i += 1) {
    const segment = parts[i]
    const next = current.children.get(segment) ?? {
      segment,
      children: new Map<string, BuildNode>(),
    }
    current.children.set(segment, next)
    current = next
  }

  current.filePath = normalized
}

function toTree(nodes: Iterable<BuildNode>, ancestors: string[]): TreeNode[] {
  const sorted = Array.from(nodes).sort(compareBuildNodes)

  return sorted.map((node) => {
    const isFile = Boolean(node.filePath)
    const id = [...ancestors, node.segment].join('/')
    const title = humanizeSegment(node.segment, isFile)
    const childNodes = toTree(node.children.values(), [...ancestors, node.segment])

    const path = isFile ? toDocPath(node.filePath!) : pickDirectoryPath(childNodes)

    const out: TreeNode = {
      id,
      title,
      path,
    }

    if (childNodes.length > 0) {
      out.children = childNodes
    }

    return out
  })
}

export function buildAtlasTreeFromManifest(files: string[]): TreeNode[] {
  const root: BuildNode = { segment: '', children: new Map<string, BuildNode>() }

  for (const file of files) {
    if (!isSupportedDoc(file)) continue
    insertPath(root, file)
  }

  return toTree(root.children.values(), [])
}
