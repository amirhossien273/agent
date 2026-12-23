import { configureStore, createListenerMiddleware } from '@reduxjs/toolkit'
import { baseApi } from '@/api/apiRegistry'
import { storageService } from '@/services/storageService'
import { rootReducer } from './rootReducer'
import { sessionCleared } from './slices/authSlice'
import { workspaceActivated } from './slices/workspaceSlice'
import { localeSet, themeSet } from './slices/settingsSlice'

export function makeStore(preferences) {
  const listener = createListenerMiddleware()
  listener.startListening({
    predicate: (action, current, previous) =>
      sessionCleared.match(action) ||
      (workspaceActivated.match(action) &&
        previous.workspace.id &&
        previous.workspace.id !== current.workspace.id),
    effect: (action, { dispatch }) => {
      if (sessionCleared.match(action)) storageService.write('workspace', null)
      dispatch(baseApi.util.resetApiState())
    },
  })
  const store = configureStore({
    reducer: rootReducer,
    devTools: false,
    middleware: (getDefault) =>
      getDefault().prepend(listener.middleware).concat(baseApi.middleware),
  })
  if (preferences?.locale) store.dispatch(localeSet(preferences.locale))
  if (preferences?.theme) store.dispatch(themeSet(preferences.theme))
  return store
}
