import { useState } from 'react'
import { useGetWebsiteCollectionQuery } from '@/api/websiteApi'
import { useDebounce } from '@/hooks/useDebounce'
import { usePagination } from '@/hooks/usePagination'

export function useWebsiteCollectionSearch(id, collection) {
  const [search, setText] = useState('')
  const { page, setPage, resetPage } = usePagination()
  const query = useGetWebsiteCollectionQuery({ id, collection, page, search: useDebounce(search) })
  return {
    search,
    setPage,
    query,
    setSearch(value) {
      setText(value)
      resetPage()
    },
  }
}
