import { useTranslations } from 'next-intl'
import { LayeredIcon } from '@/components/ui/LayeredIcon'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { promptPresets } from '@/config/promptPresets'

export function PromptSuggestions({ onSelect, value }) {
  const t = useTranslations('product')
  return (
    <div className="quick-grid">
      {promptPresets.map(({ id, icon, tone }) => {
        const prompt = t('prompt_' + id)
        const selected = value === prompt
        return (
          <button
            type="button"
            key={id}
            className="prompt-card"
            data-tone={tone}
            aria-pressed={value === undefined ? undefined : selected}
            onClick={() => onSelect(prompt)}
          >
            <LayeredIcon name={icon} />
            <span className="prompt-card-label">{t('action_' + id)}</span>
            <MaterialSymbol
              name={selected ? 'check' : 'arrow_forward'}
              size={17}
              className={selected ? 'prompt-card-arrow' : 'prompt-card-arrow directional'}
            />
          </button>
        )
      })}
    </div>
  )
}
