import { useState, FormEvent } from 'react'
import { api } from '../lib/api'
import RiskBadge from '../components/RiskBadge'
import ClassificationTag from '../components/ClassificationTag'
import SignalList, { Signal } from '../components/SignalList'

interface ScanResult {
  id: number
  classification: string
  risk_score: number
  signals: Signal[]
  scan_mode: string
  input_type: string
  created_at: string
}

export default function Scan() {
  const [inputType, setInputType] = useState<'text' | 'url'>('text')
  const [rawInput, setRawInput] = useState('')
  const [fetchConfirmed, setFetchConfirmed] = useState(false)
  const [showFetchDialog, setShowFetchDialog] = useState(false)
  const [result, setResult] = useState<ScanResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const maxLen = inputType === 'url' ? 2048 : 5000

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)

    // If URL mode and user wants fetch, show confirmation dialog first
    if (inputType === 'url' && fetchConfirmed) {
      setShowFetchDialog(true)
      return
    }
    await doScan(false)
  }

  const doScan = async (confirmed: boolean) => {
    setShowFetchDialog(false)
    setLoading(true)
    setResult(null)
    try {
      const resp = await api.post<ScanResult>('/scan/', {
        input_type: inputType,
        raw_input: rawInput.trim(),
        fetch_confirmed: confirmed,
      })
      setResult(resp.data)
    } catch (err: unknown) {
      const axErr = err as { response?: { data?: { detail?: string } } }
      setError(axErr.response?.data?.detail ?? 'Scan gagal. Coba lagi.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h2 className="text-lg font-semibold text-gray-800">Scan Konten</h2>

      <div className="bg-white rounded-lg border border-gray-200 p-5">
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Input type toggle */}
          <div className="flex gap-3">
            {(['text', 'url'] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => { setInputType(t); setRawInput(''); setFetchConfirmed(false) }}
                className={`px-4 py-1.5 rounded-full text-sm font-medium border transition ${
                  inputType === t
                    ? 'bg-blue-600 text-white border-blue-600'
                    : 'bg-white text-gray-600 border-gray-300 hover:border-blue-400'
                }`}
              >
                {t === 'text' ? 'Teks' : 'URL'}
              </button>
            ))}
          </div>

          {/* Input area */}
          {inputType === 'text' ? (
            <textarea
              value={rawInput}
              onChange={(e) => setRawInput(e.target.value)}
              required
              rows={5}
              maxLength={maxLen}
              placeholder="Tempelkan teks yang ingin dianalisis..."
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          ) : (
            <input
              type="url"
              value={rawInput}
              onChange={(e) => setRawInput(e.target.value)}
              required
              maxLength={maxLen}
              placeholder="https://contoh-situs.xyz/halaman"
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          )}

          <div className="flex items-center justify-between">
            <span className="text-xs text-gray-400">{rawInput.length} / {maxLen} karakter</span>
            {inputType === 'url' && (
              <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={fetchConfirmed}
                  onChange={(e) => setFetchConfirmed(e.target.checked)}
                  className="rounded"
                />
                Aktifkan fetch konten URL
              </label>
            )}
          </div>

          {error && (
            <div className="rounded bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !rawInput.trim()}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-2 rounded transition disabled:opacity-50"
          >
            {loading ? 'Menganalisis...' : 'Analisis Sekarang'}
          </button>
        </form>
      </div>

      {/* Fetch confirmation dialog */}
      {showFetchDialog && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-lg max-w-sm w-full p-6 space-y-4">
            <h3 className="font-semibold text-gray-800">Konfirmasi Fetch URL</h3>
            <p className="text-sm text-gray-600">
              Sistem akan melakukan koneksi HTTP ke URL yang Anda masukkan. Pastikan URL ini aman untuk diakses.
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => doScan(true)}
                className="flex-1 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium py-2 rounded transition"
              >
                Ya, Lanjutkan
              </button>
              <button
                onClick={() => setShowFetchDialog(false)}
                className="flex-1 border border-gray-300 text-gray-600 text-sm font-medium py-2 rounded hover:bg-gray-50 transition"
              >
                Batal
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-4">
          <div className="flex items-center gap-3">
            <ClassificationTag classification={result.classification} />
            <RiskBadge score={result.risk_score} />
            <span className="text-xs text-gray-400 ml-auto">#{result.id} · {result.scan_mode}</span>
          </div>

          <div>
            <h3 className="text-sm font-medium text-gray-700 mb-2">
              Sinyal Terdeteksi ({result.signals.length})
            </h3>
            <SignalList signals={result.signals} />
          </div>
        </div>
      )}
    </div>
  )
}
