import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { useToast } from '../components/Toast'

export function Login() {
  const { login } = useAuth()
  const toast = useToast()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      await login(email)
      nav('/')
    } catch (err) {
      toast('error', err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 dark:bg-slate-950">
      <form onSubmit={submit}
        className="w-full max-w-sm rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 space-y-4 shadow">
        <h1 className="text-xl font-bold text-center">Cold Call Copilot</h1>
        <p className="text-sm text-center text-slate-500">
          Sign in to start your calls
        </p>
        <label className="block text-sm">
          <span className="text-slate-600 dark:text-slate-400">Email</span>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2"
            placeholder="rep@company.com" autoComplete="email" />
        </label>
        <button disabled={busy}
          className="w-full rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white py-2 font-medium">
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <p className="text-xs text-center text-slate-400">
          Dev mode: any email works. Production uses Supabase Auth.
        </p>
      </form>
    </div>
  )
}
