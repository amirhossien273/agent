'use client'

import { useEffect } from 'react'
import { refreshAccessToken } from '@/api/baseQuery'
import { useGetMeQuery } from '@/api/userApi'
import { useAppDispatch, useAppSelector, useAppStore } from '@/redux/hooks'
import { workspaceActivated } from '@/redux/slices/workspaceSlice'
import { storageService } from '@/services/storageService'

export function AuthProvider({ children }) {
  const store = useAppStore()
  const dispatch = useAppDispatch()
  const status = useAppSelector((state) => state.auth.status)
  const workspaceId = useAppSelector((state) => state.workspace.id)
  const profile = useGetMeQuery(undefined, { skip: status !== 'authenticated' })

  useEffect(() => {
    if (store.getState().auth.status === 'restoring') void refreshAccessToken(store)
  }, [store])

  useEffect(() => {
    if (!profile.data || profile.isFetching) return
    const { workspaces } = profile.data
    if (workspaces.some((item) => item.id === workspaceId)) return
    const saved = storageService.read('workspace')
    const next = workspaces.find((item) => item.id === saved)?.id || workspaces[0]?.id || null
    if (workspaceId !== next) dispatch(workspaceActivated(next))
  }, [dispatch, workspaceId, profile.data, profile.isFetching])

  return children
}
