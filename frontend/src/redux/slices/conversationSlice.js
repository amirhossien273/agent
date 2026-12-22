import { createSlice } from '@reduxjs/toolkit'

const conversation = createSlice({
  name: 'conversation',
  initialState: { activeId: null, draft: null, modelId: '' },
  reducers: {
    conversationOpened(state, action) {
      state.activeId = action.payload
    },
    modelSelected(state, action) {
      state.modelId = action.payload
    },
    draftPrepared(state, action) {
      state.draft = action.payload
    },
    draftConsumed(state) {
      state.draft = null
    },
  },
})
export const { conversationOpened, draftPrepared, draftConsumed, modelSelected } =
  conversation.actions
export default conversation.reducer
