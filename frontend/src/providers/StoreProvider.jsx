'use client'
// @refresh reset

import { useState } from 'react'
import { Provider } from 'react-redux'
import { baseApi } from '@/api/apiRegistry'
import { makeStore } from '@/redux/store'

export function StoreProvider({ preferences, children }) {
  // Fast Refresh can replace the API module while preserving component state.
  // Never run hooks from a fresh API instance against an older store runtime.
  const [binding, setBinding] = useState(() => ({ api: baseApi, store: makeStore(preferences) }))
  if (binding.api !== baseApi) {
    const next = { api: baseApi, store: makeStore(preferences) }
    setBinding(next)
    return <Provider store={next.store}>{children}</Provider>
  }
  return <Provider store={binding.store}>{children}</Provider>
}
