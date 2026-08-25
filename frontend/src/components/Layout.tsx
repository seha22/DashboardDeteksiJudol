import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const navItems = [
  { to: '/',          label: 'Dashboard',     roles: ['admin', 'operator', 'auditor'] },
  { to: '/scan',      label: 'Scan',          roles: ['admin', 'operator'] },
  { to: '/reports',   label: 'Laporan',       roles: ['admin', 'operator', 'auditor'] },
  { to: '/keywords',  label: 'Keyword',       roles: ['admin'] },
  { to: '/audit',     label: 'Audit Log',     roles: ['admin', 'auditor'] },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const visibleNav = navItems.filter((n) => user && n.roles.includes(user.role))

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top bar */}
      <header className="bg-blue-700 text-white px-6 py-3 flex items-center justify-between shadow">
        <div>
          <span className="font-semibold text-lg tracking-tight">
            Dashboard Deteksi Judol &amp; Hoaks
          </span>
          <span className="ml-3 text-blue-200 text-xs uppercase tracking-widest">
            Prototipe Komdigi
          </span>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-blue-200">
            {user?.username}
            <span className="ml-2 bg-blue-900 rounded px-2 py-0.5 text-xs capitalize">
              {user?.role}
            </span>
          </span>
          <button
            onClick={handleLogout}
            className="bg-blue-800 hover:bg-blue-900 px-3 py-1 rounded text-sm transition"
          >
            Keluar
          </button>
        </div>
      </header>

      <div className="flex flex-1">
        {/* Sidebar */}
        <nav className="w-52 bg-white border-r border-gray-200 pt-4 shrink-0">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `block px-5 py-3 text-sm font-medium border-l-4 transition-colors ${
                  isActive
                    ? 'border-blue-600 bg-blue-50 text-blue-700'
                    : 'border-transparent text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* Main content */}
        <main className="flex-1 p-6 overflow-auto">
          <Outlet />
        </main>
      </div>

      <footer className="text-center text-xs text-gray-400 py-2 border-t border-gray-200">
        Prototipe ilustratif – hanya data sintetis. Bukan sistem produksi.
      </footer>
    </div>
  )
}
