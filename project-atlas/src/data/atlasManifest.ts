import { type TreeNode } from './projectTree'

export type AtlasManifestV1 = {
  generatedAt?: string
  root?: string
  files: string[]
}

export type AtlasManifestTree = TreeNode[]

export type AtlasManifest = AtlasManifestV1 | AtlasManifestTree

let cachedManifest: AtlasManifest | null = null
let inFlight: Promise<AtlasManifest> | null = null

function isAtlasManifestV1(value: unknown): value is AtlasManifestV1 {
  if (!value || typeof value !== 'object') return false
  return Array.isArray((value as AtlasManifestV1).files)
}

function manifestUrl() {
  const base = import.meta.env.BASE_URL ?? '/'
  const normalized = base.endsWith('/') ? base : `${base}/`
  return `${normalized}manifest.json`
}

export async function fetchAtlasManifest(options?: { signal?: AbortSignal }): Promise<AtlasManifest> {
  if (cachedManifest) return cachedManifest

  const allowInFlightCache = !options?.signal
  if (allowInFlightCache && inFlight) return inFlight

  const promise = (async () => {
    const response = await fetch(manifestUrl(), { signal: options?.signal })
    if (!response.ok) {
      throw new Error(`Failed to load manifest.json (${response.status})`)
    }

    const json = (await response.json()) as unknown
    if (Array.isArray(json)) {
      cachedManifest = json as AtlasManifestTree
      return cachedManifest
    }

    if (!isAtlasManifestV1(json)) {
      throw new Error('Invalid manifest.json payload')
    }

    cachedManifest = json
    return json
  })()

  if (allowInFlightCache) {
    inFlight = promise
    promise.finally(() => {
      if (inFlight === promise) inFlight = null
    })
  }

  return promise
}
