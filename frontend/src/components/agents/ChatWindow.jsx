'use client'

import { useEffect, useRef } from 'react'
import { useTranslations } from 'next-intl'
import { LayeredIcon } from '@/components/ui/LayeredIcon'
import { ChatMessage } from './ChatMessage'
import { PromptSuggestions } from './PromptSuggestions'

export function ChatWindow({ messages, onSuggestion, onEdit, onRegenerate }) {
  const t = useTranslations('product')
  const log = useRef(null)
  const lastUser = messages.findLast((message) => message.role === 'user')
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages.length])

  return (
    <div
      ref={log}
      className="chat-log"
      role="log"
      aria-label={t('conversation')}
      aria-live="polite"
    >
      {messages.length ? (
        messages.map((message) => (
          <ChatMessage
            key={message.id}
            message={message}
            onEdit={onEdit}
            onRegenerate={message.id === lastUser?.id ? onRegenerate : undefined}
          />
        ))
      ) : (
        <section className="chat-welcome">
          <LayeredIcon name="auto_awesome" className="chat-welcome-icon" tone="violet" />
          <h2>{t('assistantWelcome')}</h2>
          <p className="muted">{t('assistantWelcomeDescription')}</p>
          <PromptSuggestions onSelect={onSuggestion} />
        </section>
      )}
    </div>
  )
}
