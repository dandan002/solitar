import { useEffect, useState } from 'react'
import './App.css'
import { fetchHealth } from './api/health'

function App() {
  const [status, setStatus] = useState<string>('Connecting…')

  useEffect(() => {
    fetchHealth()
      .then((data) => setStatus(`Backend: ${data.status}`))
      .catch(() => setStatus('Backend: unreachable'))
  }, [])

  return (
    <div className="app">
      <h1>Solitar</h1>
      <p data-testid="status">{status}</p>
      <button type="button" className="ptt-button" disabled>
        Push to talk
      </button>
    </div>
  )
}

export default App
