/** @jest-environment node */

import { makeStore } from '@/redux/store'
import { sessionReceived } from '@/redux/slices/authSlice'
import { workspaceActivated } from '@/redux/slices/workspaceSlice'
import { websiteApi } from '@/api/websiteApi'
import { userApi } from '@/api/userApi'
import { taskApi } from '@/api/taskApi'
import { authApi } from '@/api/authApi'
import { conversationApi } from '@/api/conversationApi'

jest.mock('@/config/apiConfig', () => ({
  apiConfig: { baseUrl: 'https://test.example/api/v1', timeout: 5000 },
}))

const viewer = { id: 'user', name: 'Tester', workspaces: [{ id: 'first', role: 'editor' }] }
const payload = (body, status = 200) => Response.json(body, { status })
const before = global.fetch
let store
function request(endpoint, arg) {
  return store.dispatch(endpoint.initiate(arg, { subscribe: false, track: false })).unwrap()
}

beforeEach(() => {
  store = makeStore()
  store.dispatch(sessionReceived('old-token'))
  store.dispatch(workspaceActivated('first'))
})
afterEach(() => {
  store.dispatch(websiteApi.util.resetApiState())
  global.fetch = before
})

test('login uses the backend contract and a bad login does not refresh', async () => {
  global.fetch = jest.fn(async (input) => {
    expect(new URL(input.url).pathname).toBe('/api/v1/auth/login')
    expect(await input.json()).toEqual({ email: 'tester@example.com', password: 'bad' })
    expect(input.credentials).toBe('include')
    return payload(
      { error: { code: 'invalid_credentials', message: 'Incorrect credentials' } },
      401,
    )
  })
  await expect(
    request(authApi.endpoints.login, { email: 'tester@example.com', password: 'bad' }),
  ).rejects.toMatchObject({ status: 401, code: 'invalid_credentials' })
  expect(global.fetch).toHaveBeenCalledTimes(1)
})

test('registration reports an unavailable API when the proxy returns plain text', async () => {
  global.fetch = jest.fn(async () => new Response('Internal Server Error', { status: 500 }))
  await expect(
    request(authApi.endpoints.register, {
      name: 'Tester',
      email: 'tester@example.com',
      password: 'example-password',
    }),
  ).rejects.toEqual({
    status: 500,
    code: 'api_unavailable',
    message: 'The application could not get a response from the server. Try again.',
    details: [],
  })
})

test('one refresh handles concurrent expiry and uses the rotated token for retries', async () => {
  let rotations = 0
  global.fetch = jest.fn(async (input) => {
    const path = new URL(input.url).pathname
    if (path.endsWith('/auth/refresh')) {
      rotations++
      await new Promise((resolve) => setTimeout(resolve, 10))
      return payload({ access_token: 'new-token' })
    }
    if (input.headers.get('Authorization') !== 'Bearer new-token') return payload({}, 401)
    expect(input.headers.get('X-Workspace-ID')).toBe('first')
    return path.endsWith('/auth/me') ? payload(viewer) : payload({ items: [] })
  })
  await Promise.all([
    request(userApi.endpoints.getMe),
    request(websiteApi.endpoints.getWebsites, {}),
  ])
  expect(rotations).toBe(1)
  expect(store.getState().auth.accessToken).toBe('new-token')
})

test('an expired refresh clears caches and scoped state', async () => {
  global.fetch = jest.fn(async () => payload({}, 401))
  await expect(request(userApi.endpoints.getMe)).rejects.toMatchObject({ name: 'AbortError' })
  expect(store.getState().auth.status).toBe('anonymous')
  expect(store.getState().workspace.id).toBeNull()
  expect(userApi.endpoints.getMe.select()(store.getState()).data).toBeUndefined()
})

test('switching workspaces discards the previous cache and ignores old in-flight responses', async () => {
  let completeFirst, firstRequest
  const started = new Promise((resolve) => {
    firstRequest = resolve
  })
  global.fetch = jest.fn((input) => {
    if (input.headers.get('X-Workspace-ID') === 'first') {
      firstRequest()
      return new Promise((resolve) => {
        completeFirst = resolve
      })
    }
    return Promise.resolve(payload({ items: [{ id: 'new-site' }] }))
  })
  const pending = request(websiteApi.endpoints.getWebsites, {})
  const stale = expect(pending).rejects.toMatchObject({ name: 'AbortError' })
  await started
  store.dispatch(workspaceActivated('second'))
  expect(websiteApi.endpoints.getWebsites.select({})(store.getState()).data).toBeUndefined()
  await expect(request(websiteApi.endpoints.getWebsites, {})).resolves.toEqual({
    items: [{ id: 'new-site' }],
  })
  completeFirst(payload({ items: [{ id: 'private-site' }] }))
  await stale
  expect(websiteApi.endpoints.getWebsites.select({})(store.getState()).data.items[0].id).toBe(
    'new-site',
  )
})

test('website connection, prompt dispatch, approval and cancellation use the existing endpoints', async () => {
  const calls = []
  global.fetch = jest.fn(async (input) => {
    calls.push({
      path: new URL(input.url).pathname,
      key: input.headers.get('Idempotency-Key'),
      body: input.headers.get('Content-Type') ? await input.json() : null,
    })
    return payload({ id: 'task' })
  })
  await request(websiteApi.endpoints.testConnection, 'site')
  await request(conversationApi.endpoints.sendMessage, {
    id: 'conv',
    key: 'idempotency-key',
    body: { instruction: 'Write a page', mode: 'review', parameters: {} },
  })
  await request(taskApi.endpoints.transitionTask, { id: 'task', action: 'approve' })
  await request(taskApi.endpoints.transitionTask, { id: 'task', action: 'cancel' })
  expect(calls.map((call) => call.path)).toEqual([
    '/api/v1/websites/site/test-connection',
    '/api/v1/conversations/conv/messages',
    '/api/v1/tasks/task/approve',
    '/api/v1/tasks/task/cancel',
  ])
  expect(calls[1].key).toBe('idempotency-key')
  expect(calls[1].body).toMatchObject({ instruction: 'Write a page', mode: 'review' })
})
