/** @jest-environment node */

import { makeStore } from '@/redux/store'
import { baseApi } from '@/api/baseApi'
import { workflowApi } from '@/api/workflowApi'
import { strategyApi } from '@/api/strategyApi'
import { sessionReceived } from '@/redux/slices/authSlice'
import { workspaceActivated } from '@/redux/slices/workspaceSlice'

jest.mock('@/config/apiConfig', () => ({
  apiConfig: { baseUrl: 'https://test.example/api/v1', timeout: 5000 },
}))

test('workflow hooks share the registered Redux API and normalize unavailable connections', async () => {
  const store = makeStore()
  store.dispatch(sessionReceived('test-token'))
  store.dispatch(workspaceActivated('workspace-1'))
  const previous = global.fetch
  try {
    expect(workflowApi).toBe(baseApi)
    expect(strategyApi).toBe(baseApi)
    expect(store.getState()[baseApi.reducerPath]).toBeDefined()
    global.fetch = jest.fn(async () => Response.json({ items: [], total: 0 }))
    await expect(
      store
        .dispatch(
          workflowApi.endpoints.getWorkflows.initiate(
            { website_id: 'site-1' },
            { subscribe: false },
          ),
        )
        .unwrap(),
    ).resolves.toEqual({ items: [], total: 0 })
    global.fetch = jest.fn(async () =>
      Response.json(
        { error: { code: 'wordpress_connection', message: 'Connection refused' } },
        { status: 502 },
      ),
    )
    await expect(
      store
        .dispatch(
          workflowApi.endpoints.getWorkflowRuns.initiate(
            { id: 'workflow-1' },
            { subscribe: false },
          ),
        )
        .unwrap(),
    ).rejects.toMatchObject({
      status: 502,
      code: 'wordpress_connection',
      message: 'Connection refused',
    })
    expect(
      workflowApi.endpoints.getWorkflowRuns.select({ id: 'workflow-1' })(store.getState()).isError,
    ).toBe(true)
  } finally {
    store.dispatch(baseApi.util.resetApiState())
    global.fetch = previous
  }
})
