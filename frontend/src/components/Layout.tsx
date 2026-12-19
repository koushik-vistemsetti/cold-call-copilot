import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const NAV = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/prospects', label: 'Prospects' },
  { to: '/playbooks', label: 'Playbooks' },
  { to: '/settings', label: 'Settings' },
]

export function Layout() {
  const { logout, user } = useAuth()
  const nav = useNavigate()

  const toggleTheme = () => {
    document.documentElement.classList.toggle('dark')
  }

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-6">
            <span className="font-bold text-lg text-brand-600">Cold Call Copilot</span>
            <nav className="flex gap-1" aria-label="Main">
              {NAV.map((n) => (
                <NavLink key={n.to} to={n.to} end={n.end}
                  className={({ isActive }) =>
                    `px-3 py-1.5 rounded-md text-sm ${isActive
                      ? 'bg-brand-50 text-brand-700 dark:bg-brand-700/30 dark:text-brand-100'
                      : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
                  {n.label}
                </NavLink>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-sm text-slate-500 dark:text-slate-400">{user?.email}</span>
            <button onClick={toggleTheme} aria-label="Toggle dark mode"
              className="px-2 py-1 rounded border border-slate-300 dark:border-slate-700 text-sm">
              ◐
            </button>
            <button onClick={() => { logout(); nav('/login') }}
              className="px-3 py-1.5 rounded-md text-sm bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700">
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
