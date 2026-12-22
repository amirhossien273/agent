import { z } from 'zod'

export const websiteTypes = ['blog', 'corporate', 'ecommerce', 'portfolio', 'news', 'educational']
const credential = z.string().max(160)
const website = z.object({
  name: z.string().trim().min(1).max(160),
  url: z.url({ protocol: /^https$/ }).max(2048),
  username: credential,
  application_password: credential,
  language: z.enum(['en', 'fa']),
  timezone: z.string().trim().min(1).max(160),
  default_status: z.enum(['draft', 'pending', 'private']),
  website_type: z.enum(websiteTypes),
  active: z.boolean(),
  provider_id: z.uuid().or(z.literal('')).nullable().optional(),
  blocked_tools: z.string().max(4000).optional(),
})

export const createWebsiteSchema = website.extend({
  username: credential.min(1),
  application_password: credential.min(1),
})
export const editWebsiteSchema = website.refine(
  (values) => Boolean(values.username) === Boolean(values.application_password),
  {
    path: ['application_password'],
    message: 'Enter both credentials to replace them.',
  },
)
