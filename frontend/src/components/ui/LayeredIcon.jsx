import { MaterialSymbol } from './MaterialSymbol'

export function LayeredIcon({ name, tone, size = 22, className = '' }) {
  return (
    <span className={`layered-icon ${className}`.trim()} data-tone={tone} aria-hidden="true">
      <MaterialSymbol name={name} size={size} />
    </span>
  )
}
