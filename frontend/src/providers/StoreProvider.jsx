'use client'

import { useState } from 'react'
import { Provider } from 'react-redux'
import { makeStore } from '@/redux/store'

export function StoreProvider({ preferences, children }) {
  const [store] = useState(() => makeStore(preferences))
  return <Provider store={store}>{children}</Provider>
}
