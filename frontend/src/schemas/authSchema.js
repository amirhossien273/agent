import { z } from 'zod'

export const loginSchema = z.object({
  email: z.email(),
  password: z.string().min(1).max(128),
})
export const registrationSchema = loginSchema.extend({
  name: z.string().trim().min(1).max(120),
  password: z.string().min(12).max(128),
})
export const passwordSchema = z.object({
  current_password: loginSchema.shape.password,
  new_password: registrationSchema.shape.password,
})
