export type TreeNode = {
  id: string
  title: string
  path: string
  children?: TreeNode[]
}

export type TreeItem = {
  id: string
  title: string
  path: string
  breadcrumbs: string[]
}

export const atlasTree: TreeNode[] = [
  {
    id: 'admin-panel',
    title: 'Admin Panel',
    path: '/project/admin-panel/overview',
    children: [
      { id: 'admin-panel-overview', title: 'Overview', path: '/project/admin-panel/overview' },
      { id: 'admin-panel-architecture', title: 'Architecture', path: '/project/admin-panel/architecture' },
      { id: 'admin-panel-runtime', title: 'Runtime', path: '/project/admin-panel/runtime' },
    ],
  },
  {
    id: 'admin-panel-new',
    title: 'Admin Panel (New)',
    path: '/project/admin-panel-new/overview',
    children: [
      { id: 'admin-panel-new-overview', title: 'Overview', path: '/project/admin-panel-new/overview' },
      { id: 'admin-panel-new-architecture', title: 'Architecture', path: '/project/admin-panel-new/architecture' },
      { id: 'admin-panel-new-runtime', title: 'Runtime', path: '/project/admin-panel-new/runtime' },
    ],
  },
  {
    id: 'support-service',
    title: 'Support Service',
    path: '/project/support-service/overview',
    children: [
      { id: 'support-service-overview', title: 'Overview', path: '/project/support-service/overview' },
      { id: 'support-service-api', title: 'API Surface', path: '/project/support-service/api-surface' },
      { id: 'support-service-runtime', title: 'Runtime', path: '/project/support-service/runtime' },
    ],
  },
  {
    id: 'customer-app-new',
    title: 'Customer App',
    path: '/project/customer-app-new/overview',
    children: [
      { id: 'customer-app-new-overview', title: 'Overview', path: '/project/customer-app-new/overview' },
      { id: 'customer-app-new-architecture', title: 'Architecture', path: '/project/customer-app-new/architecture' },
      { id: 'customer-app-new-config', title: 'Config', path: '/project/customer-app-new/config' },
    ],
  },
  {
    id: 'driver-app-new',
    title: 'Driver App',
    path: '/project/driver-app-new/overview',
    children: [
      { id: 'driver-app-new-overview', title: 'Overview', path: '/project/driver-app-new/overview' },
      { id: 'driver-app-new-architecture', title: 'Architecture', path: '/project/driver-app-new/architecture' },
      { id: 'driver-app-new-config', title: 'Config', path: '/project/driver-app-new/config' },
    ],
  },
  {
    id: 'nexus-core',
    title: 'Nexus Core',
    path: '/project/nexus-core/overview',
    children: [
      { id: 'nexus-core-overview', title: 'Overview', path: '/project/nexus-core/overview' },
      { id: 'nexus-core-architecture', title: 'Architecture', path: '/project/nexus-core/architecture' },
      { id: 'nexus-core-runtime', title: 'Runtime', path: '/project/nexus-core/runtime' },
    ],
  },
  {
    id: 'monitoring',
    title: 'Monitoring',
    path: '/project/monitoring/overview',
    children: [
      { id: 'monitoring-overview', title: 'Overview', path: '/project/monitoring/overview' },
      { id: 'monitoring-runtime', title: 'Runtime', path: '/project/monitoring/runtime' },
    ],
  },
]

export function flattenTree(nodes: TreeNode[], ancestors: string[] = []): TreeItem[] {
  const out: TreeItem[] = []

  for (const node of nodes) {
    const breadcrumbs = [...ancestors, node.title]
    out.push({ id: node.id, title: node.title, path: node.path, breadcrumbs })

    if (node.children && node.children.length > 0) {
      out.push(...flattenTree(node.children, breadcrumbs))
    }
  }

  return out
}
