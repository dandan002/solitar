import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders the title and health status', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
    )
    render(<App />)
    expect(screen.getByText('Solitar')).toBeInTheDocument()
    expect(await screen.findByText('Backend: ok')).toBeInTheDocument()
  })

  it('renders a push-to-talk button', () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
    )
    render(<App />)
    expect(screen.getByText('Push to talk')).toBeInTheDocument()
  })

  it('shows conversation container', () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
    )
    render(<App />)
    expect(screen.getByTestId('conversation')).toBeInTheDocument()
  })
})
