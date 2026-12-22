'use client'
import { useCopy } from '@/i18n/useCopy'

import { Button } from '@/components/ui/Button'
import { exportJson } from '@/services/exportService'

export function TaskLogs({ task, steps }) {
  const copy = useCopy()

  if (!steps.length) return null
  return (
    <Button variant="secondary" onClick={() => exportJson(`task-${task.id}.json`, { task, steps })}>
      {copy('export_execution_report')}
    </Button>
  )
}
