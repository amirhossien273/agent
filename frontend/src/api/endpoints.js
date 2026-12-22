const resource = (root, id) => `${root}/${encodeURIComponent(id)}`

export const endpoints = {
  auth: '/auth',
  me: '/auth/me',
  workspaces: '/workspaces',
  websites: '/websites',
  website: (id) => resource('/websites', id),
  agents: '/agents',
  aiModels: '/ai-models',
  aiModel: (id) => resource('/ai-models', id),
  agent: (id) => resource('/agents', id),
  conversations: '/conversations',
  conversation: (id) => resource('/conversations', id),
  contents: '/contents',
  content: (id) => resource('/contents', id),
  tasks: '/tasks',
  task: (id) => resource('/tasks', id),
  media: '/media',
  asset: (id) => resource('/media', id),
  reports: '/reports',
  providers: '/providers',
  templates: '/prompt-templates',
  tools: '/tools',
}

export function idempotent(key) {
  return key ? { headers: { 'Idempotency-Key': key } } : {}
}
