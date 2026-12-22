'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { routes } from '@/constants/routes'
import { useAuth } from '@/hooks/useAuth'
import { ErrorState } from '@/components/common/ErrorState'
import { LoadingState } from '@/components/common/LoadingState'

export function AuthGuard({ children, guest = false }) {
  const router = useRouter()
  const { status, workspace, profile } = useAuth()
  const redirect = guest
    ? status === 'authenticated'
      ? routes.dashboard
      : null
    : status === 'anonymous'
      ? routes.login
      : null

  useEffect(() => {
    if (redirect) router.replace(redirect)
  }, [redirect, router])

  if (redirect || status === 'restoring') return <LoadingState />
  if (!guest && profile.isError) return <ErrorState error={profile.error} />
  if (!guest && !workspace) return <LoadingState />
  return children
}
