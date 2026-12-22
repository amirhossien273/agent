'use client'
import { useCopy } from '@/i18n/useCopy'

import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { usePermissions } from '@/hooks/usePermissions'
import { terminalTaskStatuses } from '@/constants/statuses'

export function ApprovalPanel({ task, steps, busy, onTransition, approveDisabled }) {
  const copy = useCopy()

  const { can } = usePermissions()
  const [confirmation, setConfirmation] = useState(null)
  const approve = confirmation === 'approve'
  return (
    <>
      {task.state === 'waiting_for_approval' && can('reviewTasks') && (
        <>
          <Button disabled={busy || approveDisabled} onClick={() => setConfirmation('approve')}>
            {copy('approve_operations')}
          </Button>
          <Button variant="danger" disabled={busy} onClick={() => setConfirmation('reject')}>
            {copy('reject')}
          </Button>
        </>
      )}
      {!terminalTaskStatuses.has(task.state) && can('editContent') && (
        <Button
          variant="secondary"
          disabled={task.cancel_requested || busy}
          onClick={() => onTransition('cancel')}
        >
          {task.cancel_requested ? copy('cancellation_requested') : copy('cancel_task')}
        </Button>
      )}
      {task.state === 'failed' &&
        can('reviewTasks') &&
        steps &&
        !steps.some((item) => ['calling', 'manual_review'].includes(item.state)) && (
          <Button variant="secondary" disabled={busy} onClick={() => onTransition('retry')}>
            {copy('retry')}
          </Button>
        )}
      <ConfirmDialog
        open={Boolean(confirmation)}
        onOpenChange={(open) => {
          if (!open) setConfirmation(null)
        }}
        title={approve ? copy('approve_operations') : copy('reject_operations')}
        description={
          approve
            ? copy('run_the_reviewed_operations_on_the_selected_wordpress_website')
            : copy('reject_the_proposed_operations_for_this_task')
        }
        confirm={approve ? copy('confirm_approval') : copy('confirm_rejection')}
        busy={busy}
        destructive={!approve}
        onConfirm={async () => {
          if (await onTransition(confirmation)) setConfirmation(null)
        }}
      />
    </>
  )
}
