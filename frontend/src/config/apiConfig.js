const configured = process.env.NEXT_PUBLIC_API_BASE_URL || '/api/v1'

export const apiConfig = {
  baseUrl: /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(?=[:/]|$)/i.test(configured)
    ? '/api/v1'
    : configured.replace(/\/$/, ''),
  timeout: 30_000,
}
