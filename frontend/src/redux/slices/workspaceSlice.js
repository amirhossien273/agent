import { createSlice } from '@reduxjs/toolkit'

const workspace = createSlice({
  name: 'workspace',
  initialState: { id: null, generation: 0 },
  reducers: {
    workspaceActivated(state, action) {
      if (state.id !== action.payload) {
        state.id = action.payload
        state.generation++
      }
    },
  },
})
export const { workspaceActivated } = workspace.actions
export default workspace.reducer
