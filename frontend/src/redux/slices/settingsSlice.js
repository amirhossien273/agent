import { createSlice } from '@reduxjs/toolkit'
import { defaultLocale } from '@/config/appConfig'

const settings = createSlice({
  name: 'settings',
  initialState: { locale: defaultLocale, theme: 'light' },
  reducers: {
    localeSet(state, action) {
      state.locale = action.payload === 'en' ? 'en' : 'fa'
    },
    themeSet(state, action) {
      state.theme = action.payload === 'dark' ? 'dark' : 'light'
    },
  },
})
export const { localeSet, themeSet } = settings.actions
export default settings.reducer
