import { createSlice } from '@reduxjs/toolkit'

const website = createSlice({
  name: 'website',
  initialState: { selectedId: '' },
  reducers: {
    websiteSelected(state, action) {
      state.selectedId = action.payload
    },
    websiteRemoved(state, action) {
      if (state.selectedId === action.payload) state.selectedId = ''
    },
  },
})
export const { websiteSelected, websiteRemoved } = website.actions
export default website.reducer
