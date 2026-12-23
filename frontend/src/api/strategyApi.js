import { baseApi } from './baseApi'
import { idempotent } from './endpoints'

export const strategyApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getStrategies: builder.query({
      query: (params) => ({ url: '/strategies', params }),
      providesTags: ['Strategy'],
    }),
    getStrategy: builder.query({
      query: (id) => '/strategies/' + encodeURIComponent(id),
      providesTags: ['Strategy'],
    }),
    startStrategy: builder.mutation({
      query: ({ site, body, key }) => ({
        url: '/strategies',
        params: { website_id: site },
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: ['Strategy', 'Task', 'Agent'],
    }),
    approveStrategy: builder.mutation({
      query: ({ id, itemIds }) => ({
        url: '/strategies/' + encodeURIComponent(id) + '/approve',
        method: 'POST',
        body: { item_ids: itemIds },
      }),
      invalidatesTags: ['Strategy', 'Task', 'Agent'],
    }),
  }),
})

export const {
  useGetStrategiesQuery,
  useGetStrategyQuery,
  useStartStrategyMutation,
  useApproveStrategyMutation,
} = strategyApi
