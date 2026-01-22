import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import fs from 'node:fs'
import net from 'node:net'

// https://vite.dev/config/
const projectAtlasEnvFile = new URL('./project-atlas.env', import.meta.url)

function loadProjectAtlasEnvDefaults() {
  if (!fs.existsSync(projectAtlasEnvFile)) return

  const content = fs.readFileSync(projectAtlasEnvFile, 'utf8')
  for (const rawLine of content.split(/\r?\n/)) {
    const line = rawLine.trim()
    if (!line || line.startsWith('#')) continue

    const eqIndex = line.indexOf('=')
    if (eqIndex === -1) continue

    const key = line.slice(0, eqIndex).trim()
    const value = line.slice(eqIndex + 1).trim()
    if (!key) continue

    if (process.env[key] == null || process.env[key] === '') {
      process.env[key] = value
    }
  }
}

loadProjectAtlasEnvDefaults()

async function isPortAvailable(port: number) {
  return await new Promise<boolean>((resolve) => {
    const server = net.createServer()
    server.unref()
    server.on('error', () => resolve(false))
    server.listen({ port, host: '0.0.0.0' }, () => {
      server.close(() => resolve(true))
    })
  })
}

async function chooseAtlasPort() {
  if (await isPortAvailable(3005)) return 3005
  if (await isPortAvailable(3006)) return 3006
  return 0
}

export default defineConfig(async () => {
  const port = await chooseAtlasPort()
  return {
    plugins: [react()],
    server: {
      host: true,
      port,
      strictPort: true,
    },
    preview: {
      host: true,
      port,
      strictPort: true,
    },
  }
})
