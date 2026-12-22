'use client'

import { FileText, Globe2, Image, ListChecks } from 'lucide-react'
import { useTranslations } from 'next-intl'
import { routes } from '@/constants/routes'
import { StatsCard } from './StatsCard'

const metrics = [
  ['websites', Globe2],
  ['contents', FileText],
  ['tasks', ListChecks],
  ['media', Image],
]

export function WebsiteSummary({ counts }) {
  const t = useTranslations('dashboard')
  return (
    <div className="metrics">
      {metrics.map(([key, Icon]) => (
        <StatsCard key={key} label={t(key)} count={counts[key]} icon={Icon} href={routes[key]} />
      ))}
    </div>
  )
}
