import type { EnvRow } from '../components/EnvTable'

type ProjectShards = {
  env: EnvRow[]
  runbooks: Record<string, string>
  diagrams: Record<string, string>
}

const fallback: ProjectShards = {
  env: [],
  runbooks: {
    default: '# No Runbooks\n\nThis shard has not been indexed yet.',
  },
  diagrams: {
    default: '',
  },
}

const supportService: ProjectShards = {
  env: [
    {
      key: 'DB_URL',
      value: 'postgresql+asyncpg://<user>:<password>@<host>:<port>/<database>',
      description: 'Async SQLAlchemy DSN for Postgres.',
    },
    {
      key: 'SUPPORT_ENCRYPTION_KEY',
      value: '<urlsafe-base64-32-bytes>',
      description: 'AES-256-GCM key for encrypting ticket descriptions.',
    },
    {
      key: 'SUPPORT_CORS_ORIGINS',
      value: '<atlas-origin>,<atlas-origin-alt>',
      description: 'Comma-separated CORS allowlist.',
    },
    {
      key: 'SUPPORT_SERVICE_ENV',
      value: 'dev',
      description: 'Environment label (dev/qa/prod).',
    },
  ],
  runbooks: {
    overview:
      '# Support Service\n\nA FastAPI service that stores encrypted support tickets and exposes live operational stats.\n\n## Health\n- `GET /health`\n\n## Live Stats\n- `GET /support/stats/live`\n\n## Notes\n- Ticket descriptions are encrypted at rest.\n- Live stats group by status and severity.',
    'api-surface':
      '# API Surface\n\n## Tickets\n- `POST /support/ticket/create`\n\n## Tiles\n- `POST /support/tile/create`\n\n## Stats\n- `GET /support/stats/live`\n\n## Health\n- `GET /health`',
    runtime:
      '# Runtime\n\n## Container\n- Uvicorn on port 8020\n\n## Database\n- Postgres (async driver)\n\n## Startup\n- DB connectivity preflight\n- Alembic migrations\n- Uvicorn',
    default: '# Support Service\n\nShard data unavailable for this section.',
  },
  diagrams: {
    architecture:
      'flowchart TD\n  A[Client / Atlas] -->|HTTP| B[FastAPI Support Service]\n  B -->|asyncpg| C[(Postgres)]\n  B --> D[Encryption Layer]\n  D --> C',
    overview:
      'flowchart LR\n  A[Atlas] --> B[/health]\n  A --> C[/support/stats/live]\n  A --> D[/support/ticket/create]',
    default: '',
  },
}

const projectMap: Record<string, ProjectShards> = {
  'support-service': supportService,
}

export function getProjectShards(projectId: string): ProjectShards {
  return projectMap[projectId] ?? fallback
}

export function pickShardText(map: Record<string, string>, section: string) {
  if (section in map) return map[section]
  if ('default' in map) return map.default
  return ''
}
