import { useAppSelector } from '@/redux/hooks'
import { selectWorkspace } from '@/redux/selectors/authSelectors'
import { permissions } from '@/constants/permissions'
import { roleRank } from '@/constants/roles'

export function usePermissions() {
  const role = useAppSelector(selectWorkspace)?.role
  return {
    role,
    can: (requirement) =>
      (roleRank[role] ?? -1) >= (roleRank[permissions[requirement] || requirement] ?? Infinity),
  }
}
