'use client'

import { useEffect } from 'react'
import { connectTaskEvents } from '@/api/taskEventsApi'
import { taskApi } from '@/api/taskApi'
import { terminalTaskStatuses } from '@/constants/statuses'
import { useAppSelector, useAppStore } from '@/redux/hooks'
import { selectWorkspaceId } from '@/redux/selectors/authSelectors'
import { followTaskEvents } from '@/services/eventStreamService'

export function useTaskEvents(id, state) {
  const store = useAppStore()
  const workspaceId = useAppSelector(selectWorkspaceId)
  const enabled = !!(id && workspaceId) && !terminalTaskStatuses.has(state)
  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    void followTaskEvents(
      (lastId) => connectTaskEvents(id, store, controller.signal, lastId),
      controller.signal,
      (task) => {
        if (
          task.id !== id ||
          store.getState().workspace.id !== workspaceId ||
          controller.signal.aborted
        )
          return
        const current = taskApi.endpoints.getTask.select(id)(store.getState()).data
        if (
          current?.updated_at &&
          task.updated_at &&
          Date.parse(current.updated_at) > Date.parse(task.updated_at)
        )
          return
        store.dispatch(taskApi.util.upsertQueryData('getTask', id, task))
        const tags = [{ type: 'TaskSteps', id }, { type: 'Task', id: 'LIST' }, 'Overview']
        if (terminalTaskStatuses.has(task.state))
          tags.push('Conversation', 'Content', 'Media', 'Website', 'Usage', 'Activity')
        store.dispatch(taskApi.util.invalidateTags(tags))
      },
    )
    return () => controller.abort()
  }, [enabled, id, store, workspaceId])
}
