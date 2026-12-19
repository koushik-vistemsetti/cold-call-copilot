import { useEffect, useRef } from 'react'
import type { TranscriptSegment } from '../lib/types'

export function TranscriptPanel({ segments }: { segments: TranscriptSegment[] }) {
  const endRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [segments.length])

  if (segments.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-8 text-center text-sm text-slate-500">
        Transcript will appear here. Start the call and speak — or type below.
      </div>
    )
  }
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3 max-h-[55vh] overflow-y-auto">
      {segments.map((s) => (
        <div key={s.id} className={`flex ${s.speaker === 'rep' ? 'justify-end' : 'justify-start'}`}>
          <div className={`max-w-[80%] rounded-2xl px-4 py-2 text-sm ${
            s.speaker === 'rep'
              ? 'bg-brand-600 text-white'
              : 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100'}`}>
            <span className="block text-[10px] uppercase tracking-wide opacity-70 mb-0.5">
              {s.speaker === 'rep' ? 'Rep' : 'Prospect'}
            </span>
            {s.text}
          </div>
        </div>
      ))}
      <div ref={endRef} />
    </div>
  )
}
