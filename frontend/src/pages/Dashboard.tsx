import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { useToast } from '../components/Toast'
import type { Overview } from '../lib/types'

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-2xl font-bold mt-1">{value}</p>
    </div>
  )
}

export function Dashboard() {
  const [data, setData] = useState<Overview | null>(null)
  const [recent, setRecent] = useState<import('../lib/types').Call[]>([])
  const [loading, setLoading] = useState(true)
  const toast = useToast()

  useEffect(() => {
    Promise.all([
      api.get<Overview>('/analytics/overview'),
      api.get<import('../lib/types').Page<import('../lib/types').Call>>('/calls', undefined)
        .catch(() => null),
    ])
      .then(([ov, calls]) => {
        setData(ov)
        setRecent(calls?.items.slice(0, 5) ?? [])
      })
      .catch((e) => toast('error', e.message))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (loading) return <p className="text-slate-500">Loading dashboard…</p>
  if (!data) return <p className="text-slate-500">No data yet.</p>

  const maxDay = Math.max(1, ...data.calls_per_day.map((d) => d.count))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <Link to="/prospects"
          className="rounded-lg bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 text-sm font-medium">
          + New prospect
        </Link>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="Total calls" value={data.total_calls} />
        <Stat label="Prospects" value={data.total_prospects} />
        <Stat label="Calls this week" value={data.calls_this_week} />
        <Stat label="Avg sentiment"
          value={data.avg_sentiment > 0 ? `+${data.avg_sentiment}` : data.avg_sentiment} />
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <h2 className="font-semibold mb-3">Calls per day (14d)</h2>
          {data.calls_per_day.length === 0 ? (
            <p className="text-sm text-slate-500">No calls yet.</p>
          ) : (
            <div className="flex items-end gap-1 h-32">
              {data.calls_per_day.map((d) => (
                <div key={d.date} className="flex-1 flex flex-col items-center gap-1">
                  <div className="w-full bg-brand-500 rounded-t"
                    style={{ height: `${(d.count / maxDay) * 100}%`, minHeight: 2 }}
                    title={`${d.date}: ${d.count}`} />
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <h2 className="font-semibold mb-3">Top objections</h2>
          {Object.keys(data.objections_by_type).length === 0 ? (
            <p className="text-sm text-slate-500">No objections detected yet.</p>
          ) : (
            <ul className="space-y-2">
              {Object.entries(data.objections_by_type)
                .sort((a, b) => b[1] - a[1]).slice(0, 6)
                .map(([k, v]) => (
                  <li key={k} className="flex justify-between text-sm">
                    <span className="capitalize">{k}</span>
                    <span className="font-medium">{v}</span>
                  </li>
                ))}
            </ul>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <h2 className="font-semibold p-4 pb-2">Recent calls</h2>
        {recent.length === 0 ? (
          <p className="px-4 pb-4 text-sm text-slate-500">No calls yet — start one from a prospect.</p>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {recent.map((c) => (
              <li key={c.id}>
                <Link to={`/calls/${c.id}`}
                  className="flex items-center justify-between px-4 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <span className="text-sm font-medium">
                    {c.prospect?.name ?? 'Unknown prospect'}
                  </span>
                  <span className="text-xs text-slate-500">
                    {c.status} · {Math.round(c.duration_seconds / 60)}m · {c.outcome ?? '—'}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
