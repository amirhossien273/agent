'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useTranslations } from 'next-intl'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Feedback } from '@/components/common/Feedback'
import { routes } from '@/constants/routes'
import { useAuth } from '@/hooks/useAuth'
import { useAction } from '@/hooks/useAction'
import { loginSchema, registrationSchema } from '@/schemas/authSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { FormIssues } from './FormIssues'

export function LoginForm({ registration = false }) {
  const t = useTranslations('auth')
  const router = useRouter()
  const { signIn } = useAuth()
  const action = useAction()
  const form = useForm({ resolver: zodResolver(registration ? registrationSchema : loginSchema) })
  const { register, handleSubmit, control } = form
  const submit = handleSubmit(async (values) => {
    if (
      await action.run(
        () => signIn(values, registration),
        null,
        (error) => applyApiFieldErrors(error, form),
      )
    ) {
      router.replace(routes.dashboard)
    }
  })
  return (
    <form className="card auth-card" onSubmit={submit}>
      <h1>{t(registration ? 'register' : 'login')}</h1>
      <p className="muted">{t(registration ? 'registerIntro' : 'loginIntro')}</p>
      {registration && (
        <label>
          {t('name')}
          <Input autoComplete="name" required {...register('name')} />
        </label>
      )}
      <label>
        {t('email')}
        <Input dir="ltr" type="email" autoComplete="email" required {...register('email')} />
      </label>
      <label>
        {t('password')}
        <Input
          dir="ltr"
          type="password"
          autoComplete={registration ? 'new-password' : 'current-password'}
          minLength={registration ? 12 : 1}
          required
          {...register('password')}
        />
      </label>
      <FormIssues control={control} />
      <Feedback action={action} />
      <Button disabled={action.busy}>{t(registration ? 'create' : 'signIn')}</Button>
      <Link href={registration ? routes.login : routes.register}>
        {t(registration ? 'already' : 'noAccount')}
      </Link>
    </form>
  )
}
