import { createSlice } from '@reduxjs/toolkit'

// Profile records are owned by userApi. This slice holds only profile-screen UI state.
const user = createSlice({
  name: 'user',
  initialState: { editingPassword: false },
  reducers: {
    passwordEditorSet(state, action) {
      state.editingPassword = action.payload
    },
  },
})
export const { passwordEditorSet } = user.actions
export default user.reducer
