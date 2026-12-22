'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { authApi } from '@/api/authApi'
import { Feedback, Header } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { routes } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useAuth } from '@/hooks/useAuth'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { passwordEditorSet } from '@/redux/slices/userSlice'
import { passwordSchema } from '@/schemas/authSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'

export default function ProfilePage() {
  const copy = useCopy()

  const { user, signOut, clearSession } = useAuth()
  const open = useAppSelector((state) => state.user.editingPassword)
  const dispatch = useAppDispatch()
  const mutation = useMutationDispatcher()
  const action = useAction()
  const form = useForm({ resolver: zodResolver(passwordSchema) })
  const { register, handleSubmit, control, reset } = form
  return (
    <>
      <Header title={copy('profile')} description={user.email}>
        <Link className="secondary" href={routes.settings}>
          {copy('workspace_settings')}
        </Link>
        <Button variant="secondary" disabled={action.busy} onClick={() => action.run(signOut)}>
          {copy('sign_out')}
        </Button>
      </Header>
      <div className="card form-width stack">
        <h2>{user.name}</h2>
        {open ? (
          <form
            onSubmit={handleSubmit(async (values) => {
              if (
                await action.run(
                  () => mutation(authApi.endpoints.changePassword, values),
                  null,
                  (error) => applyApiFieldErrors(error, form),
                )
              )
                clearSession()
            })}
          >
            <label>
              {copy('current_password')}
              <input
                type="password"
                required
                autoComplete="current-password"
                {...register('current_password')}
              />
            </label>
            <label>
              {copy('new_password')}
              <input
                type="password"
                required
                minLength={12}
                autoComplete="new-password"
                {...register('new_password')}
              />
            </label>
            <FormIssues control={control} />
            <div className="actions">
              <Button disabled={action.busy}>{copy('change_password')}</Button>
              <Button
                type="button"
                variant="secondary"
                onClick={() => {
                  reset()
                  dispatch(passwordEditorSet(false))
                }}
              >
                {copy('cancel')}
              </Button>
            </div>
          </form>
        ) : (
          <div>
            <Button variant="secondary" onClick={() => dispatch(passwordEditorSet(true))}>
              {copy('change_password')}
            </Button>
          </div>
        )}
        <Feedback action={action} />
      </div>
    </>
  )
}
