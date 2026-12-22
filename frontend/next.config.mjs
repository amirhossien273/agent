import createNextIntlPlugin from 'next-intl/plugin'

const withNextIntl = createNextIntlPlugin('./src/i18n/request.js')
const backendOrigin = process.env.WORDPRESS_API_ORIGIN || 'http://127.0.0.1:8000'

export default withNextIntl({
  poweredByHeader: false,
  async rewrites() {
    return [{ source: '/api/v1/:path*', destination: new URL('/api/v1/:path*', backendOrigin).href }]
  },
  async redirects() {
    return [
      { source: '/websites/new', destination: '/websites/create', permanent: true },
      { source: '/agent', destination: '/agents/chat', permanent: true },
    ]
  },
})
