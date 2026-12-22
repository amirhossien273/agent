import { Inbox } from 'lucide-react'

export function EmptyState({ children }) {
  return (
    <div className="empty card">
      <Inbox size={25} />
      <p>{children}</p>
    </div>
  )
}
