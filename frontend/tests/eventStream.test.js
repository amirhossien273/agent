/** @jest-environment node */
import { followTaskEvents, readEventStream } from '@/services/eventStreamService'

function stream(chunks) {
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(new TextEncoder().encode(chunk))
      controller.close()
    },
  })
}

test('reads fragmented SSE frames with IDs and handles keepalives', async () => {
  const records = []
  for await (const event of readEventStream(
    stream(['id: 42\r\nda', 'ta: hello\r\n\r', '\n: keepalive\n\n']),
  ))
    records.push(event)
  expect(records).toEqual([{ id: '42', data: 'hello' }])
})

test('task snapshots are deduplicated and streaming stops on a terminal state', async () => {
  const onSnapshot = jest.fn()
  await followTaskEvents(
    async () =>
      new Response(
        stream([
          'data: {"state":"running"}\n\n',
          'data: {"state":"running"}\n\n',
          'data: {"state":"completed"}\n\n',
        ]),
      ),
    new AbortController().signal,
    onSnapshot,
  )
  expect(onSnapshot.mock.calls).toEqual([[{ state: 'running' }], [{ state: 'completed' }]])
})
