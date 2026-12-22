import { useCopy } from '@/i18n/useCopy'
import { SitePicker } from '@/components/common/SitePicker'
import { contentTypes } from '@/constants/contentTypes'

export function ContentSettings({ sites, register }) {
  const copy = useCopy()

  return (
    <>
      <label>
        {copy('website')}
        <SitePicker items={sites} {...register('website_id', { required: true })} />
      </label>
      <label>
        {copy('content_type')}
        <select {...register('content_type')}>
          {contentTypes.map(([key, name]) => (
            <option value={key} key={key}>
              {name}
            </option>
          ))}
        </select>
      </label>
    </>
  )
}
