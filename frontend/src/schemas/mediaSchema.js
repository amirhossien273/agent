import { z } from 'zod'
export const metadataSchema = z.object({
  title: z.string().max(250),
  alt_text: z.string().max(250),
  caption: z.string().max(1000),
  description: z.string().max(2000),
})
export const generateImageSchema = z.object({
  website_id: z.uuid(),
  prompt: z.string().trim().min(1).max(4000),
  alt_text: z.string().max(250),
})
export const uploadImageSchema = z.object({
  file: z.custom(
    (file) =>
      typeof File !== 'undefined' &&
      file instanceof File &&
      file.size > 0 &&
      ['image/jpeg', 'image/png', 'image/webp'].includes(file.type),
    'Choose a JPEG, PNG, or WebP image.',
  ),
  website_id: z.uuid().or(z.literal('')),
})
