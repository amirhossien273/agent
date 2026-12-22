'use client'

import { useFormState } from 'react-hook-form'

export function FormIssues({ control }) {
  const { errors } = useFormState({ control })
  const items = Object.entries(errors).filter(([, error]) => error?.message)
  if (!items.length) return null
  return (
    <ul className="error form-errors" role="alert">
      {items.map(([name, error]) => (
        <li key={name}>
          {name.replaceAll('_', ' ')} · {error.message}
        </li>
      ))}
    </ul>
  )
}
