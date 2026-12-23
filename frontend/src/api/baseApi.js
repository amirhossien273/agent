import { createApi } from '@reduxjs/toolkit/query/react'
import { baseQuery } from './baseQuery'

export const baseApi = createApi({
  reducerPath: 'wordpressApi',
  baseQuery,
  tagTypes: [
    'User',
    'Workspace',
    'Website',
    'Brand',
    'Agent',
    'Tool',
    'Conversation',
    'Task',
    'Strategy',
    'Workflow',
    'Growth',
    'GrowthConnection',
    'GrowthImport',
    'TaskSteps',
    'Content',
    'ContentVersions',
    'Media',
    'Overview',
    'Activity',
    'Usage',
    'Template',
    'Provider',
    'AiModel',
  ],
  endpoints: () => ({}),
})
