import { baseApi } from './baseApi'
import { idempotent } from './endpoints'

export const growthApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getGrowthImport: builder.query({
      query: (site) => ({ url: '/growth/imports/latest', params: { website_id: site } }),
      providesTags: ['GrowthImport'],
    }),
    uploadGrowthImport: builder.mutation({
      query: ({ site, body }) => ({
        url: '/growth/imports',
        method: 'POST',
        params: { website_id: site },
        body,
      }),
      invalidatesTags: ['GrowthImport'],
    }),
    getGrowthConnection: builder.query({
      query: (site) => ({ url: '/growth/connection', params: { website_id: site } }),
      providesTags: ['GrowthConnection'],
    }),
    saveGrowthConnection: builder.mutation({
      query: ({ site, body }) => ({
        url: '/growth/connection',
        method: 'PUT',
        params: { website_id: site },
        body,
      }),
      invalidatesTags: ['GrowthConnection'],
    }),
    disconnectGrowth: builder.mutation({
      query: (site) => ({
        url: '/growth/connection',
        method: 'DELETE',
        params: { website_id: site },
      }),
      invalidatesTags: ['GrowthConnection'],
    }),
    startGrowth: builder.mutation({
      query: ({ site, days, key, importId }) => ({
        url: '/growth/reports',
        method: 'POST',
        params: { website_id: site },
        body: { days, ...(importId ? { import_id: importId } : {}) },
        ...idempotent(key),
      }),
      invalidatesTags: ['Task', 'Agent'],
    }),
    getGrowthReports: builder.query({
      query: (params) => ({ url: '/growth/reports', params }),
      providesTags: ['Growth'],
    }),
  }),
})

export const {
  useGetGrowthImportQuery,
  useUploadGrowthImportMutation,
  useGetGrowthConnectionQuery,
  useSaveGrowthConnectionMutation,
  useDisconnectGrowthMutation,
  useStartGrowthMutation,
  useGetGrowthReportsQuery,
} = growthApi
