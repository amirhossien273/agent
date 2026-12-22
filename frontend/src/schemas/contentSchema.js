import { z } from 'zod'
import { contentTypes } from '@/constants/contentTypes'

export const contentSchema = z.object({
  website_id: z.uuid(),
  content_type: z.enum(contentTypes.map(([key]) => key)),
  topic: z.string().trim().min(1).max(500),
  title: z.string().max(250),
  primary_keyword: z.string().max(120),
  secondary_keywords: z.string().max(2400),
  audience: z.string().max(1000),
  language: z.enum(['', 'en', 'fa']),
  tone: z.string().max(120),
  word_count: z.number().int().min(100).max(3500),
  headings: z.string().max(4000),
  instructions: z.string().max(4000),
  faq: z.boolean(),
  internal_links: z.boolean(),
  seo: z.boolean(),
  generate_image: z.boolean(),
  mode: z.enum(['review', 'automatic']),
  destination: z.enum(['local', 'posts', 'pages']),
  status: z.enum(['', 'draft', 'pending', 'private', 'publish']),
})
export const contentEditSchema = z.object({
  title: z.string().trim().min(1).max(250),
  slug: z.string().max(220),
  excerpt: z.string().max(2000),
  html: z.string().min(1).max(100000),
  seo_title: z.string().max(250),
  meta_description: z.string().max(1000),
})
