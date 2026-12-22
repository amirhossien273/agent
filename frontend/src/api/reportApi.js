import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const reportApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getOverview: builder.query({
      query: () => endpoints.reports + '/overview',
      providesTags: ['Overview'],
    }),
    getActivity: builder.query({
      query: (params) => ({ url: endpoints.reports + '/activity-logs', params }),
      providesTags: ['Activity'],
    }),
    getUsage: builder.query({
      query: (params) => ({ url: endpoints.reports + '/ai-usage', params }),
      providesTags: ['Usage'],
    }),
  }),
})

export const { useGetOverviewQuery, useGetActivityQuery, useGetUsageQuery } = reportApi
