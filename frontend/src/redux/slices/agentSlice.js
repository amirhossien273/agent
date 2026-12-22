import { createSlice } from '@reduxjs/toolkit'

const agent = createSlice({
  name: 'agent',
  initialState: { selectedId: '' },
  reducers: {
    agentSelected(state, action) {
      state.selectedId = action.payload
    },
  },
})
export const { agentSelected } = agent.actions
export default agent.reducer
