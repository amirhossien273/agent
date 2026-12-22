import { ErrorState } from './ErrorState'

export function Feedback({ action }) {
  return action.error ? <ErrorState error={action.error} /> : null
}
