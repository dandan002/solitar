import { useCallback, useEffect, useRef, useState } from 'react'
import { createTurn, streamTurnEvents } from '../api/conversation'

export type TurnStatus =
  | 'idle'
  | 'recording'
  | 'uploading'
  | 'transcribing'
  | 'generating'
  | 'synthesizing'
  | 'done'
  | 'error'

export interface Message {
  role: 'user' | 'assistant'
  text: string
  streaming?: boolean
  thinking?: string
}

export function useConversation(sessionId: string) {
  const [status, setStatus] = useState<TurnStatus>('idle')
  const [messages, setMessages] = useState<Message[]>([])
  const [error, setError] = useState<string | null>(null)
  const eventSourceRef = useRef<EventSource | null>(null)

  useEffect(() => {
    return () => {
      eventSourceRef.current?.close()
      eventSourceRef.current = null
    }
  }, [])

  const submitTurn = useCallback(
    async (audioBlob: Blob) => {
      setError(null)
      setStatus('uploading')

      try {
        const { turnId } = await createTurn(audioBlob, sessionId)

        let assistantText = ''
        let thinkingText = ''

        eventSourceRef.current = streamTurnEvents(
          turnId,
          sessionId,
          (eventType, data) => {
            switch (eventType) {
              case 'status':
                setStatus(data.state as TurnStatus)
                break
              case 'transcript':
                setMessages((prev) => [
                  ...prev,
                  { role: 'user', text: data.text as string },
                ])
                break
              case 'thinking':
                thinkingText += data.text as string
                setMessages((prev) => {
                  const last = prev[prev.length - 1]
                  if (last && last.role === 'assistant' && last.streaming) {
                    return [
                      ...prev.slice(0, -1),
                      { ...last, thinking: thinkingText },
                    ]
                  }
                  return [
                    ...prev,
                    {
                      role: 'assistant',
                      text: '',
                      streaming: true,
                      thinking: thinkingText,
                    },
                  ]
                })
                break
              case 'token':
                assistantText += data.text as string
                setMessages((prev) => {
                  const last = prev[prev.length - 1]
                  if (last && last.role === 'assistant' && last.streaming) {
                    return [
                      ...prev.slice(0, -1),
                      { ...last, text: assistantText },
                    ]
                  }
                  return [
                    ...prev,
                    { role: 'assistant', text: assistantText, streaming: true },
                  ]
                })
                break
              case 'final':
                setMessages((prev) => {
                  const last = prev[prev.length - 1]
                  if (last && last.role === 'assistant') {
                    return [
                      ...prev.slice(0, -1),
                      { ...last, text: data.text as string, streaming: false },
                    ]
                  }
                  return [
                    ...prev,
                    {
                      role: 'assistant',
                      text: data.text as string,
                      streaming: false,
                    },
                  ]
                })
                setStatus('done')
                break
              case 'error':
                setError(data.message as string)
                setStatus('error')
                break
            }
          },
          () => {
            setStatus('done')
          },
          () => {
            setStatus('error')
            setError('Connection to server lost.')
          },
        )
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to submit turn.')
        setStatus('error')
      }
    },
    [sessionId],
  )

  const cancel = useCallback(() => {
    eventSourceRef.current?.close()
    eventSourceRef.current = null
    setStatus('idle')
  }, [])

  return { status, messages, error, submitTurn, cancel }
}
