export const routes = {
  dashboard: '/dashboard',
  login: '/login',
  register: '/register',
  websites: '/websites',
  createWebsite: '/websites/create',
  agents: '/agents',
  conversations: '/conversations',
  chat: '/agents/chat',
  contents: '/contents',
  createContent: '/contents/create',
  tasks: '/tasks',
  media: '/media',
  seo: '/seo',
  strategy: '/strategy',
  brands: '/brands',
  templates: '/templates',
  activity: '/activity',
  reports: '/reports',
  settings: '/settings',
  profile: '/profile',
}
export const websiteLink = (id) => routes.websites + '/' + encodeURIComponent(id)
export const tasksLink = (id) => routes.tasks + '/' + encodeURIComponent(id)
