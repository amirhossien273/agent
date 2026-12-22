import { baseApi } from './baseApi'
import { endpoints } from './endpoints'

export const workspaceApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    createWorkspace: builder.mutation({
      query: (body) => ({ url: endpoints.workspaces, method: 'POST', body }),
      invalidatesTags: ['User'],
    }),
    getMembers: builder.query({
      query: () => endpoints.workspaces + '/members',
      providesTags: ['Workspace'],
    }),
    setMember: builder.mutation({
      query: (body) => ({ url: endpoints.workspaces + '/members', method: 'PUT', body }),
      invalidatesTags: ['Workspace', 'User', 'Activity'],
    }),
    getPolicy: builder.query({
      query: () => endpoints.workspaces + '/policy',
      providesTags: ['Workspace'],
    }),
    setPolicy: builder.mutation({
      query: (body) => ({ url: endpoints.workspaces + '/policy', method: 'PUT', body }),
      invalidatesTags: ['Workspace', 'Activity'],
    }),
    getProviders: builder.query({ query: () => endpoints.providers, providesTags: ['Provider'] }),
    createProvider: builder.mutation({
      query: (body) => ({ url: endpoints.providers, method: 'POST', body }),
      invalidatesTags: ['Provider', 'Activity'],
    }),
    getTemplates: builder.query({
      query: (params) => ({ url: endpoints.templates, params }),
      providesTags: ['Template'],
    }),
    createTemplate: builder.mutation({
      query: (body) => ({ url: endpoints.templates, method: 'POST', body }),
      invalidatesTags: ['Template'],
    }),
  }),
})

export const { useGetMembersQuery, useGetPolicyQuery, useGetProvidersQuery, useGetTemplatesQuery } =
  workspaceApi
