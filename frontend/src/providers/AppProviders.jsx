'use client'

import { StoreProvider } from './StoreProvider'
import { ThemeProvider } from './ThemeProvider'
import { AuthProvider } from './AuthProvider'
import { Notifications } from '@/components/common/Notifications'

export function AppProviders({ preferences, children }) {
  return (
    <StoreProvider preferences={preferences}>
      <ThemeProvider>
        <AuthProvider>
          {children}
          <Notifications />
        </AuthProvider>
      </ThemeProvider>
    </StoreProvider>
  )
}
