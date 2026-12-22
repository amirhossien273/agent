import { z } from 'zod'

export const workspaceSchema = z.object({ name: z.string().trim().min(1).max(120) })
export const memberSchema = z.object({
  email: z.email(),
  role: z.enum(['viewer', 'editor', 'manager']),
})
export const providerSchema = z.object({
  name: z.string().trim().min(1).max(160),
  model: z.string().trim().min(1).max(160),
  image_model: z.string().max(160),
  api_key: z.string().min(10).max(256).or(z.literal('')),
})
export const templateSchema = z.object({
  name: z.string().trim().min(1).max(160),
  body: z.string().min(1).max(8000),
})
export const policySchema = z.object({
  blocked_tools: z.string().max(4000),
  automatic_tools: z.array(z.string()).max(40),
  daily_ai_budget_usd: z
    .string()
    .refine(
      (value) => !value || (Number.isFinite(Number(value)) && Number(value) >= 0),
      'Enter a nonnegative amount.',
    ),
})
