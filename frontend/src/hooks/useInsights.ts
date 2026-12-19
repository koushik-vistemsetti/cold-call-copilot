import { useCallback, useRef, useState } from 'react'
import { api, getToken, ApiError } from '../lib/api'
import type { Insight } from '../lib/types'

const API_URL = import.meta.env.VITE_API_URL ?? ''

/**
 * Streams an insight for a call via SSE, with abort of stale requests.
 * Falls back to a plain POST if the stream can't be read.
 */
export function useInsights(callId: string | null) {
  const [insight, setInsight] = useState<Insight | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const fetchOnce = useCallback(async () => {
    if (!callId) return
    abortRef.current?.abort()
    const ctrl = new AbortController()
    abortRef.current = ctrl
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`${API_URL}/api/v1/calls/${callId}/insights/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${getToken()}`,
        },
        body: '{}',
        signal: ctrl.signal,
      })
      if (!res.ok || !res.body) throw new ApiError(res.status, 'stream_failed', 'Stream failed')
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''
      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        const events = buf.split('\n\n')
        buf = events.pop() ?? ''
        for (const ev of events) {
          const dataLine = ev.split('\n').find((l) => l.startsWith('data:'))
          if (!dataLine) continue
          const data = JSON.parse(dataLine.slice(5).trim())
          if (ev.includes('event: insight')) setInsight(data as Insight)
          if (ev.includes('event: error')) setError(data.message ?? 'Insight failed')
        }
      }
    } catch (e) {
      if ((e as Error).name === 'AbortError') return
      // Fallback: non-streaming endpoint
      try {
        const fallback = await api.post<Insight>(`/calls/${callId}/insights`, {})
        setInsight(fallback)
      } catch (e2) {
        setError(e2 instanceof Error ? e2.message : 'Insight request failed')
      }
    } finally {
      if (!ctrl.signal.aborted) setLoading(false)
    }
  }, [callId])

  /** Debounced trigger — call after each transcript segment lands. */
  const requestInsight = useCallback((debounceMs = 1200) => {
    if (timerRef.current) clearTimeout(timerRef.current)
    timerRef.current = setTimeout(() => { void fetchOnce() }, debounceMs)
  }, [fetchOnce])

  const cancel = useCallback(() => {
    if (timerRef.current) clearTimeout(timerRef.current)
    abortRef.current?.abort()
  }, [])

  return { insight, loading, error, requestInsight, cancel, setInsight }
}
