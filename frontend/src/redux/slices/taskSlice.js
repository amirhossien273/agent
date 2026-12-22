import { createSlice } from '@reduxjs/toolkit'

const task = createSlice({
  name: 'task',
  initialState: { selectedId: null, statusFilter: '' },
  reducers: {
    taskSelected(state, action) {
      state.selectedId = action.payload
    },
    statusFiltered(state, action) {
      state.statusFilter = action.payload
    },
  },
})
export const { taskSelected, statusFiltered } = task.actions
export default task.reducer
