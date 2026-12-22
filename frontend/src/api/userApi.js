import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const userApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getMe: builder.query({ query: () => endpoints.me, providesTags: ['User'] }),
  }),
})
export const { useGetMeQuery } = userApi
