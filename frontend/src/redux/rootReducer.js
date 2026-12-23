import { combineReducers } from '@reduxjs/toolkit'
import { baseApi } from '@/api/apiRegistry'
import auth, { sessionCleared } from './slices/authSlice'
import workspace, { workspaceActivated } from './slices/workspaceSlice'
import website from './slices/websiteSlice'
import agent from './slices/agentSlice'
import conversation from './slices/conversationSlice'
import task from './slices/taskSlice'
import user from './slices/userSlice'
import settings from './slices/settingsSlice'
import ui from './slices/uiSlice'

const reduce = combineReducers({
  auth,
  workspace,
  website,
  agent,
  conversation,
  task,
  user,
  settings,
  ui,
  [baseApi.reducerPath]: baseApi.reducer,
})

export function rootReducer(state, action) {
  if (state && sessionCleared.match(action)) {
    return reduce({ auth: state.auth, settings: state.settings }, action)
  }
  if (
    state?.workspace.id &&
    workspaceActivated.match(action) &&
    state.workspace.id !== action.payload
  ) {
    return reduce(
      { auth: state.auth, settings: state.settings, workspace: state.workspace },
      action,
    )
  }
  return reduce(state, action)
}
