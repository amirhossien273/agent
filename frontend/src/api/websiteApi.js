import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const websiteApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getWebsites: builder.query({
      query: (params) => ({ url: endpoints.websites, params }),
      providesTags: ['Website'],
    }),
    getWebsite: builder.query({
      query: endpoints.website,
      providesTags: (_result, _error, id) => [{ type: 'Website', id }],
    }),
    getWebsiteCollection: builder.query({
      query: ({ id, collection, ...params }) => ({
        url: endpoints.website(id) + '/' + encodeURIComponent(collection),
        params,
      }),
      providesTags: (_result, _error, { id }) => [{ type: 'Website', id }],
    }),
    getSeoTargets: builder.query({
      query: ({ id, ...params }) => ({ url: endpoints.website(id) + '/seo-targets', params }),
      providesTags: (_result, _error, { id }) => [{ type: 'Website', id }],
    }),
    createWebsite: builder.mutation({
      query: (body) => ({ url: endpoints.websites, method: 'POST', body }),
      invalidatesTags: ['Website', 'Overview', 'Activity'],
    }),
    updateSeoCriteria: builder.mutation({
      query: ({ id, body }) => ({
        url: endpoints.website(id) + '/seo-criteria',
        method: 'PUT',
        body,
      }),
      invalidatesTags: ['Website', 'Activity'],
    }),
    updateWebsite: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.website(id), method: 'PATCH', body }),
      invalidatesTags: ['Website', 'Overview', 'Activity'],
    }),
    removeWebsite: builder.mutation({
      query: (id) => ({ url: endpoints.website(id), method: 'DELETE' }),
      invalidatesTags: ['Website', 'Overview', 'Activity'],
    }),
    testConnection: builder.mutation({
      query: (id) => ({ url: endpoints.website(id) + '/test-connection', method: 'POST' }),
      invalidatesTags: ['Website', 'Activity'],
    }),
  }),
})

export const {
  useGetWebsitesQuery,
  useGetWebsiteQuery,
  useGetWebsiteCollectionQuery,
  useGetSeoTargetsQuery,
} = websiteApi
