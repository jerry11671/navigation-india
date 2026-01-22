import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

function normalizeRelativePath(value) {
  return value.replace(/\\/g, '/').replace(/^\/+/, '')
}

function stripExtension(name) {
  return name.replace(/\.[^/.]+$/, '')
}

function formatWord(word) {
  if (!word) return word
  if (word.toUpperCase() === word) {
    if (word.length <= 3) return word
    if (word === 'README') return 'README'
    return word[0].toUpperCase() + word.slice(1).toLowerCase()
  }

  return word[0].toUpperCase() + word.slice(1)
}

function humanizeSegment(segment, isFile) {
  const base = isFile ? stripExtension(segment) : segment
  if (base.toUpperCase() === 'README') return 'README'

  const normalized = base.replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim()
  if (!normalized) return base

  return normalized
    .split(' ')
    .map((word) => formatWord(word))
    .join(' ')
}

function parseFrontmatter(markdown) {
  const match = markdown.match(/^---\s*\r?\n([\s\S]*?)\r?\n---\s*(?:\r?\n|$)/)
  if (!match) return null

  const raw = match[1]
  const out = {}

  for (const rawLine of raw.split(/\r?\n/)) {
    const line = rawLine.trim()
    if (!line) continue
    if (line.startsWith('#')) continue

    const colonIndex = line.indexOf(':')
    if (colonIndex === -1) continue

    const key = line.slice(0, colonIndex).trim()
    const valueRaw = line.slice(colonIndex + 1).trim()
    if (!key) continue

    let value = valueRaw
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1)
    }

    out[key] = value
  }

  return out
}

function isDocFile(name) {
  const lower = name.toLowerCase()
  return lower.endsWith('.md') || lower.endsWith('.txt')
}

function isReadme(name) {
  const lower = name.toLowerCase()
  return lower === 'readme.md' || lower === 'readme.txt'
}

function toDocPath(relativePath) {
  const normalized = normalizeRelativePath(relativePath)
  return `/doc/${encodeURI(normalized)}`
}

function compareDirEntries(a, b) {
  const aIsDir = a.isDirectory()
  const bIsDir = b.isDirectory()
  const aName = a.name.toLowerCase()
  const bName = b.name.toLowerCase()

  const aIsReadme = !aIsDir && isReadme(a.name)
  const bIsReadme = !bIsDir && isReadme(b.name)
  if (aIsReadme !== bIsReadme) return aIsReadme ? -1 : 1

  if (aIsDir !== bIsDir) return aIsDir ? -1 : 1

  return aName.localeCompare(bName)
}

function readTitleFromFile(filePath) {
  const ext = path.extname(filePath).toLowerCase()
  const fileName = path.basename(filePath)

  if (ext === '.md') {
    try {
      const markdown = fs.readFileSync(filePath, 'utf8')
      const frontmatter = parseFrontmatter(markdown)
      const title = frontmatter?.title
      if (typeof title === 'string' && title.trim()) {
        return title.trim()
      }
    } catch {
    }
  }

  return humanizeSegment(fileName, true)
}

function buildTreeFromDirectory(contentRoot, dirPath, relativeDir) {
  const entries = fs.readdirSync(dirPath, { withFileTypes: true }).filter((e) => !e.name.startsWith('.'))
  entries.sort(compareDirEntries)

  const children = []

  for (const entry of entries) {
    const full = path.join(dirPath, entry.name)
    const rel = relativeDir ? `${relativeDir}/${entry.name}` : entry.name
    const relNormalized = normalizeRelativePath(rel)

    if (entry.isDirectory()) {
      const section = buildTreeFromDirectory(contentRoot, full, relNormalized)
      if (section) children.push(section)
      continue
    }

    if (!entry.isFile()) continue
    if (!isDocFile(entry.name)) continue

    const title = readTitleFromFile(full)
    const node = {
      id: relNormalized,
      title,
      path: toDocPath(relNormalized),
    }

    children.push(node)
  }

  if (children.length === 0) return null

  const directoryName = path.basename(dirPath)
  const id = relativeDir
  const readmeNode = children.find((child) => isReadme(child.id.split('/').pop() ?? ''))

  return {
    id,
    title: humanizeSegment(directoryName, false),
    path: readmeNode?.path ?? children[0].path,
    children,
  }
}

function buildRootManifest(contentRoot) {
  const entries = fs.readdirSync(contentRoot, { withFileTypes: true }).filter((e) => !e.name.startsWith('.'))
  entries.sort(compareDirEntries)

  const out = []

  for (const entry of entries) {
    const full = path.join(contentRoot, entry.name)

    if (entry.isDirectory()) {
      const section = buildTreeFromDirectory(contentRoot, full, normalizeRelativePath(entry.name))
      if (section) out.push(section)
      continue
    }

    if (!entry.isFile()) continue
    if (!isDocFile(entry.name)) continue

    const rel = normalizeRelativePath(entry.name)
    out.push({
      id: rel,
      title: readTitleFromFile(full),
      path: toDocPath(rel),
    })
  }

  return out
}

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const projectRoot = path.resolve(__dirname, '..')
const contentRoot = path.resolve(projectRoot, 'src', 'content')
const outFile = path.resolve(projectRoot, 'public', 'manifest.json')

if (!fs.existsSync(contentRoot)) {
  console.error(`Content root not found: ${contentRoot}`)
  process.exit(1)
}

const manifest = buildRootManifest(contentRoot)

fs.mkdirSync(path.dirname(outFile), { recursive: true })
fs.writeFileSync(outFile, JSON.stringify(manifest, null, 2) + '\n', 'utf8')

console.log(`Wrote ${manifest.length} top-level nodes to ${outFile}`)
