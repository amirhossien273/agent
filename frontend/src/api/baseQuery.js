import { fetchBaseQuery } from '@reduxjs/toolkit/query'
import { apiConfig } from '@/config/apiConfig'
import { sessionCleared, sessionReceived } from '@/redux/slices/authSlice'
import { normalizeApiError } from '@/utils/handleApiError'

export function authHeaders(state, headers = new Headers()) {
  if (state.auth.accessToken) headers.set('Authorization', 'Bearer ' + state.auth.accessToken)
  if (state.workspace.id) headers.set('X-Workspace-ID', state.workspace.id)
  return headers
}

const rawQuery = fetchBaseQuery({
  baseUrl: apiConfig.baseUrl,
  credentials: 'include',
  timeout: apiConfig.timeout,
  prepareHeaders: (headers, { getState }) => authHeaders(getState(), headers),
})
const activeRefresh = new WeakMap()

export function refreshAccessToken(api) {
  if (activeRefresh.has(api.dispatch)) return activeRefresh.get(api.dispatch)
  const generation = api.getState().auth.generation
  const rotate = async () => {
    const signal = new AbortController().signal
    const result = await rawQuery({ url: '/auth/refresh', method: 'POST' }, { ...api, signal }, {})
    if (api.getState().auth.generation !== generation) return null
    if (result.data?.access_token) {
      api.dispatch(sessionReceived(result.data.access_token))
      return result.data.access_token
    }
    api.dispatch(sessionCleared())
    return null
  }
  const promise = (
    globalThis.navigator?.locks
      ? globalThis.navigator.locks.request('wordpress-agent-session', rotate)
      : rotate()
  )
    .catch(() => {
      if (api.getState().auth.generation === generation) api.dispatch(sessionCleared())
      return null
    })
    .finally(() => activeRefresh.delete(api.dispatch))
  activeRefresh.set(api.dispatch, promise)
  return promise
}

export async function baseQuery(args, api, options) {
  const initial = api.getState()
  let result = await rawQuery(args, api, options)
  const concurrentChange = () =>
    api.getState().auth.generation !== initial.auth.generation ||
    api.getState().workspace.generation !== initial.workspace.generation
  if (concurrentChange())
    return {
      error: { status: 'STALE', code: 'scope_changed', message: 'The current workspace changed.' },
    }
  if (result.error?.status === 401 && !options?.public && initial.auth.status === 'authenticated') {
    const existing = api.getState().auth.accessToken
    const updated =
      existing && existing !== initial.auth.accessToken ? existing : await refreshAccessToken(api)
    if (updated && !api.signal.aborted && !concurrentChange()) {
      result = await rawQuery(args, api, options)
      if (result.error?.status === 401 && !concurrentChange()) api.dispatch(sessionCleared())
    }
  }
  if (concurrentChange() && !result.error) {
    return {
      error: { status: 'STALE', code: 'scope_changed', message: 'The current workspace changed.' },
    }
  }
  return result.error ? { ...result, error: normalizeApiError(result.error) } : result
}
