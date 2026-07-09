import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders the title and status', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
    )
    render(<App />)
    expect(screen.getByText('Solitar')).toBeInTheDocument()
    expect(await screen.findByText('Backend: ok')).toBeInTheDocument()
  })
})
