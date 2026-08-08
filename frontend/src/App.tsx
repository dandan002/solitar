import { useEffect, useRef, useState } from 'react'
import './App.css'
import { fetchHealth } from './api/health'
import { useConversation } from './hooks/useConversation'
import { useRecorder } from './hooks/useRecorder'
import type { TurnStatus } from './hooks/useConversation'

type MicError =
  | 'Microphone access denied. Please allow mic access and try again.'
  | 'Failed to start recording. Please try again.'

const STATUS_LABELS: Partial<Record<TurnStatus, string>> = {
  recording: 'Recording…',
  uploading: 'Uploading…',
  transcribing: 'Transcribing…',
  generating: 'Generating…',
  synthesizing: 'Synthesizing…',
  done: 'Done.',
  error: 'Error.',
}

function getOrCreateSessionId(): string {
  const existing = localStorage.getItem('sessionId')
  if (existing) return existing
  const id = crypto.randomUUID()
  localStorage.setItem('sessionId', id)
  return id
}

function App() {
  const [healthStatus, setHealthStatus] = useState('Connecting…')
  const [micError, setMicError] = useState<string | null>(null)
  const [sessionId] = useState(getOrCreateSessionId)
  const { state: recorderState, startRecording, stopRecording } = useRecorder()
  const { status, messages, error, submitTurn } = useConversation(sessionId)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  useEffect(() => {
    fetchHealth()
      .then((data) => setHealthStatus(`Backend: ${data.status}`))
      .catch(() => setHealthStatus('Backend: unreachable'))
  }, [])

  const handlePress = async () => {
    if (audioRef.current) {
      audioRef.current.pause()
    }
    setMicError(null)
    try {
      await startRecording()
    } catch (e) {
      const msg: MicError =
        e instanceof DOMException && e.name === 'NotAllowedError'
          ? 'Microphone access denied. Please allow mic access and try again.'
          : 'Failed to start recording. Please try again.'
      setMicError(msg)
    }
  }

  const handleRelease = async () => {
    const blob = await stopRecording()
    if (blob.size > 0) {
      await submitTurn(blob)
    }
  }

  const busy = status !== 'idle' && status !== 'done' && status !== 'error'
  const statusLabel = STATUS_LABELS[status] ?? ''

  return (
    <div className="app">
      <h1>Solitar</h1>
      <p data-testid="health-status">{healthStatus}</p>

      <button
        type="button"
        className={`ptt-button ${recorderState === 'recording' ? 'recording' : ''}`}
        disabled={busy}
        onMouseDown={handlePress}
        onMouseUp={handleRelease}
        onTouchStart={handlePress}
        onTouchEnd={handleRelease}
      >
        {recorderState === 'recording' ? 'Release to send' : 'Push to talk'}
      </button>

      {statusLabel && <p data-testid="turn-status">{statusLabel}</p>}
      {micError && <p className="error">{micError}</p>}
      {error && <p className="error">{error}</p>}

      <div className="conversation" data-testid="conversation">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            {msg.role === 'assistant' && msg.thinking && (
              <details
                className="thinking"
                open={msg.streaming}
                data-testid={`thinking-${i}`}
              >
                <summary>Thinking</summary>
                <span className="thinking-text">{msg.thinking}</span>
              </details>
            )}
            <span className="role">
              {msg.role === 'user' ? 'You' : 'Assistant'}
            </span>
            <span className="text">{msg.text}</span>
          </div>
        ))}
      </div>

      <audio ref={audioRef} />
    </div>
  )
}

export default App
