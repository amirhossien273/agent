import { terminalTaskStatuses } from '@/constants/statuses'

function parseFrame(frame) {
  const lines = frame.split(/\r?\n/)
  const data = lines
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).replace(/^ /, ''))
    .join('\n')
  const id = lines
    .find((line) => line.startsWith('id:'))
    ?.slice(3)
    .replace(/^ /, '')
  return { data, id }
}

export async function* readEventStream(stream) {
  const reader = stream.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    for (;;) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const frames = buffer.split(/\r?\n\r?\n/)
      buffer = frames.pop()
      for (const raw of frames) {
        const frame = parseFrame(raw)
        if (frame.data || frame.id !== undefined) yield frame
      }
      if (done) return
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

function pause(ms, signal) {
  if (signal.aborted) return Promise.resolve()
  return new Promise((resolve) => {
    const finish = () => {
      clearTimeout(timer)
      signal.removeEventListener('abort', finish)
      resolve()
    }
    const timer = setTimeout(finish, ms)
    signal.addEventListener('abort', finish, { once: true })
  })
}

export async function followTaskEvents(connect, signal, onSnapshot) {
  let lastId
  let fingerprint
  let delay = 1000
  while (!signal.aborted) {
    try {
      const response = await connect(lastId)
      if (!response.ok || !response.body) {
        await response.body?.cancel()
        if ([401, 403, 404].includes(response.status)) return
      } else {
        for await (const event of readEventStream(response.body)) {
          if (signal.aborted) return
          if (event.id !== undefined) lastId = event.id
          if (!event.data || event.data === fingerprint) continue
          let snapshot
          try {
            snapshot = JSON.parse(event.data)
          } catch {
            continue
          }
          fingerprint = event.data
          delay = 1000
          onSnapshot(snapshot)
          if (terminalTaskStatuses.has(snapshot.state)) return
        }
      }
    } catch {
      if (signal.aborted) return
    }
    await pause(delay, signal)
    delay = Math.min(delay * 2, 15_000)
  }
}
