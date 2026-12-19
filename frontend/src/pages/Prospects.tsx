import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { useToast } from '../components/Toast'
import type { Page, Prospect } from '../lib/types'

const STATUSES = ['new', 'contacted', 'follow-up', 'closed'] as const

const emptyForm: {
  name: string; company: string; role: string; phone: string;
  email: string; notes: string; status: Prospect['status']
} = { name: '', company: '', role: '', phone: '', email: '', notes: '', status: 'new' }

export function Prospects() {
  const [data, setData] = useState<Page<Prospect> | null>(null)
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Prospect | null>(null)
  const [form, setForm] = useState(emptyForm)
  const toast = useToast()

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (q) params.set('q', q)
      if (status) params.set('status', status)
      setData(await api.get<Page<Prospect>>(`/prospects?${params}`))
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Failed to load prospects')
    } finally {
      setLoading(false)
    }
  }, [q, status, toast])

  useEffect(() => { void load() }, [load])

  const openCreate = () => { setEditing(null); setForm(emptyForm); setShowForm(true) }
  const openEdit = (p: Prospect) => {
    setEditing(p)
    setForm({ name: p.name, company: p.company, role: p.role, phone: p.phone,
              email: p.email, notes: p.notes, status: p.status })
    setShowForm(true)
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      if (editing) {
        await api.put(`/prospects/${editing.id}`, form)
        toast('success', 'Prospect updated')
      } else {
        await api.post('/prospects', form)
        toast('success', 'Prospect created')
      }
      setShowForm(false)
      void load()
    } catch (err) {
      toast('error', err instanceof Error ? err.message : 'Save failed')
    }
  }

  const remove = async (p: Prospect) => {
    if (!confirm(`Delete ${p.name}?`)) return
    try {
      await api.del(`/prospects/${p.id}`)
      toast('success', 'Prospect deleted')
      void load()
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Delete failed')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">Prospects</h1>
        <button onClick={openCreate}
          className="rounded-lg bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 text-sm font-medium">
          + Add prospect
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or company"
          aria-label="Search prospects"
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm flex-1 min-w-48" />
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status"
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {showForm && (
        <form onSubmit={submit}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid sm:grid-cols-2 gap-3">
          <input required placeholder="Name" value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <input placeholder="Company" value={form.company}
            onChange={(e) => setForm({ ...form, company: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <input placeholder="Role" value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <input placeholder="Phone" value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <input placeholder="Email" type="email" value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <select value={form.status} aria-label="Status"
            onChange={(e) => setForm({ ...form, status: e.target.value as typeof form.status })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm">
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <textarea placeholder="Notes" value={form.notes} rows={2}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            className="sm:col-span-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <div className="sm:col-span-2 flex gap-2">
            <button type="submit"
              className="rounded-lg bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 text-sm">
              {editing ? 'Save changes' : 'Create'}
            </button>
            <button type="button" onClick={() => setShowForm(false)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm">
              Cancel
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <p className="text-slate-500">Loading…</p>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center text-slate-500">
          No prospects yet. Add your first prospect to start calling.
        </div>
      ) : (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <th className="px-4 py-3">Name</th><th className="px-4 py-3">Company</th>
                <th className="px-4 py-3">Role</th><th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <td className="px-4 py-3 font-medium">{p.name}</td>
                  <td className="px-4 py-3">{p.company}</td>
                  <td className="px-4 py-3">{p.role}</td>
                  <td className="px-4 py-3">
                    <span className="text-xs px-2 py-0.5 rounded-full bg-brand-50 text-brand-700 dark:bg-brand-700/30 dark:text-brand-100">
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                    <Link to={`/call/new?prospect=${p.id}`}
                      className="text-brand-600 hover:underline text-xs font-medium">
                      Call
                    </Link>
                    <button onClick={() => openEdit(p)} className="text-xs text-slate-500 hover:underline">Edit</button>
                    <button onClick={() => void remove(p)} className="text-xs text-red-500 hover:underline">Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
