'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { Ellipsis, Pencil, Trash2 } from 'lucide-react'
import { websiteApi } from '@/api/websiteApi'
import { Feedback } from '@/components/common'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { Button } from '@/components/ui/Button'
import { Dropdown, DropdownItem } from '@/components/ui/Dropdown'
import { routes } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'
import { useCopy } from '@/i18n/useCopy'
import { useAppDispatch } from '@/redux/hooks'
import { websiteRemoved } from '@/redux/slices/websiteSlice'

function RemoveWebsiteDialog({ site, onClose, onRemoved }) {
  const t = useTranslations('product')
  const action = useAction()
  const mutate = useMutationDispatcher()
  const dispatch = useAppDispatch()

  async function remove() {
    const removed = await action.run(
      () => mutate(websiteApi.endpoints.removeWebsite, site.id),
      t('websiteRemoved', { name: site.name }),
    )
    if (removed) {
      dispatch(websiteRemoved(site.id))
      onClose()
      onRemoved?.()
    }
  }

  return (
    <ConfirmDialog
      open
      onOpenChange={(open) => {
        if (!open && !action.busy) onClose()
      }}
      title={t('removeWebsite')}
      description={t('removeWebsiteDescription', { name: site.name })}
      confirm={t('removeWebsite')}
      busy={action.busy}
      destructive
      onConfirm={remove}
    >
      <Feedback action={action} />
    </ConfirmDialog>
  )
}

export function WebsiteActions({ site, onRemoved }) {
  const t = useTranslations('product')
  const copy = useCopy()
  const { can } = usePermissions()
  const [confirm, setConfirm] = useState(false)

  if (!can('manageSites')) return null
  const label = t('websiteActions', { name: site.name })

  return (
    <>
      <Dropdown
        label={
          <Button type="button" variant="icon" aria-label={label} title={label}>
            <Ellipsis size={19} aria-hidden />
          </Button>
        }
      >
        <DropdownItem asChild>
          <Link className="dropdown-item" href={routes.websites + '/' + site.id + '/edit'}>
            <Pencil size={15} className="me-2 inline" aria-hidden />
            {copy('edit_website')}
          </Link>
        </DropdownItem>
        <DropdownItem
          className="dropdown-item text-[var(--danger)]"
          onSelect={() => setConfirm(true)}
        >
          <Trash2 size={15} className="me-2 inline" aria-hidden />
          {t('removeWebsite')}
        </DropdownItem>
      </Dropdown>
      {confirm && (
        <RemoveWebsiteDialog site={site} onClose={() => setConfirm(false)} onRemoved={onRemoved} />
      )}
    </>
  )
}
