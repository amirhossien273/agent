export const storageService = {
  read(key) {
    try {
      return globalThis.localStorage?.getItem(key) ?? null
    } catch {
      return null
    }
  },
  write(key, value) {
    try {
      if (value) globalThis.localStorage?.setItem(key, value)
      else globalThis.localStorage?.removeItem(key)
    } catch {
      /* Preferences may be unavailable in private browsing. */
    }
  },
  preferenceCookie(name, value) {
    document.cookie = `${name}=${encodeURIComponent(value)}; Path=/; Max-Age=31536000; SameSite=Lax${location.protocol === 'https:' ? '; Secure' : ''}`
  },
}
