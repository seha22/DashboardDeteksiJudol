import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import RiskBadge from '../components/RiskBadge'
import ClassificationTag from '../components/ClassificationTag'

interface ReportItem {
  id: number
  input_type: string
  classification: string
  risk_score: number
  scan_mode: string
  scanned_by: number | null
  status: string | null
  created_at: string
}

const STATUS_BADGE: Record<string, { label: string; cls: string }> = {
  baru:         { label: 'Baru',         cls: 'bg-gray-100 text-gray-600' },
  dalam_review: { label: 'Dalam Review', cls: 'bg-blue-100 text-blue-700' },
  perlu_bukti:  { label: 'Perlu Bukti',  cls: 'bg-yellow-100 text-yellow-700' },
  diteruskan:   { label: 'Diteruskan',   cls: 'bg-purple-100 text-purple-700' },
  selesai:      { label: 'Selesai',      cls: 'bg-green-100 text-green-700' },
  ditolak:      { label: 'Ditolak',      cls: 'bg-red-100 text-red-700' },
}

function StatusBadge({ status }: { status: string | null }) {
  const key = status ?? 'baru'
  const { label, cls } = STATUS_BADGE[key] ?? STATUS_BADGE['baru']
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {label}
    </span>
  )
}

const CLASSIFICATIONS = ['', 'judol', 'hoaks', 'mixed', 'clean']

export default function Reports() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canExport = user?.role === 'admin' || user?.role === 'operator'

  const [reports, setReports] = useState<ReportItem[]>([])
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const pageSize = 20

  // Filters
  const [classification, setClassification] = useState('')
  const [minScore, setMinScore] = useState('')
  const [maxScore, setMaxScore] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [feedbackFilter, setFeedbackFilter] = useState('')

  const fetchReports = useCallback(async (p: number) => {
    setLoading(true)
    const params = new URLSearchParams()
    params.set('page', String(p))
    params.set('page_size', String(pageSize))
    if (classification) params.set('classification', classification)
    if (minScore) params.set('min_score', minScore)
    if (maxScore) params.set('max_score', maxScore)
    if (dateFrom) params.set('date_from', new Date(dateFrom).toISOString())
    if (dateTo) params.set('date_to', new Date(dateTo).toISOString())
    if (feedbackFilter) params.set('feedback', feedbackFilter)
    try {
      const resp = await api.get<ReportItem[]>(`/reports/?${params}`)
      setReports(resp.data)
    } finally {
      setLoading(false)
    }
  }, [classification, minScore, maxScore, dateFrom, dateTo, feedbackFilter])

  useEffect(() => {
    setPage(1)
    fetchReports(1)
  }, [fetchReports])

  const handleExport = async (format: 'csv' | 'json') => {
    const params = new URLSearchParams({ format })
    if (classification) params.set('classification', classification)
    if (minScore) params.set('min_score', minScore)
    if (maxScore) params.set('max_score', maxScore)
    const resp = await api.get(`/reports/export?${params}`, { responseType: 'blob' })
    const url = URL.createObjectURL(resp.data as Blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `laporan.${format}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-800">Laporan Scan</h2>
        {canExport && (
          <div className="flex gap-2">
            <button
              onClick={() => handleExport('csv')}
              className="text-sm border border-gray-300 rounded px-3 py-1.5 hover:bg-gray-50 transition"
            >
              Export CSV
            </button>
            <button
              onClick={() => handleExport('json')}
              className="text-sm border border-gray-300 rounded px-3 py-1.5 hover:bg-gray-50 transition"
            >
              Export JSON
            </button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white border border-gray-200 rounded-lg p-4 flex flex-wrap gap-3 text-sm">
        <select
          value={classification}
          onChange={(e) => setClassification(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 text-sm"
        >
          {CLASSIFICATIONS.map((c) => (
            <option key={c} value={c}>{c || 'Semua Klasifikasi'}</option>
          ))}
        </select>
        <input type="number" placeholder="Skor min" min={0} max={100}
          value={minScore} onChange={(e) => setMinScore(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 w-28"
        />
        <input type="number" placeholder="Skor maks" min={0} max={100}
          value={maxScore} onChange={(e) => setMaxScore(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 w-28"
        />
        <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5"
        />
        <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5"
        />
        <select
          value={feedbackFilter}
          onChange={(e) => setFeedbackFilter(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 text-sm"
        >
          <option value="">Semua Feedback</option>
          <option value="benar">Benar</option>
          <option value="salah">Salah</option>
          <option value="belum">Belum Dinilai</option>
        </select>
        <button
          onClick={() => { setClassification(''); setMinScore(''); setMaxScore(''); setDateFrom(''); setDateTo(''); setFeedbackFilter('') }}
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
                <th className="px-4 py-2">Tipe</th>
                <th className="px-4 py-2">Klasifikasi</th>
                <th className="px-4 py-2">Status</th>
                <th className="px-4 py-2">Skor</th>
                <th className="px-4 py-2">Mode</th>
                <th className="px-4 py-2">Waktu</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <tr key={r.id} className="border-b border-gray-50 hover:bg-gray-50 cursor-pointer" onClick={() => navigate(`/reports/${r.id}`)}>
                  <td className="px-4 py-2 font-mono text-gray-400">#{r.id}</td>
                  <td className="px-4 py-2 capitalize">{r.input_type}</td>
                  <td className="px-4 py-2">
                    <ClassificationTag classification={r.classification} />
                  </td>
                  <td className="px-4 py-2">
                    <StatusBadge status={r.status} />
                  </td>
                  <td className="px-4 py-2">
                    <RiskBadge score={r.risk_score} size="sm" />
                  </td>
                  <td className="px-4 py-2 text-gray-400 text-xs">{r.scan_mode}</td>
                  <td className="px-4 py-2 text-gray-400 text-xs">
                    {new Date(r.created_at).toLocaleString('id-ID')}
                  </td>
                </tr>
              ))}
              {reports.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-gray-400">
                    Tidak ada data.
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
          onClick={() => { setPage(p => p - 1); fetchReports(page - 1) }}
          className="px-3 py-1 border border-gray-300 rounded disabled:opacity-40 hover:bg-gray-50"
        >
          &larr; Prev
        </button>
        <span className="px-3 py-1 text-gray-500">Halaman {page}</span>
        <button
          disabled={reports.length < pageSize}
          onClick={() => { setPage(p => p + 1); fetchReports(page + 1) }}
          className="px-3 py-1 border border-gray-300 rounded disabled:opacity-40 hover:bg-gray-50"
        >
          Next &rarr;
        </button>
      </div>
    </div>
  )
}
