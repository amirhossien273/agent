import { routes } from '@/constants/routes'

export const primaryNavigation = [
  { key: 'websites', href: routes.websites, tone: 'blue' },
  { key: 'workflowAgent', href: routes.workflows, tone: 'mint' },
  { key: 'assistant', href: routes.chat, tone: 'violet' },
  { key: 'seoAgent', href: routes.seo, tone: 'pink' },
  { key: 'growthAgent', href: routes.growth, tone: 'mint' },
  { key: 'strategyAgent', href: routes.strategy, tone: 'violet' },
  { key: 'tasks', href: routes.tasks, tone: 'mint' },
]

export const secondaryNavigation = [
  {
    key: 'models',
    href: '/settings/models',
    icon: 'memory',
    tone: 'violet',
    permission: 'manageWorkspace',
  },
  { key: 'settings', href: routes.settings, icon: 'settings', tone: 'blue' },
  {
    key: 'activity',
    href: routes.activity,
    icon: 'analytics',
    tone: 'pink',
    permission: 'viewReports',
  },
]
