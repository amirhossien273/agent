import { createSlice } from '@reduxjs/toolkit'

const ui = createSlice({
  name: 'ui',
  initialState: { notices: [] },
  reducers: {
    noticeAdded(state, action) {
      state.notices = [...state.notices.slice(-2), action.payload]
    },
    noticeDismissed(state, action) {
      state.notices = state.notices.filter((item) => item.id !== action.payload)
    },
  },
})
export const { noticeAdded, noticeDismissed } = ui.actions
export default ui.reducer
