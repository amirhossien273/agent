export function MaterialSymbol({ name, size = 24, className = '' }) {
  return (
    <span
      className={`material-symbol ${className}`.trim()}
      style={{ fontSize: size }}
      aria-hidden="true"
    >
      {name}
    </span>
  )
}
