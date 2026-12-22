'use client'

import Link from 'next/link'
import { ArrowUpRight } from 'lucide-react'
import { useLocale } from 'next-intl'
import { formatNumber } from '@/utils/formatNumber'

export function StatsCard({ label, count, icon: Icon, href }) {
  const locale = useLocale()
  return (
    <Link className="card metric" href={href}>
      <div className="metric-top">
        <span className="metric-icon">
          <Icon size={20} />
        </span>
        <ArrowUpRight size={17} />
      </div>
      <strong>{formatNumber(count, locale)}</strong>
      <span className="muted">{label}</span>
    </Link>
  )
}
