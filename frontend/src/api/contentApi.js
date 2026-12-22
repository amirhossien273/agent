import { baseApi } from './baseApi'
import { endpoints, idempotent } from './endpoints'

const queueTags = [{ type: 'Task', id: 'LIST' }, 'Overview', 'Activity']

export const contentApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getContents: builder.query({
      query: (params) => ({ url: endpoints.contents, params }),
      providesTags: ['Content'],
    }),
    getContent: builder.query({
      query: endpoints.content,
      providesTags: (_data, _error, id) => [{ type: 'Content', id }],
    }),
    getContentVersions: builder.query({
      query: (id) => endpoints.content(id) + '/versions',
      providesTags: (_data, _error, id) => [{ type: 'ContentVersions', id }],
    }),
    generateContent: builder.mutation({
      query: ({ body, key }) => ({
        url: endpoints.contents + '/generate',
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: queueTags,
    }),
    updateContent: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.content(id), method: 'PATCH', body }),
      invalidatesTags: (_data, _error, { id }) => [
        'Content',
        { type: 'ContentVersions', id },
        'Activity',
      ],
    }),
    queueContentOperation: builder.mutation({
      query: ({ id, operation, body, key }) => ({
        url: endpoints.content(id) + '/' + encodeURIComponent(operation),
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: queueTags,
    }),
  }),
})

export const { useGetContentsQuery, useGetContentQuery, useGetContentVersionsQuery } = contentApi
