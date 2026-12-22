export function plainContent(html) {
  if (!html || typeof DOMParser === 'undefined') return ''
  const document = new DOMParser().parseFromString(html, 'text/html')
  for (const hidden of document.querySelectorAll('script, style, template')) hidden.remove()
  for (const block of document.querySelectorAll(
    'p, h1, h2, h3, h4, h5, h6, li, div, blockquote, br',
  ))
    block.after('\n')
  return (document.body.textContent || '').replace(/\n{3,}/g, '\n\n').trim()
}

export function changedParagraphs(before, after) {
  const split = (html) =>
    plainContent(html)
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
  const removed = split(before)
  const added = split(after)
  function unmatched(source, target) {
    const occurrences = new Map()
    for (const paragraph of target)
      occurrences.set(paragraph, (occurrences.get(paragraph) || 0) + 1)
    return source.filter((paragraph) => {
      const remaining = occurrences.get(paragraph) || 0
      if (remaining === 0) return true
      occurrences.set(paragraph, remaining - 1)
      return false
    })
  }
  return { removed: unmatched(removed, added), added: unmatched(added, removed) }
}
