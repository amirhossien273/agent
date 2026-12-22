import { createSelector } from '@reduxjs/toolkit'
import { userApi } from '@/api/userApi'

export const selectAuth = (state) => state.auth
export const selectWorkspaceId = (state) => state.workspace.id
export const selectUser = createSelector(userApi.endpoints.getMe.select(), (result) => result.data)
export const selectWorkspace = createSelector([selectUser, selectWorkspaceId], (user, id) =>
  user?.workspaces.find((workspace) => workspace.id === id),
)
