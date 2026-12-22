import { z } from 'zod'

export const brandFields = [
  'brand_name',
  'company_description',
  'industry',
  'services',
  'products',
  'target_audience',
  'brand_tone',
  'preferred_terminology',
  'restricted_terminology',
  'primary_language',
  'brand_colors',
  'content_guidelines',
  'seo_guidelines',
  'competitor_information',
  'additional_instructions',
]

export const brandProfileSchema = z.object(
  Object.fromEntries(
    brandFields.map((field) => [
      field,
      field === 'primary_language' ? z.enum(['en', 'fa']) : z.string().max(4000),
    ]),
  ),
)
