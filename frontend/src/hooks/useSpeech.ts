import { useCallback, useEffect, useRef, useState } from 'react'

export type SpeechStatus = 'idle' | 'listening' | 'unsupported' | 'denied' | 'error'

interface SpeechRecognitionResultLike {
  0: { transcript: string }
  isFinal: boolean
}
interface SpeechRecognitionEventLike {
  resultIndex: number
  results: ArrayLike<SpeechRecognitionResultLike>
}
interface SpeechRecognitionLike {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((e: SpeechRecognitionEventLike) => void) | null
  onerror: ((e: { error: string }) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
  abort: () => void
}
type SRConstructor = new () => SpeechRecognitionLike

function getSR(): SRConstructor | null {
  const w = window as unknown as Record<string, unknown>
  return (w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null) as SRConstructor | null
}

export function useSpeech(onFinal: (text: string) => void) {
  const [status, setStatus] = useState<SpeechStatus>('idle')
  const recRef = useRef<SpeechRecognitionLike | null>(null)
  const onFinalRef = useRef(onFinal)
  onFinalRef.current = onFinal

  const supported = getSR() !== null

  const start = useCallback(() => {
    const Ctor = getSR()
    if (!Ctor) {
      setStatus('unsupported')
      return
    }
    const rec = new Ctor()
    rec.lang = navigator.language || 'en-US'
    rec.continuous = true
    rec.interimResults = true
    rec.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i]
        if (r.isFinal) onFinalRef.current(r[0].transcript.trim())
      }
    }
    rec.onerror = (e) => {
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
        setStatus('denied')
      } else if (e.error !== 'no-speech' && e.error !== 'aborted') {
        setStatus('error')
      }
    }
    rec.onend = () => {
      // Auto-restart while we intend to be listening (continuous dictation)
      if (statusRef.current === 'listening') {
        try { rec.start() } catch { /* already started */ }
      }
    }
    recRef.current = rec
    try {
      rec.start()
      setStatus('listening')
    } catch {
      setStatus('error')
    }
  }, [])

  const statusRef = useRef(status)
  statusRef.current = status

  const stop = useCallback(() => {
    recRef.current?.stop()
    setStatus('idle')
  }, [])

  useEffect(() => () => recRef.current?.abort(), [])

  return { status, supported, start, stop }
}
