import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './lib/auth'
import { ToastProvider } from './components/Toast'
import { ProtectedRoute } from './components/ProtectedRoute'
import { Layout } from './components/Layout'
import { Login } from './pages/Login'
import { Dashboard } from './pages/Dashboard'
import { Prospects } from './pages/Prospects'
import { Playbooks } from './pages/Playbooks'
import { Settings } from './pages/Settings'
import { LiveCall } from './pages/LiveCall'
import { CallDetail } from './pages/CallDetail'

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route index element={<Dashboard />} />
                <Route path="prospects" element={<Prospects />} />
                <Route path="playbooks" element={<Playbooks />} />
                <Route path="settings" element={<Settings />} />
                <Route path="call/new" element={<LiveCall />} />
                <Route path="calls/:id" element={<CallDetail />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  )
}
