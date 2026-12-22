'use client'

import { useTranslations } from 'next-intl'
import { Copy, Pencil, RotateCcw } from 'lucide-react'
import { useAction } from '@/hooks/useAction'
import { useCopy } from '@/i18n/useCopy'
import { Feedback } from '@/components/common'

export function ChatMessage({ message, onEdit, onRegenerate }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const action = useAction()
  const fromUser = message.role === 'user'
  let body = message.body
  if (!fromUser && body.startsWith('{')) {
    try {
      const result = JSON.parse(body)
      if (result && typeof result === 'object') {
        body =
          result.text ||
          (result.title ? t('assistantPrepared', { title: result.title }) : t('assistantFinished'))
      }
    } catch {
      body = message.body
    }
  }
  return (
    <div className={'message message-' + message.role}>
      <div className="split">
        <strong className="small">{copy(fromUser ? 'you' : 'agent')}</strong>
        <div className="actions">
          {fromUser && onEdit && (
            <button
              type="button"
              className="icon"
              title={t('editPrompt')}
              aria-label={t('editPrompt')}
              onClick={() => onEdit(message.body)}
            >
              <Pencil size={15} aria-hidden />
            </button>
          )}
          {fromUser && onRegenerate && (
            <button
              type="button"
              className="icon"
              title={t('regenerate')}
              aria-label={t('regenerate')}
              onClick={() => onRegenerate(message.body)}
            >
              <RotateCcw size={15} aria-hidden />
            </button>
          )}
          {!fromUser && (
            <button
              type="button"
              className="icon"
              title={t('copyText')}
              aria-label={t('copyText')}
              onClick={() => action.run(() => navigator.clipboard.writeText(body), t('copied'))}
            >
              <Copy size={15} aria-hidden />
            </button>
          )}
        </div>
      </div>
      <p dir="auto" className="preserve">
        {body}
      </p>
      <Feedback action={action} />
    </div>
  )
}
