import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const brandProfileApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getBrandProfile: builder.query({
      query: (id) => endpoints.website(id) + '/brand',
      providesTags: (_data, _error, id) => [{ type: 'Brand', id }],
    }),
    saveBrandProfile: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.website(id) + '/brand', method: 'PUT', body }),
      invalidatesTags: (_data, _error, { id }) => [{ type: 'Brand', id }, 'Activity'],
    }),
  }),
})

export const { useGetBrandProfileQuery, useSaveBrandProfileMutation } = brandProfileApi
