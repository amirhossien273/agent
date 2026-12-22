'use client'

import * as Menu from '@radix-ui/react-dropdown-menu'
import { cn } from '@/utils/cn'

export function Dropdown({ label, children, className, dir }) {
  return (
    <Menu.Root dir={dir}>
      <Menu.Trigger asChild>{label}</Menu.Trigger>
      <Menu.Portal>
        <Menu.Content align="end" sideOffset={6} className={cn('card dropdown-menu', className)}>
          {children}
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  )
}

export const DropdownItem = Menu.Item
export const DropdownRadioGroup = Menu.RadioGroup
export const DropdownRadioItem = Menu.RadioItem
