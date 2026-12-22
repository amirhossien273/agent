import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const aiModelApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getAiModels: builder.query({
      query: () => endpoints.aiModels,
      providesTags: ['AiModel'],
    }),
    createAiModel: builder.mutation({
      query: (body) => ({ url: endpoints.aiModels, method: 'POST', body }),
      invalidatesTags: ['AiModel', 'Activity'],
    }),
    updateAiModel: builder.mutation({
      query: ({ id, body }) => ({ url: endpoints.aiModel(id), method: 'PATCH', body }),
      invalidatesTags: ['AiModel', 'Activity'],
    }),
    testAiModel: builder.mutation({
      query: (id) => ({ url: endpoints.aiModel(id) + '/test', method: 'POST' }),
      invalidatesTags: ['Usage', 'Activity'],
    }),
  }),
})

export const { useGetAiModelsQuery } = aiModelApi
