import { apiConfig } from '@/config/apiConfig'
import { authHeaders, refreshAccessToken } from './baseQuery'
import { endpoints } from './endpoints'

export async function connectTaskEvents(id, api, signal, lastEventId) {
  function request() {
    const headers = authHeaders(api.getState())
    headers.set('Accept', 'text/event-stream')
    if (lastEventId) headers.set('Last-Event-ID', lastEventId)
    return fetch(apiConfig.baseUrl + endpoints.task(id) + '/events', {
      credentials: 'include',
      signal,
      headers,
    })
  }

  const original = api.getState()
  let response = await request()
  if (response.status === 401 && !signal.aborted) {
    await response.body?.cancel()
    const active = api.getState()
    const updated =
      active.auth.accessToken && active.auth.accessToken !== original.auth.accessToken
        ? active.auth.accessToken
        : await refreshAccessToken(api)
    if (
      updated &&
      !signal.aborted &&
      api.getState().workspace.generation === original.workspace.generation
    ) {
      response = await request()
    }
  }
  return response
}
