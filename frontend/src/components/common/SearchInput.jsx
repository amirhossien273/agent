import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Input } from '@/components/ui/Input'

export function SearchInput({ label, value, onChange }) {
  return (
    <label className="app-search">
      <span className="sr-only">{label}</span>
      <span className="app-search-field">
        <MaterialSymbol name="search" size={22} />
        <Input
          type="search"
          placeholder={label}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      </span>
    </label>
  )
}
