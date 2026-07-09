import { useCallback, useRef, useState } from 'react'

type RecorderState = 'idle' | 'recording'

export function useRecorder() {
  const [state, setState] = useState<RecorderState>('idle')
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const stopRequestedRef = useRef(false)

  const startRecording = useCallback(async () => {
    stopRequestedRef.current = false
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })

    if (stopRequestedRef.current) {
      stream.getTracks().forEach((t) => t.stop())
      return
    }

    const recorder = new MediaRecorder(stream)
    chunksRef.current = []

    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) {
        chunksRef.current.push(e.data)
      }
    }

    recorder.start()
    mediaRecorderRef.current = recorder
    streamRef.current = stream
    setState('recording')
  }, [])

  const stopRecording = useCallback((): Promise<Blob> => {
    return new Promise((resolve) => {
      const recorder = mediaRecorderRef.current

      if (!recorder || recorder.state === 'inactive') {
        stopRequestedRef.current = true
        resolve(new Blob())
        return
      }

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, {
          type: recorder.mimeType || 'audio/webm',
        })
        streamRef.current?.getTracks().forEach((t) => t.stop())
        mediaRecorderRef.current = null
        streamRef.current = null
        setState('idle')
        resolve(blob)
      }

      recorder.stop()
    })
  }, [])

  return { state, startRecording, stopRecording }
}
