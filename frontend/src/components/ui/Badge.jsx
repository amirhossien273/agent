import { cn } from '@/utils/cn'

export function Badge({ className, ...props }) {
  return <span className={cn('badge', className)} {...props} />
}
