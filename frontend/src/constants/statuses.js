export const taskStatuses = [
  'pending',
  'planning',
  'running',
  'waiting_for_approval',
  'waiting_for_selection',
  'scheduled',
  'retrying',
  'completed',
  'failed',
  'cancelled',
]
export const terminalTaskStatuses = new Set(['completed', 'failed', 'cancelled'])
