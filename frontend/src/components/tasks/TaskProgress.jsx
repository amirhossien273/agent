import { useCopy } from '@/i18n/useCopy'
export function TaskProgress({ completed, total }) {
  const copy = useCopy()

  if (!total) return null
  return (
    <div className="progress-block">
      <progress max={total} value={completed || 0} aria-label={copy('execution_progress')} />
      <small>
        {completed || 0} of {total} steps
      </small>
    </div>
  )
}
