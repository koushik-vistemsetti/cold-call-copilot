import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { useToast } from '../components/Toast'
import type { Page, Playbook } from '../lib/types'

const emptyForm = { name: '', kind: 'pitch' as 'pitch' | 'objection', content: '' }

export function Playbooks() {
  const [data, setData] = useState<Page<Playbook> | null>(null)
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Playbook | null>(null)
  const [form, setForm] = useState(emptyForm)
  const toast = useToast()

  const load = useCallback(async () => {
    setLoading(true)
    try {
      setData(await api.get<Page<Playbook>>('/playbooks'))
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Failed to load playbooks')
    } finally {
      setLoading(false)
    }
  }, [toast])

  useEffect(() => { void load() }, [load])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      if (editing) {
        await api.put(`/playbooks/${editing.id}`, form)
        toast('success', 'Playbook updated')
      } else {
        await api.post('/playbooks', form)
        toast('success', 'Playbook created')
      }
      setShowForm(false)
      void load()
    } catch (err) {
      toast('error', err instanceof Error ? err.message : 'Save failed')
    }
  }

  const remove = async (p: Playbook) => {
    if (!confirm(`Delete "${p.name}"?`)) return
    try {
      await api.del(`/playbooks/${p.id}`)
      toast('success', 'Playbook deleted')
      void load()
    } catch (e) {
      toast('error', e instanceof Error ? e.message : 'Delete failed')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Playbooks</h1>
          <p className="text-sm text-slate-500">
            Scripts and objection notes injected into AI prompts during calls.
          </p>
        </div>
        <button onClick={() => { setEditing(null); setForm(emptyForm); setShowForm(true) }}
          className="rounded-lg bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 text-sm font-medium">
          + New playbook
        </button>
      </div>

      {showForm && (
        <form onSubmit={submit}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
          <div className="grid sm:grid-cols-2 gap-3">
            <input required placeholder="Name" value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
            <select value={form.kind} aria-label="Kind"
              onChange={(e) => setForm({ ...form, kind: e.target.value as typeof form.kind })}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm">
              <option value="pitch">Pitch script</option>
              <option value="objection">Objection handling</option>
            </select>
          </div>
          <textarea required placeholder="Content — this is injected into the AI prompt" rows={5}
            value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })}
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm" />
          <div className="flex gap-2">
            <button type="submit" className="rounded-lg bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 text-sm">Save</button>
            <button type="button" onClick={() => setShowForm(false)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm">Cancel</button>
          </div>
        </form>
      )}

      {loading ? <p className="text-slate-500">Loading…</p> :
       !data || data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center text-slate-500">
          No playbooks yet.
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data.items.map((p) => (
            <div key={p.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm">{p.name}</h3>
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  p.kind === 'pitch' ? 'bg-brand-50 text-brand-700 dark:bg-brand-700/30' : 'bg-amber-50 text-amber-700 dark:bg-amber-900/40'}`}>
                  {p.kind}
                </span>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400 whitespace-pre-wrap line-clamp-4">{p.content}</p>
              <div className="flex gap-3 text-xs">
                <button onClick={() => { setEditing(p); setForm({ name: p.name, kind: p.kind, content: p.content }); setShowForm(true) }}
                  className="text-brand-600 hover:underline">Edit</button>
                <button onClick={() => void remove(p)} className="text-red-500 hover:underline">Delete</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
