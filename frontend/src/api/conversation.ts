import type { CreateTurnResponse } from '../types/events'

export async function createTurn(
  audioBlob: Blob,
  sessionId: string,
): Promise<CreateTurnResponse> {
  const formData = new FormData()
  formData.append('audio', audioBlob, 'audio.webm')
  formData.append('sessionId', sessionId)

  const response = await fetch('/api/conversation/turn', {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    throw new Error(`Failed to create turn: ${response.status}`)
  }

  return response.json()
}

export function streamTurnEvents(
  turnId: string,
  sessionId: string,
  onEvent: (eventType: string, data: Record<string, unknown>) => void,
  onDone?: () => void,
  onError?: (error: Event) => void,
): EventSource {
  const eventSource = new EventSource(
    `/api/conversation/turn/${turnId}/events?sessionId=${encodeURIComponent(sessionId)}`,
  )

  const eventTypes = [
    'status',
    'transcript',
    'token',
    'thinking',
    'final',
    'error',
  ]

  for (const type of eventTypes) {
    eventSource.addEventListener(type, (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      onEvent(type, data)
      if (type === 'final') {
        eventSource.close()
        onDone?.()
      } else if (type === 'error') {
        eventSource.close()
      }
    })
  }

  eventSource.onerror = (e: Event) => {
    eventSource.close()
    onError?.(e)
  }

  return eventSource
}
