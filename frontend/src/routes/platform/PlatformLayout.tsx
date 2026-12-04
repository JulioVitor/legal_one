import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../../lib/auth'
import { Building2, FileText, LogOut, Shield } from 'lucide-react'

export function PlatformLayout() {
  const { logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="flex h-screen">
      <aside className="w-64 bg-slate-900 text-white flex flex-col">
        <div className="p-6 border-b border-slate-700">
          <div className="flex items-center gap-2">
            <Shield size={24} className="text-blue-400" />
            <div>
              <h1 className="text-lg font-bold">ByteSolutions</h1>
              <p className="text-xs text-slate-400">Admin da Plataforma</p>
            </div>
          </div>
        </div>
        <nav className="flex-1 p-4 space-y-1">
          <Link
            to="/platform/organizations"
            className="flex items-center gap-3 px-3 py-2 rounded-md hover:bg-slate-800 text-slate-200"
          >
            <Building2 size={18} /> Organizações
          </Link>
          <Link
            to="/platform/requests"
            className="flex items-center gap-3 px-3 py-2 rounded-md hover:bg-slate-800 text-slate-200"
          >
            <FileText size={18} /> Solicitações
          </Link>
        </nav>
        <div className="p-4 border-t border-slate-700">
          <button
            onClick={handleLogout}
            className="flex items-center gap-3 w-full px-3 py-2 rounded-md hover:bg-slate-800 text-slate-200"
          >
            <LogOut size={18} /> Sair
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-auto bg-slate-50 p-8">
        <Outlet />
      </main>
    </div>
  )
}