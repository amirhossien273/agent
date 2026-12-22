import AiModelSettings from '@/components/settings/AiModelSettings'
import { PermissionGuard } from '@/guards/PermissionGuard'

export default function ModelsPage() {
  return <PermissionGuard permission="manageWorkspace"><AiModelSettings /></PermissionGuard>
}
