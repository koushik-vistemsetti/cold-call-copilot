import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../lib/api'
import { useSpeech } from '../hooks/useSpeech'
import { useInsights } from '../hooks/useInsights'
import { useToast } from '../components/Toast'
import { InsightCard } from '../components/InsightCard'
import { TranscriptPanel } from '../components/TranscriptPanel'
import type { Call, Page, Prospect, TranscriptSegment } from '../lib/types'

type Phase = 'setup' | 'live' | 'ended'

export function LiveCall() {
  const [params] = useSearchParams()
  const nav = useNavigate()
  const toast = useToast()

  const [prospects, setProspects] = useState<Prospect[]>([])
  const [prospectId, setProspectId] = useState(params.get('prospect') ?? '')
  const [phase, setPhase] = useState<Phase>('setup')
  const [call, setCall] = useState<Call | null>(null)
  const [segments, setSegments] = useState<TranscriptSegment[]>([])
  const [speaker, setSpeaker] = useState<'rep' | 'prospect'>('rep')
  const [manualText, setManualText] = useState('')
  const [seconds, setSeconds] = useState(0)
  const [ending, setEnding] = useState(false)

  const { insight, loading: insightLoading, error: insightError, requestInsight } =
    useInsights(call?.id ?? null)
  const speech = useSpeech(useCallback((text: string) => {
    void appendSegment(speaker, text)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speaker]))

  // Offline buffer for transcript segments when network drops mid-call
  const pendingRef = useRef<{ speaker: string; text: string }[]>([])
  const flushingRef = useRef(false)

  useEffect(() => {
    api.get<Page<Prospect>>('/prospects?page_size=100')
      .then((d) => setProspects(d.items))
      .catch((e) => toast('error', e.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (phase !== 'live') return
    const t = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [phase])

  // Flush buffered segments when back online
  useEffect(() => {
    const flush = async () => {
      if (flushingRef.current || !call || pendingRef.current.length === 0) return
      flushingRef.current = true
      const batch = pendingRef.current.splice(0)
      for (const seg of batch) {
        try {
          await api.post(`/calls/${call.id}/transcript`, seg)
        } catch {
          pendingRef.current.unshift(seg)
          break
        }
      }
      flushingRef.current = false
    }
    window.addEventListener('online', flush)
    const iv = setInterval(flush, 5000)
    return () => { window.removeEventListener('online', flush); clearInterval(iv) }
  }, [call])

  const startCall = async () => {
    if (!prospectId) {
      toast('error', 'Select a prospect first')
      return
    }
    try {
      const c = await api.post<Call>('/calls', { prospect_id: prospectId })
      setCall(c)
      setPhase('live')
      setSeconds(0)
      setSegments([])
    } catch (e) {
      toast('error', e instanceof ApiError ? e.message : 'Could not start call')
    }
  }

  const appendSegment = useCallback(async (sp: string, text: string) => {
    const clean = text.trim()
    if (!clean || !call) return
    // Optimistic local echo
    const optimistic: TranscriptSegment = {
      id: `tmp-${Date.now()}`, call_id: call.id, seq: segments.length + 1,
      speaker: sp as 'rep' | 'prospect', text: clean, created_at: new Date().toISOString(),
    }
    setSegments((s) => [...s, optimistic])
    try {
      const saved = await api.post<TranscriptSegment>(
        `/calls/${call.id}/transcript`, { speaker: sp, text: clean },
        { idempotencyKey: crypto.randomUUID() })
      setSegments((s) => s.map((x) => (x.id === optimistic.id ? saved : x)))
      requestInsight()
    } catch {
      // Network drop — buffer for replay
      pendingRef.current.push({ speaker: sp, text: clean })
      toast('info', 'Offline — transcript buffered, will sync when reconnected')
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [call, segments.length, requestInsight, toast])

  const endCall = async () => {
    if (!call) return
    setEnding(true)
    speech.stop()
    try {
      await api.patch(`/calls/${call.id}/end`, { outcome: null })
      // Generate summary in background, then navigate to detail page
      api.post(`/calls/${call.id}/summary`).catch(() => {})
      nav(`/calls/${call.id}`)
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Failed to end call')
      setEnding(false)
    }
  }

  const mm = String(Math.floor(seconds / 60)).padStart(2, '0')
  const ss = String(seconds % 60).padStart(2, '0')
  const prospect = prospects.find((p) => p.id === prospectId)

  if (phase === 'setup') {
    return (
      <div className="max-w-lg mx-auto space-y-6 pt-10">
        <h1 className="text-2xl font-bold">Start a call</h1>
        <label className="block text-sm">
          <span className="text-slate-500">Prospect</span>
          <select value={prospectId} onChange={(e) => setProspectId(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2">
            <option value="">Select a prospect…</option>
            {prospects.map((p) => (
              <option key={p.id} value={p.id}>{p.name} — {p.company}</option>
            ))}
          </select>
        </label>
        {prospect && (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-sm space-y-1">
            <p className="font-semibold">{prospect.name}</p>
            <p className="text-slate-500">{prospect.role} · {prospect.company}</p>
            {prospect.phone && <p className="text-slate-500">📞 {prospect.phone}</p>}
            {prospect.notes && <p className="text-slate-500 italic">{prospect.notes}</p>}
          </div>
        )}
        <button onClick={startCall} disabled={!prospectId}
          className="w-full rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white py-3 font-medium">
          Start call
        </button>
        {prospects.length === 0 && (
          <p className="text-sm text-slate-500">
            No prospects yet — <a className="text-brand-600 underline" href="/prospects">add one first</a>.
          </p>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Top bar: prospect info + timer */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-3">
        <div>
          <p className="font-semibold">{prospect?.name ?? 'Call in progress'}</p>
          <p className="text-xs text-slate-500">{prospect?.company} · {prospect?.role}</p>
        </div>
        <div className="flex items-center gap-4">
          <span className="font-mono text-lg" aria-label="Call timer">{mm}:{ss}</span>
          <button onClick={() => void endCall()} disabled={ending}
            className="rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white px-4 py-2 text-sm font-medium">
            {ending ? 'Ending…' : 'End call'}
          </button>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        {/* Left: transcript */}
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-500">Speaker:</span>
            {(['rep', 'prospect'] as const).map((s) => (
              <button key={s} onClick={() => setSpeaker(s)}
                aria-pressed={speaker === s}
                className={`px-3 py-1 rounded-full text-xs font-medium ${
                  speaker === s
                    ? 'bg-brand-600 text-white'
                    : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
                {s === 'rep' ? 'Rep' : 'Prospect'}
              </button>
            ))}
            <button onClick={speech.status === 'listening' ? speech.stop : speech.start}
              aria-label={speech.status === 'listening' ? 'Stop microphone' : 'Start microphone'}
              className={`ml-auto px-3 py-1 rounded-lg text-xs font-medium ${
                speech.status === 'listening'
                  ? 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300'
                  : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300'}`}>
              {speech.status === 'listening' ? '● Listening' : '▶ Start mic'}
            </button>
          </div>

          {speech.status === 'denied' && (
            <div className="rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 p-3 text-sm text-amber-800 dark:text-amber-300">
              Microphone permission denied. You can type the transcript manually below.
            </div>
          )}
          {speech.status === 'unsupported' && (
            <div className="rounded-lg bg-slate-100 dark:bg-slate-800 p-3 text-sm text-slate-600 dark:text-slate-300">
              Speech recognition isn't supported in this browser — use manual entry.
            </div>
          )}
          {insightError && (
            <div className="rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 p-3 text-sm text-amber-800 dark:text-amber-300">
              AI insight unavailable: {insightError}. Showing last good insight.
            </div>
          )}

          <TranscriptPanel segments={segments} />

          <form onSubmit={(e) => {
            e.preventDefault()
            void appendSegment(speaker, manualText)
            setManualText('')
          }} className="flex gap-2">
            <input value={manualText} onChange={(e) => setManualText(e.target.value)}
              placeholder={`Type what the ${speaker} said…`}
              aria-label="Manual transcript entry"
              className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm" />
            <button type="submit" disabled={!manualText.trim()}
              className="rounded-lg bg-slate-700 hover:bg-slate-800 disabled:opacity-50 text-white px-4 py-2 text-sm">
              Add
            </button>
          </form>
        </div>

        {/* Right: AI insights */}
        <div className="space-y-3">
          <h2 className="font-semibold">AI Insights {insightLoading && <span className="text-xs text-slate-400">(analyzing…)</span>}</h2>
          <InsightCard insight={insight} loading={insightLoading} />
        </div>
      </div>
    </div>
  )
}
