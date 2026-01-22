type ContentLoader = () => Promise<string>

const loaders = import.meta.glob('../content/**/*.{md,txt}', {
  query: '?raw',
  import: 'default',
}) as Record<string, ContentLoader>

function normalizeRelativePath(value: string) {
  return value.trim().replace(/\\/g, '/').replace(/^\/+/, '')
}

export async function loadAtlasContent(relativePath: string): Promise<string | null> {
  const normalized = normalizeRelativePath(relativePath)
  const key = `../content/${normalized}`
  const loader = loaders[key]
  if (!loader) return null

  try {
    return await loader()
  } catch {
    return null
  }
}
