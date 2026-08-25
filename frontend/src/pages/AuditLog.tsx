import { useEffect, useState, useCallback } from 'react'
import { api } from '../lib/api'

interface AuditEntry {
  id: number
  user_id: number | null
  action: string
  target_id: number | null
  detail: string
  created_at: string
}

const ACTIONS = ['', 'login', 'scan', 'export', 'create_user', 'role_change']

const ACTION_COLOR: Record<string, string> = {
  login:       'bg-blue-100 text-blue-700',
  scan:        'bg-green-100 text-green-700',
  export:      'bg-purple-100 text-purple-700',
  create_user: 'bg-yellow-100 text-yellow-700',
  role_change: 'bg-orange-100 text-orange-700',
}

export default function AuditLog() {
  const [logs, setLogs] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(false)
  const [action, setAction] = useState('')
  const [userId, setUserId] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 50

  const fetchLogs = useCallback(async (p: number) => {
    setLoading(true)
    const params = new URLSearchParams({ page: String(p), page_size: String(pageSize) })
    if (action) params.set('action', action)
    if (userId) params.set('user_id', userId)
    try {
      const resp = await api.get<AuditEntry[]>(`/audit/?${params}`)
      setLogs(resp.data)
    } finally {
      setLoading(false)
    }
  }, [action, userId])

  useEffect(() => {
    setPage(1)
    fetchLogs(1)
  }, [fetchLogs])

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold text-gray-800">Audit Log</h2>
      <p className="text-xs text-gray-400">Log bersifat append-only. Tidak ada penghapusan.</p>

      {/* Filters */}
      <div className="bg-white border border-gray-200 rounded-lg p-4 flex flex-wrap gap-3 text-sm">
        <select
          value={action}
          onChange={(e) => setAction(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 text-sm"
        >
          {ACTIONS.map((a) => (
            <option key={a} value={a}>{a || 'Semua Aksi'}</option>
          ))}
        </select>
        <input
          type="number"
          placeholder="User ID"
          value={userId}
          onChange={(e) => setUserId(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 w-28"
        />
        <button
          onClick={() => { setAction(''); setUserId('') }}
          className="text-gray-400 hover:text-gray-600 text-sm"
        >
          Reset
        </button>
      </div>

      {/* Table */}
      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        {loading ? (
          <div className="p-6 text-center text-gray-400 text-sm">Memuat...</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-500 uppercase border-b border-gray-100">
                <th className="px-4 py-2">ID</th>
                <th className="px-4 py-2">User ID</th>
                <th className="px-4 py-2">Aksi</th>
                <th className="px-4 py-2">Target ID</th>
                <th className="px-4 py-2">Detail</th>
                <th className="px-4 py-2">Waktu</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((entry) => {
                let detail: Record<string, unknown> = {}
                try { detail = JSON.parse(entry.detail) } catch { /* ignore */ }
                return (
                  <tr key={entry.id} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="px-4 py-2 font-mono text-gray-400 text-xs">#{entry.id}</td>
                    <td className="px-4 py-2 font-mono text-xs">{entry.user_id ?? '-'}</td>
                    <td className="px-4 py-2">
                      <span className={`text-xs rounded px-2 py-0.5 font-medium ${ACTION_COLOR[entry.action] ?? 'bg-gray-100 text-gray-600'}`}>
                        {entry.action}
                      </span>
                    </td>
                    <td className="px-4 py-2 font-mono text-xs text-gray-400">{entry.target_id ?? '-'}</td>
                    <td className="px-4 py-2 text-xs text-gray-500 max-w-xs truncate">
                      {Object.entries(detail).map(([k, v]) => (
                        <span key={k} className="mr-2"><b>{k}:</b> {String(v)}</span>
                      ))}
                    </td>
                    <td className="px-4 py-2 text-xs text-gray-400">
                      {new Date(entry.created_at).toLocaleString('id-ID')}
                    </td>
                  </tr>
                )
              })}
              {logs.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-gray-400">
                    Tidak ada log.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      <div className="flex gap-2 justify-end text-sm">
        <button
          disabled={page <= 1}
          onClick={() => { setPage(p => p - 1); fetchLogs(page - 1) }}
          className="px-3 py-1 border border-gray-300 rounded disabled:opacity-40 hover:bg-gray-50"
        >
          &larr; Prev
        </button>
        <span className="px-3 py-1 text-gray-500">Halaman {page}</span>
        <button
          disabled={logs.length < pageSize}
          onClick={() => { setPage(p => p + 1); fetchLogs(page + 1) }}
          className="px-3 py-1 border border-gray-300 rounded disabled:opacity-40 hover:bg-gray-50"
        >
          Next &rarr;
        </button>
      </div>
    </div>
  )
}
