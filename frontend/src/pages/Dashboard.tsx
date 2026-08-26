import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line, Legend,
} from 'recharts'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'

interface ClassificationCount { judol: number; hoaks: number; mixed: number; clean: number }
interface TrendPoint { date: string; total: number; judol: number; hoaks: number; mixed: number; clean: number }
interface StatsResponse { total: number; by_classification: ClassificationCount; avg_score: number; trend: TrendPoint[] }

const COLORS: Record<string, string> = {
  judol: '#ef4444',
  hoaks: '#8b5cf6',
  mixed: '#f97316',
  clean: '#22c55e',
}

export default function Dashboard() {
  const { token } = useAuth()
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    setLoading(true)
    api.get<StatsResponse>('/stats/')
      .then((r) => setStats(r.data))
      .catch(() => setStats(null))
      .finally(() => setLoading(false))
  }, [token])

  if (loading) return <div className="text-gray-500 text-sm">Memuat data...</div>
  if (!stats) return <div className="text-gray-500 text-sm">Gagal memuat data.</div>

  const byClass = [
    { name: 'judol', label: 'Judol',    count: stats.by_classification.judol },
    { name: 'hoaks', label: 'Hoaks',    count: stats.by_classification.hoaks },
    { name: 'mixed', label: 'Campuran', count: stats.by_classification.mixed },
    { name: 'clean', label: 'Bersih',   count: stats.by_classification.clean },
  ]

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold text-gray-800">Ringkasan</h2>

      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total Scan" value={stats.total} />
        <StatCard label="Rata-rata Skor Risiko" value={Math.round(stats.avg_score)} />
        {byClass.map((c) => (
          <StatCard key={c.name} label={c.label} value={c.count} color={COLORS[c.name]} />
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Bar chart — classification breakdown */}
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Distribusi Klasifikasi</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={byClass}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" name="Jumlah">
                {byClass.map((entry) => (
                  <rect key={entry.name} fill={COLORS[entry.name]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Line chart — scan trend */}
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Tren Scan (7 Hari Terakhir)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={stats.trend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="total" name="Total" stroke="#3b82f6" dot={false} />
              <Line type="monotone" dataKey="judol" name="Judol" stroke="#ef4444" dot={false} />
              <Line type="monotone" dataKey="hoaks" name="Hoaks" stroke="#8b5cf6" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, color }: { label: string; value: number; color?: string }) {
  return (
    <div className="bg-white border border-gray-200 rounded-lg px-4 py-4">
      <div
        className="text-2xl font-bold"
        style={{ color: color ?? '#1f2937' }}
      >
        {value}
      </div>
      <div className="text-xs text-gray-500 mt-1">{label}</div>
    </div>
  )
}
