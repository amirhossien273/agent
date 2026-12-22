import { createSlice } from '@reduxjs/toolkit'

const auth = createSlice({
  name: 'auth',
  initialState: { accessToken: null, status: 'restoring', generation: 0 },
  reducers: {
    sessionReceived(state, action) {
      state.accessToken = action.payload
      state.status = 'authenticated'
    },
    sessionCleared(state) {
      state.accessToken = null
      state.status = 'anonymous'
      state.generation++
    },
  },
})
export const { sessionReceived, sessionCleared } = auth.actions
export default auth.reducer
