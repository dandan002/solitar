import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import type { Message } from './hooks/useConversation'
import App from './App'

vi.mock('./api/health', () => ({
  fetchHealth: () => Promise.resolve({ status: 'ok' }),
}))

vi.mock('./hooks/useRecorder', () => ({
  useRecorder: () => ({
    state: 'idle',
    startRecording: () => {},
    stopRecording: () => Promise.resolve(new Blob()),
  }),
}))

const { mockUseConversation } = vi.hoisted(() => ({
  mockUseConversation: vi.fn(),
}))

vi.mock('./hooks/useConversation', () => ({
  useConversation: mockUseConversation,
}))

describe('Thinking display', () => {
  it('renders thinking in a collapsible details element', () => {
    mockUseConversation.mockReturnValue({
      status: 'idle',
      messages: [
        {
          role: 'assistant',
          text: 'Hello world',
          streaming: false,
          thinking: 'Let me think about this.',
        },
      ] as Message[],
      error: null,
      submitTurn: () => {},
      cancel: () => {},
    })

    render(<App />)
    expect(screen.getByText('Thinking')).toBeInTheDocument()
    expect(screen.getByText('Let me think about this.')).toBeInTheDocument()
  })

  it('does not render thinking section for messages without thinking', () => {
    mockUseConversation.mockReturnValue({
      status: 'idle',
      messages: [{ role: 'user', text: 'Hi' }] as Message[],
      error: null,
      submitTurn: () => {},
      cancel: () => {},
    })

    render(<App />)
    expect(screen.queryByText('Thinking')).not.toBeInTheDocument()
  })
})
