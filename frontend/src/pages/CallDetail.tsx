import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import { useToast } from '../components/Toast'
import { TranscriptPanel } from '../components/TranscriptPanel'
import type { Call, CallSummary, TranscriptSegment } from '../lib/types'

export function CallDetail() {
  const { id } = useParams<{ id: string }>()
  const toast = useToast()
  const [call, setCall] = useState<Call | null>(null)
  const [segments, setSegments] = useState<TranscriptSegment[]>([])
  const [summary, setSummary] = useState<CallSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [dirty, setDirty] = useState(false)

  const load = useCallback(async () => {
    if (!id) return
    try {
      const [c, segs, sum] = await Promise.all([
        api.get<Call>(`/calls/${id}`),
        api.get<TranscriptSegment[]>(`/calls/${id}/transcript`),
        api.get<CallSummary>(`/calls/${id}/summary`).catch(() => null),
      ])
      setCall(c)
      setSegments(segs)
      setSummary(sum)
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Failed to load call')
    } finally {
      setLoading(false)
    }
  }, [id, toast])

  useEffect(() => { void load() }, [load])

  const generate = async () => {
    if (!id) return
    setGenerating(true)
    try {
      const s = await api.post<CallSummary>(`/calls/${id}/summary`)
      setSummary(s)
      toast('success', 'Summary generated')
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Summary generation failed')
    } finally {
      setGenerating(false)
    }
  }

  const save = async () => {
    if (!id || !summary) return
    try {
      const s = await api.put<CallSummary>(`/calls/${id}/summary`, {
        summary: summary.summary,
        key_objections: summary.key_objections,
        outcome: summary.outcome,
        next_steps: summary.next_steps,
        follow_up_email: summary.follow_up_email,
      })
      setSummary(s)
      setDirty(false)
      toast('success', 'Summary saved')
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Save failed')
    }
  }

  if (loading) return <p className="text-slate-500">Loading call…</p>
  if (!call) return <p className="text-slate-500">Call not found.</p>

  const upd = (patch: Partial<CallSummary>) => {
    setSummary((s) => (s ? { ...s, ...patch } : s))
    setDirty(true)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Link to="/" className="text-sm text-brand-600 hover:underline">← Dashboard</Link>
          <h1 className="text-2xl font-bold">
            Call with {call.prospect?.name ?? 'prospect'}
          </h1>
          <p className="text-sm text-slate-500">
            {new Date(call.started_at).toLocaleString()} · {call.status}
            {call.outcome ? ` · ${call.outcome}` : ''}
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={generate} disabled={generating}
            className="rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white px-4 py-2 text-sm">
            {generating ? 'Generating…' : summary ? 'Regenerate summary' : 'Generate summary'}
          </button>
          {summary && dirty && (
            <button onClick={save}
              className="rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2 text-sm">
              Save summary
            </button>
          )}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <section>
          <h2 className="font-semibold mb-2">Transcript ({segments.length} segments)</h2>
          <TranscriptPanel segments={segments} />
        </section>

        <section className="space-y-4">
          <h2 className="font-semibold">Post-call summary</h2>
          {!summary ? (
            <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-8 text-center text-sm text-slate-500">
              No summary yet. Click “Generate summary” to analyze this call.
            </div>
          ) : (
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-4">
              <label className="block text-sm">
                <span className="font-medium">Summary</span>
                <textarea rows={4} value={summary.summary}
                  onChange={(e) => upd({ summary: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2" />
              </label>
              <label className="block text-sm">
                <span className="font-medium">Outcome</span>
                <input value={summary.outcome}
                  onChange={(e) => upd({ outcome: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2" />
              </label>
              <label className="block text-sm">
                <span className="font-medium">Key objections (one per line)</span>
                <textarea rows={3} value={summary.key_objections.join('\n')}
                  onChange={(e) => upd({ key_objections: e.target.value.split('\n').filter(Boolean) })}
                  className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2" />
              </label>
              <label className="block text-sm">
                <span className="font-medium">Next steps (one per line)</span>
                <textarea rows={3} value={summary.next_steps.join('\n')}
                  onChange={(e) => upd({ next_steps: e.target.value.split('\n').filter(Boolean) })}
                  className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2" />
              </label>
              <label className="block text-sm">
                <span className="font-medium">Follow-up email draft</span>
                <textarea rows={6} value={summary.follow_up_email}
                  onChange={(e) => upd({ follow_up_email: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 font-mono text-xs" />
              </label>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
