'use client'
import { useCopy } from '@/i18n/useCopy'

import { useState } from 'react'

import { Header, SitePicker, State } from '@/components/common'

import { useGetWebsitesQuery } from '@/api/websiteApi'
import { useGetBrandProfileQuery } from '@/api/brandProfileApi'
import BrandProfileForm from '@/components/forms/BrandProfileForm'

export default function BrandProfilesPage() {
  const copy = useCopy()

  const sites = useGetWebsitesQuery({ limit: 100 })
  const [id, setId] = useState('')
  const profile = useGetBrandProfileQuery(id, { skip: !id })
  return (
    <>
      <Header
        title={copy('brand_profiles')}
        description={copy('set_the_voice_terminology_and_factual_background_for_each_website')}
      />
      <div className="filters">
        <label>
          {copy('website')}
          <SitePicker
            items={sites.data?.items}
            value={id}
            onChange={(event) => setId(event.target.value)}
          />
        </label>
      </div>
      {id && (
        <State query={profile}>
          {(data) => <BrandProfileForm key={id} id={id} profile={data} />}
        </State>
      )}
    </>
  )
}
