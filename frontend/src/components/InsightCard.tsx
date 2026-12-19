import type { Insight } from '../lib/types'

const SENTIMENT_STYLE: Record<string, string> = {
  positive: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
  neutral: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  negative: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300',
}

export function InsightCard({ insight, loading }: { insight: Insight | null; loading: boolean }) {
  if (loading && !insight) {
    return <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 animate-pulse bg-white dark:bg-slate-900 h-40" />
  }
  if (!insight) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-6 text-center text-sm text-slate-500">
        AI insights will appear here once the conversation starts.
      </div>
    )
  }
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-sm">Live Insight</h3>
        <div className="flex gap-2">
          {insight.objection && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
              {insight.objection}
            </span>
          )}
          <span className={`text-xs px-2 py-0.5 rounded-full ${SENTIMENT_STYLE[insight.sentiment]}`}>
            {insight.sentiment}
          </span>
        </div>
      </div>
      <div>
        <p className="text-xs font-medium text-slate-500 mb-1">Suggested responses</p>
        <ul className="space-y-2">
          {insight.suggested_responses.map((r, i) => (
            <li key={i} className="text-sm bg-brand-50 dark:bg-brand-700/20 rounded-lg px-3 py-2">
              “{r}”
            </li>
          ))}
        </ul>
      </div>
      {insight.talking_point && (
        <div>
          <p className="text-xs font-medium text-slate-500 mb-1">Ask next</p>
          <p className="text-sm italic">{insight.talking_point}</p>
        </div>
      )}
      <p className="text-[10px] text-slate-400">
        confidence {(insight.confidence * 100).toFixed(0)}% · {Math.round(insight.latency_ms)}ms
      </p>
    </div>
  )
}
