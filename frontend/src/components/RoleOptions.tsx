import { useId } from 'react'
import { ROLES } from '../roles'
import type { Role } from '../types'

interface RoleOptionsProps {
  value: Role | null
  onChange(role: Role): void
}

export function RoleOptions({ value, onChange }: RoleOptionsProps) {
  const name = useId()

  return (
    <div className="role-options" role="radiogroup" aria-label="Роль">
      {ROLES.map((role) => (
        <label className="role-option" data-role={role.value} key={role.value}>
          <input
            className="visually-hidden"
            type="radio"
            name={name}
            value={role.value}
            checked={value === role.value}
            onChange={() => onChange(role.value)}
            required
          />
          <span className="role-option-title">{role.label}</span>
          <span className="role-option-text">{role.description}</span>
        </label>
      ))}
    </div>
  )
}
