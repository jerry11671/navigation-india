function normalizeBaseUrl(value: unknown) {
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  if (!trimmed) return null
  return trimmed.replace(/\/+$/, '')
}

export const SUPPORT_SERVICE_BASE_URL = normalizeBaseUrl(
  import.meta.env.VITE_SUPPORT_SERVICE_BASE_URL,
)

export const DISPATCHER_SERVICE_BASE_URL = normalizeBaseUrl(
  import.meta.env.VITE_DISPATCHER_SERVICE_BASE_URL,
)

export const ATLAS_TITLE = 'Project Atlas'
