import { useRef, useState } from 'react'
import { useNotifications } from './useNotifications'

export function useAction() {
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const active = useRef(false)
  const { notify } = useNotifications()

  async function run(action, success, onError) {
    if (active.current) return undefined
    active.current = true
    setBusy(true)
    setError(null)
    try {
      const result = await action()
      if (success) notify(success)
      return result ?? true
    } catch (issue) {
      setError(issue)
      onError?.(issue)
      return undefined
    } finally {
      active.current = false
      setBusy(false)
    }
  }

  return { error, busy, run }
}
