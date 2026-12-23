import { z } from 'zod'

export const agentSchema = z.object({
  kind: z.enum(['content', 'seo', 'strategy', 'workflow', 'growth']).default('content'),
  name: z.string().trim().min(1).max(160),
  instructions: z.string().max(8000),
  allowed_tools: z.string().max(4000),
  enabled: z.boolean(),
})

export const chatSchema = z.object({
  website_id: z.string().optional(),
  agent_id: z.string().optional(),
  model_id: z.string().optional(),
  instruction: z.string().trim().min(1).max(8000),
  parameters: z
    .string()
    .max(20000)
    .optional()
    .refine((value) => {
      if (!value?.trim()) return true
      try {
        const parsed = JSON.parse(value)
        return parsed !== null && typeof parsed === 'object' && !Array.isArray(parsed)
      } catch {
        return false
      }
    }, 'Enter a JSON object.'),
})
