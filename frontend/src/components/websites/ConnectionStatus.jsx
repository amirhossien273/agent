import { useCopy } from '@/i18n/useCopy'
import { StatusBadge } from '@/components/common/StatusBadge'

export function ConnectionStatus({ site }) {
  const copy = useCopy()

  return <StatusBadge>{site.active ? site.connection_status : copy('inactive')}</StatusBadge>
}
