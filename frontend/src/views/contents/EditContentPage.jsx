'use client'

import { useParams } from 'next/navigation'

import { State } from '@/components/common'

import { useGetContentQuery } from '@/api/contentApi'

import { WordPressPreview } from '@/components/contents/WordPressPreview'
import ContentEditor from '@/components/contents/ContentEditor'

export default function EditContentPage() {
  const { id } = useParams()
  const query = useGetContentQuery(id)
  return (
    <State query={query}>
      {(item) =>
        item.kind === 'wordpress_update' ? (
          <WordPressPreview contentId={id} />
        ) : (
          <ContentEditor item={item} key={id} />
        )
      }
    </State>
  )
}
