import { baseApi } from './baseApi'
import { idempotent } from './endpoints'

export const workflowApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getWorkflows: builder.query({
      query: (params) => ({ url: '/workflows', params }),
      providesTags: ['Workflow'],
    }),
    getWorkflowRecommendations: builder.query({
      query: (site) => ({ url: '/workflows/recommendations', params: { website_id: site } }),
      providesTags: ['Workflow', 'Brand', 'Growth', 'Strategy', 'Task', 'Website'],
    }),
    activateWorkflowRecommendation: builder.mutation({
      query: ({ site, recommendationId, approvalPolicy, key }) => ({
        url: '/workflows/recommendations/activate',
        method: 'POST',
        params: { website_id: site },
        body: { recommendation_id: recommendationId, approval_policy: approvalPolicy || 'review' },
        ...idempotent(key),
      }),
      invalidatesTags: ['Workflow', 'Agent', 'Task'],
    }),
    getWorkflowRuns: builder.query({
      query: ({ id, ...params }) => ({
        url: '/workflows/' + encodeURIComponent(id) + '/runs',
        params,
      }),
      providesTags: ['Workflow'],
    }),
    createWorkflow: builder.mutation({
      query: ({ site, body, key }) => ({
        url: '/workflows',
        params: { website_id: site },
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: ['Workflow', 'Agent', 'Task'],
    }),
    patchWorkflow: builder.mutation({
      query: ({ id, active, approvalPolicy }) => ({
        url: '/workflows/' + encodeURIComponent(id),
        method: 'PATCH',
        body: {
          ...(active !== undefined ? { active } : {}),
          ...(approvalPolicy ? { approval_policy: approvalPolicy } : {}),
        },
      }),
      invalidatesTags: ['Workflow'],
    }),
    approveWorkflow: builder.mutation({
      query: ({ id, runId, itemIds }) => ({
        url:
          '/workflows/' +
          encodeURIComponent(id) +
          '/runs/' +
          encodeURIComponent(runId) +
          '/approve',
        method: 'POST',
        body: { item_ids: itemIds },
      }),
      invalidatesTags: ['Workflow', 'Strategy', 'Task'],
    }),
  }),
})

export const {
  useGetWorkflowsQuery,
  useGetWorkflowRecommendationsQuery,
  useActivateWorkflowRecommendationMutation,
  useGetWorkflowRunsQuery,
  useCreateWorkflowMutation,
  usePatchWorkflowMutation,
  useApproveWorkflowMutation,
} = workflowApi
