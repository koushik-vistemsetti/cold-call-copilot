import { useState } from 'react'
import { api } from '../lib/api'
import { useToast } from '../components/Toast'

export function Settings() {
  const toast = useToast()
  const [apiUrl, setApiUrl] = useState(import.meta.env.VITE_API_URL ?? '')
  const [stt, setStt] = useState(import.meta.env.VITE_STT_PROVIDER ?? 'webspeech')
  const [testing, setTesting] = useState(false)

  const testConnection = async () => {
    setTesting(true)
    try {
      const res = await fetch(`${apiUrl}/api/v1/health`)
      const data = await res.json()
      toast('success', `Backend OK — env=${data.env}, ai=${data.ai_provider}`)
    } catch {
      toast('error', 'Cannot reach backend at ' + apiUrl)
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="max-w-xl space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
        <h2 className="font-semibold">Backend</h2>
        <label className="block text-sm">
          <span className="text-slate-500">API URL</span>
          <input value={apiUrl} onChange={(e) => setApiUrl(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2" />
        </label>
        <p className="text-xs text-slate-400">
          Note: changing this requires setting VITE_API_URL and restarting the dev server.
        </p>
        <button onClick={testConnection} disabled={testing}
          className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm disabled:opacity-50">
          {testing ? 'Testing…' : 'Test connection'}
        </button>
      </section>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
        <h2 className="font-semibold">Speech-to-text</h2>
        <label className="block text-sm">
          <span className="text-slate-500">Provider</span>
          <select value={stt} onChange={(e) => setStt(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2">
            <option value="webspeech">Browser Web Speech API</option>
            <option value="deepgram">Deepgram (env-configured)</option>
            <option value="whisper">Whisper (env-configured)</option>
          </select>
        </label>
        <p className="text-xs text-slate-400">
          Effective provider is set via VITE_STT_PROVIDER / STT_PROVIDER env vars.
        </p>
      </section>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
        <h2 className="font-semibold">Data</h2>
        <button
          onClick={async () => {
            if (!confirm('Delete ALL local session data?')) return
            localStorage.clear()
            location.href = '/login'
          }}
          className="rounded-lg border border-red-300 text-red-600 dark:border-red-800 px-4 py-2 text-sm">
          Clear local session
        </button>
        <p className="text-xs text-slate-400">
          Server-side data is managed via the API; contact your admin for account deletion.
        </p>
      </section>
    </div>
  )
}
