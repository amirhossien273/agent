import { baseApi } from './baseApi'
import { endpoints, idempotent } from './endpoints'

export const mediaApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getMedia: builder.query({
      query: (params) => ({ url: endpoints.media, params }),
      providesTags: ['Media'],
    }),
    getMediaFile: builder.query({
      query: (id) => ({
        url: endpoints.asset(id) + '/file',
        responseHandler: async (response) =>
          response.ok ? URL.createObjectURL(await response.blob()) : response.json(),
      }),
      keepUnusedDataFor: 0,
      async onCacheEntryAdded(_id, { cacheDataLoaded, cacheEntryRemoved }) {
        try {
          const { data } = await cacheDataLoaded
          await cacheEntryRemoved
          URL.revokeObjectURL(data)
        } catch {
          /* An unused request may be removed before its file arrives. */
        }
      },
    }),
    uploadMedia: builder.mutation({
      query: (body) => ({ url: endpoints.media + '/upload', method: 'POST', body }),
      invalidatesTags: ['Media', 'Overview', 'Activity'],
    }),
    updateMedia: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.asset(id), method: 'PATCH', body }),
      invalidatesTags: ['Media'],
    }),
    generateMedia: builder.mutation({
      query: ({ body, key }) => ({
        url: endpoints.media + '/generate',
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: [{ type: 'Task', id: 'LIST' }, 'Overview', 'Activity'],
    }),
  }),
})

export const { useGetMediaQuery, useGetMediaFileQuery } = mediaApi
