import { baseApi } from './baseApi'
import { endpoints, idempotent } from './endpoints'

export const agentApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    executeAgent: builder.mutation({
      query: ({ body, key }) => ({
        url: endpoints.agents + '/execute',
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: ['Conversation', 'Task', 'Overview', 'Activity'],
    }),
    getAgents: builder.query({
      query: (params) => ({ url: endpoints.agents, params }),
      providesTags: ['Agent'],
    }),
    getAgent: builder.query({
      query: endpoints.agent,
      providesTags: (_data, _error, id) => [{ type: 'Agent', id }],
    }),
    getTools: builder.query({ query: () => endpoints.tools, providesTags: ['Tool'] }),
    createAgent: builder.mutation({
      query: (body) => ({ url: endpoints.agents, method: 'POST', body }),
      invalidatesTags: ['Agent', 'Activity'],
    }),
    updateAgent: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.agent(id), method: 'PATCH', body }),
      invalidatesTags: ['Agent', 'Activity'],
    }),
  }),
})

export const { useGetAgentsQuery, useGetAgentQuery, useGetToolsQuery } = agentApi
