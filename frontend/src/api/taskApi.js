import { baseApi } from './baseApi'
import { endpoints, idempotent } from './endpoints'

export const taskApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getTasks: builder.query({
      query: (params) => ({ url: endpoints.tasks, params }),
      providesTags: [{ type: 'Task', id: 'LIST' }],
    }),
    getTask: builder.query({
      query: endpoints.task,
      providesTags: (_data, _error, id) => [{ type: 'Task', id }],
    }),
    getTaskSteps: builder.query({
      query: (id) => endpoints.task(id) + '/steps',
      providesTags: (_data, _error, id) => [{ type: 'TaskSteps', id }],
    }),
    enqueueTask: builder.mutation({
      query: ({ body, key }) => ({
        url: endpoints.tasks,
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: [{ type: 'Task', id: 'LIST' }, 'Overview', 'Activity'],
    }),
    getSeoReports: builder.query({
      query: ({ id, ...params }) => ({ url: endpoints.task(id) + '/seo-reports', params }),
      providesTags: (_data, _error, { id }) => [{ type: 'Task', id }],
    }),
    seoHandoff: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.task(id) + '/seo-handoff', method: 'POST', body }),
      invalidatesTags: (_data, _error, { id }) => [
        { type: 'Task', id },
        { type: 'Task', id: 'LIST' },
        'Activity',
      ],
    }),
    selectWordPressTarget: builder.mutation({
      query: ({ id, remoteId }) => ({
        url: endpoints.task(id) + '/select-target',
        method: 'POST',
        body: { remote_id: remoteId },
      }),
      invalidatesTags: (_data, _error, { id }) => [
        { type: 'Task', id },
        { type: 'TaskSteps', id },
        { type: 'Task', id: 'LIST' },
      ],
    }),
    transitionTask: builder.mutation({
      query: ({ id, action }) => ({
        url: endpoints.task(id) + '/' + encodeURIComponent(action),
        method: 'POST',
      }),
      invalidatesTags: (_data, _error, { id }) => [
        { type: 'Task', id },
        { type: 'TaskSteps', id },
        { type: 'Task', id: 'LIST' },
        'Overview',
        'Activity',
        'Conversation',
      ],
    }),
  }),
})

export const { useGetTasksQuery, useGetTaskQuery, useGetTaskStepsQuery, useGetSeoReportsQuery } =
  taskApi
