export const commaList = (value) =>
  String(value || '')
    .split(',')
    .map((part) => part.trim())
    .filter(Boolean)
export const requestKey = () => crypto.randomUUID()
