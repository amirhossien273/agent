import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { noticeAdded, noticeDismissed } from '@/redux/slices/uiSlice'

export function useNotifications() {
  const dispatch = useAppDispatch()
  return {
    items: useAppSelector((state) => state.ui.notices),
    notify: (message) => dispatch(noticeAdded({ message, id: crypto.randomUUID() })),
    dismiss: (id) => dispatch(noticeDismissed(id)),
  }
}
