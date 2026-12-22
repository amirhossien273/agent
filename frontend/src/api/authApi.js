import { baseApi } from './baseApi'
import { refreshAccessToken } from './baseQuery'
import { endpoints } from './endpoints'

export const authApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    login: builder.mutation({
      query: (body) => ({ url: endpoints.auth + '/login', method: 'POST', body }),
      extraOptions: { public: true },
    }),
    register: builder.mutation({
      query: (body) => ({ url: endpoints.auth + '/register', method: 'POST', body }),
      extraOptions: { public: true },
    }),
    logout: builder.mutation({
      query: () => ({ url: endpoints.auth + '/logout', method: 'POST' }),
      extraOptions: { public: true },
    }),
    changePassword: builder.mutation({
      query: (body) => ({ url: endpoints.auth + '/change-password', method: 'POST', body }),
    }),
    refreshSession: builder.mutation({
      async queryFn(_arg, api) {
        return { data: Boolean(await refreshAccessToken(api)) }
      },
    }),
  }),
})

export const {
  useLoginMutation,
  useRegisterMutation,
  useLogoutMutation,
  useChangePasswordMutation,
} = authApi
