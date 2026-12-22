export function normalizeApiError(error) {
  if (['PARSING_ERROR', 'FETCH_ERROR', 'TIMEOUT_ERROR'].includes(error?.status)) {
    return {
      status: error.originalStatus ?? error.status,
      code: 'api_unavailable',
      message: 'The application could not get a response from the server. Try again.',
      details: [],
    }
  }
  const body = error?.data?.error
  return {
    status: error?.status ?? 'UNKNOWN',
    code: body?.code || error?.code || 'request_failed',
    message: body?.message || error?.message || error?.error || 'Request failed.',
    details: Array.isArray(body?.details) ? body.details : error?.details || [],
  }
}

export function errorText(error, unavailableMessage) {
  const normalized = normalizeApiError(error)
  if (normalized.code === 'api_unavailable') return unavailableMessage || normalized.message
  const fields = normalized.details.map((item) => item.location?.slice(1).join('.')).filter(Boolean)
  return fields.length ? `${normalized.message} ${fields.join(', ')}` : normalized.message
}

export function applyApiFieldErrors(error, form, fields = {}) {
  for (const detail of normalizeApiError(error).details) {
    const field = detail.location?.[0] === 'body' && detail.location.slice(1).join('.')
    if (
      field &&
      field
        .split('.')
        .every(
          (part) =>
            /^[a-zA-Z0-9_]+$/.test(part) &&
            !['__proto__', 'prototype', 'constructor'].includes(part),
        )
    ) {
      form.setError(Object.hasOwn(fields, field) ? fields[field] : field, {
        type: 'server',
        message: 'Check the submitted field.',
      })
    }
  }
}
