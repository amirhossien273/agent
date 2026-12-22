'use client'

import { useGetMeQuery, userApi } from '@/api/userApi'
import { useLoginMutation, useLogoutMutation, useRegisterMutation } from '@/api/authApi'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { selectAuth, selectWorkspace, selectWorkspaceId } from '@/redux/selectors/authSelectors'
import { sessionCleared, sessionReceived } from '@/redux/slices/authSlice'
import { workspaceActivated } from '@/redux/slices/workspaceSlice'
import { storageService } from '@/services/storageService'

export function useAuth() {
  const dispatch = useAppDispatch()
  const { status } = useAppSelector(selectAuth)
  const workspaceId = useAppSelector(selectWorkspaceId)
  const workspace = useAppSelector(selectWorkspace)
  const profile = useGetMeQuery(undefined, { skip: status !== 'authenticated' })
  const [requestLogin] = useLoginMutation()
  const [requestRegistration] = useRegisterMutation()
  const [requestLogout] = useLogoutMutation()

  function activateWorkspace(id) {
    storageService.write('workspace', id)
    dispatch(workspaceActivated(id))
  }

  function clearSession() {
    storageService.write('workspace', null)
    dispatch(sessionCleared())
  }

  async function signIn(data, register) {
    const session = await (register ? requestRegistration(data) : requestLogin(data)).unwrap()
    dispatch(sessionReceived(session.access_token))
  }

  async function signOut() {
    await requestLogout().unwrap()
    clearSession()
  }

  async function refreshUser() {
    return dispatch(
      userApi.endpoints.getMe.initiate(undefined, { subscribe: false, forceRefetch: true }),
    ).unwrap()
  }

  return {
    status,
    user: profile.data,
    profile,
    workspace,
    workspaceId,
    signIn,
    signOut,
    clearSession,
    activateWorkspace,
    refreshUser,
  }
}
