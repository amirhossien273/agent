'use client'

import { useTranslations } from 'next-intl'
import { Button } from '@/components/ui/Button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/Dialog'

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirm,
  busy,
  onConfirm,
  destructive,
  children,
}) {
  const t = useTranslations('common')
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogTitle asChild>
          <h2>{title}</h2>
        </DialogTitle>
        <DialogDescription className="muted">{description}</DialogDescription>
        {children}
        <div className="actions section-space">
          <DialogClose asChild>
            <Button type="button" variant="secondary" disabled={busy}>
              {t('cancel')}
            </Button>
          </DialogClose>
          <Button
            type="button"
            variant={destructive ? 'danger' : 'primary'}
            disabled={busy}
            onClick={onConfirm}
          >
            {confirm}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
