import { useEffect } from 'react'
import { useCopy } from '@/i18n/useCopy'

export function useUnsavedChanges(dirty) {
  const copy = useCopy()
  const message = copy('save_changes_before_leaving_this_page')
  useEffect(() => {
    if (!dirty) return
    const warn = (event) => {
      event.preventDefault()
      event.returnValue = true
    }
    const warnBeforeLink = (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
        return
      const link = event.target instanceof Element && event.target.closest('a[href]')
      if (!link || link.target || link.hasAttribute('download')) return
      const next = new URL(link.href)
      if (
        next.origin !== location.origin ||
        (next.pathname === location.pathname && next.search === location.search)
      )
        return
      if (!window.confirm(message)) {
        event.preventDefault()
        event.stopPropagation()
      }
    }
    window.addEventListener('beforeunload', warn)
    document.addEventListener('click', warnBeforeLink, true)
    return () => {
      window.removeEventListener('beforeunload', warn)
      document.removeEventListener('click', warnBeforeLink, true)
    }
  }, [dirty, message])
}
