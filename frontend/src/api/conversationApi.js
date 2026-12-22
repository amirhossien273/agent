import { baseApi } from './baseApi'
import { endpoints, idempotent } from './endpoints'

export const conversationApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getConversations: builder.query({
      query: (params) => ({ url: endpoints.conversations, params }),
      providesTags: ['Conversation'],
    }),
    getConversation: builder.query({
      query: endpoints.conversation,
      providesTags: (_data, _error, id) => [{ type: 'Conversation', id }],
    }),
    createConversation: builder.mutation({
      query: (body) => ({ url: endpoints.conversations, method: 'POST', body }),
      invalidatesTags: ['Conversation'],
    }),
    sendMessage: builder.mutation({
      query: ({ id, body, key }) => ({
        url: endpoints.conversation(id) + '/messages',
        method: 'POST',
        body,
        ...idempotent(key),
      }),
      invalidatesTags: (_data, _error, { id }) => [
        { type: 'Conversation', id },
        'Task',
        'Overview',
        'Activity',
      ],
    }),
  }),
})

export const { useGetConversationsQuery, useGetConversationQuery } = conversationApi
