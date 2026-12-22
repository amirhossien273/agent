import { useGetWebsiteQuery, useGetWebsitesQuery } from '@/api/websiteApi'
import { useAppSelector } from '@/redux/hooks'
import { selectWebsiteId } from '@/redux/selectors/websiteSelectors'

export function useWebsiteContext() {
  const selectedId = useAppSelector(selectWebsiteId)
  const { currentData, isError } = useGetWebsitesQuery({ limit: 100 })
  const sites = currentData?.items || []
  const selected = sites.find((site) => site.id === selectedId)
  const needsDetail = Boolean(selectedId && !selected && (currentData || isError))
  const { currentData: selectedDetail, isFetching: checkingSelection } = useGetWebsiteQuery(
    selectedId,
    { skip: !needsDetail },
  )
  const activeSites = sites.filter((site) => site.active)
  const current = selected || selectedDetail

  if (needsDetail && selectedDetail?.active) activeSites.unshift(selectedDetail)

  return {
    activeSites,
    activeSite: current?.active ? current : checkingSelection ? undefined : activeSites[0],
  }
}
