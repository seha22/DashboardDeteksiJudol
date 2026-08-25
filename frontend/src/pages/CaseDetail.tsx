import { useEffect, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import RiskBadge from '../components/RiskBadge'
import ClassificationTag from '../components/ClassificationTag'
import SignalList, { Signal } from '../components/SignalList'

// ─── Types ─────────────────────────────────────────────────────────────────

interface CaseDetailData {
  id: number
  input_type: string
  raw_input: string
  classification: string
  risk_score: number
  signals: Signal[]
  signals_summary: string
  scan_mode: string
  scanned_by: number | null
  scanned_by_username: string | null
  status: string | null
  assignee_id: number | null
  assignee_username: string | null
  feedback: string | null
  feedback_classification: string | null
  created_at: string
}

interface CommentItem {
  id: number
  scan_id: number
  author_id: number
  author_username: string | null
  body: string
  created_at: string
}

interface AuditEntry {
  id: number
  user_id: number | null
  action: string
  target_id: number | null
  detail: string
  created_at: string
}

interface UserOption {
  id: number
  username: string
  role: string
  is_active: boolean
}

// ─── Constants ──────────────────────────────────────────────────────────────

const VALID_STATUSES = [
  { value: 'baru',         label: 'Baru' },
  { value: 'dalam_review', label: 'Dalam Review' },
  { value: 'perlu_bukti',  label: 'Perlu Bukti' },
  { value: 'diteruskan',   label: 'Diteruskan' },
  { value: 'selesai',      label: 'Selesai' },
  { value: 'ditolak',      label: 'Ditolak' },
]

const STATUS_STYLE: Record<string, string> = {
  baru:         'bg-gray-100 text-gray-600',
  dalam_review: 'bg-blue-100 text-blue-700',
  perlu_bukti:  'bg-yellow-100 text-yellow-700',
  diteruskan:   'bg-purple-100 text-purple-700',
  selesai:      'bg-green-100 text-green-700',
  ditolak:      'bg-red-100 text-red-700',
}

const ACTION_LABEL: Record<string, string> = {
  scan:               'Scan dilakukan',
  case_status_change: 'Status diubah',
  case_assign:        'Penugasan diubah',
  case_comment:       'Komentar ditambahkan',
  case_feedback:      'Feedback diberikan',
  export:             'Ekspor laporan',
  login:              'Login',
}

const FEEDBACK_CLASSIFICATIONS = ['judol', 'hoaks', 'mixed', 'clean']

// ─── Small helpers ──────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: string | null }) {
  const s = status ?? 'baru'
  const cls = STATUS_STYLE[s] ?? 'bg-gray-100 text-gray-600'
  const label = VALID_STATUSES.find(x => x.value === s)?.label ?? s
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {label}
    </span>
  )
}

function SectionCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
      <div className="px-5 py-3 border-b border-gray-100 bg-gray-50">
        <h3 className="text-sm font-semibold text-gray-700">{title}</h3>
      </div>
      <div className="px-5 py-4">{children}</div>
    </div>
  )
}

function MetaRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-2 py-1.5 border-b border-gray-50 last:border-0">
      <span className="w-44 shrink-0 text-xs text-gray-400 pt-0.5">{label}</span>
      <span className="text-sm text-gray-800 flex-1 min-w-0">{children}</span>
    </div>
  )
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}

// Highlights all matched phrases inside a plain text string
function highlightText(text: string, phrases: string[]): string {
  if (!phrases.length) return escapeHtml(text)
  // Sort longest first to avoid partial matches overwriting longer ones
  const sorted = [...phrases].sort((a, b) => b.length - a.length)
  const escaped = sorted.map(p => escapeHtml(p).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  return escapeHtml(text).replace(
    new RegExp(`(${escaped.join('|')})`, 'gi'),
    '<mark class="bg-yellow-200 rounded px-0.5">$1</mark>'
  )
}

function formatDetail(raw: string): string {
  try {
    const obj = JSON.parse(raw)
    return Object.entries(obj)
      .map(([k, v]) => `${k}: ${v}`)
      .join(' · ')
  } catch {
    return raw
  }
}

// ─── Main component ─────────────────────────────────────────────────────────

export default function CaseDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const canMutate = user?.role === 'admin' || user?.role === 'operator'
  const canComment = user?.role === 'admin' || user?.role === 'operator' || user?.role === 'auditor'
  const canSeeAudit = user?.role === 'admin' || user?.role === 'auditor'

  const [caseData, setCaseData] = useState<CaseDetailData | null>(null)
  const [comments, setComments] = useState<CommentItem[]>([])
  const [auditLog, setAuditLog] = useState<AuditEntry[]>([])
  const [users, setUsers] = useState<UserOption[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [mutating, setMutating] = useState(false)
  const [mutateError, setMutateError] = useState<string | null>(null)
  const [commentBody, setCommentBody] = useState('')
  const [submittingComment, setSubmittingComment] = useState(false)
  const [showSalahForm, setShowSalahForm] = useState(false)
  const [salahClassification, setSalahClassification] = useState('judol')
  const [submittingFeedback, setSubmittingFeedback] = useState(false)

  // ── Fetch case detail ──────────────────────────────────────────────────────
  const fetchCase = useCallback(async () => {
    try {
      const resp = await api.get<CaseDetailData>(`/reports/${id}`)
      setCaseData(resp.data)
    } catch {
      setError('Gagal memuat detail kasus.')
    }
  }, [id])

  // ── Fetch comments ─────────────────────────────────────────────────────────
  const fetchComments = useCallback(async () => {
    try {
      const resp = await api.get<CommentItem[]>(`/reports/${id}/comments`)
      setComments(resp.data)
    } catch {
      // Non-fatal — comments panel will stay empty
    }
  }, [id])

  // ── Fetch audit log for this case ──────────────────────────────────────────
  const fetchAudit = useCallback(async () => {
    if (!canSeeAudit) return
    try {
      const resp = await api.get<AuditEntry[]>(`/audit/?target_id=${id}&page_size=100`)
      setAuditLog(resp.data)
    } catch {
      // Non-fatal
    }
  }, [id, canSeeAudit])

  // ── Fetch assignable users ─────────────────────────────────────────────────
  const fetchUsers = useCallback(async () => {
    if (!canMutate) return
    try {
      const resp = await api.get<UserOption[]>('/users/')
      // Only admin/operator can be assigned — auditors are read-only
      setUsers(resp.data.filter(u => u.is_active && (u.role === 'admin' || u.role === 'operator')))
    } catch {
      // Non-fatal
    }
  }, [canMutate])

  useEffect(() => {
    setLoading(true)
    Promise.all([fetchCase(), fetchComments(), fetchAudit(), fetchUsers()])
      .finally(() => setLoading(false))
  }, [fetchCase, fetchComments, fetchAudit, fetchUsers])

  // ── Mutation: change status ────────────────────────────────────────────────
  const handleStatusChange = async (newStatus: string) => {
    if (!caseData || mutating) return
    setMutating(true)
    setMutateError(null)
    try {
      const resp = await api.patch<CaseDetailData>(`/reports/${id}/status`, { status: newStatus })
      setCaseData(resp.data)
      await fetchAudit()
    } catch {
      setMutateError('Gagal mengubah status.')
    } finally {
      setMutating(false)
    }
  }

  // ── Mutation: assign analyst ───────────────────────────────────────────────
  const handleAssign = async (assigneeId: number | null) => {
    if (!caseData || mutating) return
    setMutating(true)
    setMutateError(null)
    try {
      const resp = await api.patch<CaseDetailData>(`/reports/${id}/assign`, { assignee_id: assigneeId })
      setCaseData(resp.data)
      await fetchAudit()
    } catch {
      setMutateError('Gagal mengubah penugasan.')
    } finally {
      setMutating(false)
    }
  }

  // ── Mutation: post comment ─────────────────────────────────────────────────
  const handleComment = async () => {
    if (!commentBody.trim() || submittingComment) return
    setSubmittingComment(true)
    try {
      await api.post(`/reports/${id}/comments`, { body: commentBody.trim() })
      setCommentBody('')
      await fetchComments()
    } catch {
      setMutateError('Gagal mengirim komentar.')
    } finally {
      setSubmittingComment(false)
    }
  }

  // ── Mutation: submit feedback ──────────────────────────────────────────────
  const handleFeedback = async (feedback: 'benar' | 'salah', classification?: string) => {
    if (!caseData || submittingFeedback) return
    setSubmittingFeedback(true)
    setMutateError(null)
    try {
      const body: { feedback: string; feedback_classification?: string } = { feedback }
      if (feedback === 'salah') body.feedback_classification = classification
      await fetchCase()
      const resp = await api.patch<CaseDetailData>(`/reports/${id}/feedback`, body)
      setCaseData(resp.data)
      setShowSalahForm(false)
      await fetchAudit()
    } catch {
      setMutateError('Gagal mengirim feedback.')
    } finally {
      setSubmittingFeedback(false)
    }
  }

  // ── Export evidence as JSON ────────────────────────────────────────────────
  const handleExportEvidence = () => {
    if (!caseData) return
    const blob = new Blob([JSON.stringify(caseData, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `kasus-${caseData.id}-bukti.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  // ─── Render ────────────────────────────────────────────────────────────────

  if (loading) {
    return <div className="p-6 text-center text-gray-400 text-sm">Memuat detail kasus...</div>
  }

  if (error || !caseData) {
    return (
      <div className="p-6 text-center text-red-500 text-sm space-y-2">
        <p>{error ?? 'Kasus tidak ditemukan.'}</p>
        <button onClick={() => navigate(-1)} className="text-gray-500 hover:underline text-xs">
          ← Kembali
        </button>
      </div>
    )
  }

  // Matched phrase list for highlight (text mode only)
  const matchedPhrases = caseData.signals.map(s => s.matched_text).filter(Boolean)

  return (
    <div className="space-y-4 max-w-5xl">

      {/* Header row */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate(-1)}
          className="text-gray-400 hover:text-gray-600 text-sm"
        >
          ← Kembali
        </button>
        <h2 className="text-lg font-semibold text-gray-800">
          Kasus <span className="font-mono text-gray-500">#{caseData.id}</span>
        </h2>
        <StatusBadge status={caseData.status} />
      </div>

      {mutateError && (
        <div className="text-red-600 text-sm bg-red-50 border border-red-200 rounded px-3 py-2">
          {mutateError}
        </div>
      )}

      {/* ── PANEL 1: SUMMARY ─────────────────────────────────────────────── */}
      <SectionCard title="Ringkasan Kasus">
        <MetaRow label="ID Kasus">
          <span className="font-mono">#{caseData.id}</span>
        </MetaRow>
        <MetaRow label="Tipe Input">
          <span className="capitalize">{caseData.input_type}</span>
        </MetaRow>
        <MetaRow label="Input / URL">
          {caseData.input_type === 'url' ? (
            <a
              href={caseData.raw_input}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline break-all"
            >
              {caseData.raw_input}
            </a>
          ) : (
            <span className="break-words line-clamp-3 text-gray-700">{caseData.raw_input}</span>
          )}
        </MetaRow>
        <MetaRow label="Waktu Scan">
          {new Date(caseData.created_at).toLocaleString('id-ID')}
        </MetaRow>
        <MetaRow label="Klasifikasi">
          <ClassificationTag classification={caseData.classification} />
        </MetaRow>
        <MetaRow label="Skor Risiko">
          <RiskBadge score={caseData.risk_score} size="sm" />
        </MetaRow>
        <MetaRow label="Mode Scan">
          {caseData.scan_mode}
        </MetaRow>
        <MetaRow label="Status">
          <StatusBadge status={caseData.status} />
        </MetaRow>
        <MetaRow label="Penanggung Jawab">
          {caseData.assignee_username
            ? <span className="font-medium">{caseData.assignee_username}</span>
            : <span className="text-gray-400 italic">Belum ditugaskan</span>
          }
        </MetaRow>
        <MetaRow label="Discan Oleh">
          {caseData.scanned_by_username ?? <span className="text-gray-400 italic">—</span>}
        </MetaRow>
      </SectionCard>

      {/* ── PANEL 2: EVIDENCE ────────────────────────────────────────────── */}
      <SectionCard title={`Bukti Deteksi — ${caseData.signals.length} sinyal`}>

        {/* Signal list sorted by weight descending */}
        <SignalList signals={[...caseData.signals].sort((a, b) => b.weight - a.weight)} />

        {/* Raw input display (text only with highlights; URL shown in summary above) */}
        {caseData.input_type === 'text' && caseData.signals.length > 0 && (
          <div className="mt-4">
            <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Teks asli dengan sorotan</p>
            <div
              className="text-sm text-gray-700 bg-gray-50 border border-gray-200 rounded p-3 leading-relaxed whitespace-pre-wrap break-words"
              dangerouslySetInnerHTML={{
                __html: highlightText(caseData.raw_input, matchedPhrases),
              }}
            />
          </div>
        )}
      </SectionCard>

      {/* ── PANEL 3: DECISION ────────────────────────────────────────────── */}
      {canMutate && (
        <SectionCard title="Keputusan & Tindakan">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">

            {/* Status change */}
            <div>
              <label className="block text-xs text-gray-500 mb-1">Ubah Status</label>
              <select
                value={caseData.status ?? 'baru'}
                onChange={(e) => handleStatusChange(e.target.value)}
                disabled={mutating}
                className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm disabled:opacity-50"
              >
                {VALID_STATUSES.map(s => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </div>

            {/* Assign analyst */}
            <div>
              <label className="block text-xs text-gray-500 mb-1">Tugaskan ke Analis</label>
              <select
                value={caseData.assignee_id ?? ''}
                onChange={(e) => handleAssign(e.target.value === '' ? null : Number(e.target.value))}
                disabled={mutating}
                className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm disabled:opacity-50"
              >
                <option value="">— Belum ditugaskan —</option>
                {users.map(u => (
                  <option key={u.id} value={u.id}>{u.username} ({u.role})</option>
                ))}
              </select>
            </div>
          </div>

          {/* Export evidence */}
          <div className="mt-4 pt-3 border-t border-gray-100">
            <button
              onClick={handleExportEvidence}
              className="text-sm border border-gray-300 rounded px-3 py-1.5 hover:bg-gray-50 transition"
            >
              Ekspor Bukti (JSON)
            </button>
          </div>
        </SectionCard>
      )}

      {/* ── PANEL 3b: FEEDBACK ───────────────────────────────────────────── */}
      <SectionCard title="Feedback Deteksi">
        {caseData.feedback !== null ? (
          /* Read-only badge */
          caseData.feedback === 'benar' ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-green-100 text-green-800 text-sm font-medium">
              ✓ Benar
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-red-100 text-red-800 text-sm font-medium">
              ✗ Salah → {caseData.feedback_classification}
            </span>
          )
        ) : (
          /* Submission UI */
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => handleFeedback('benar')}
              disabled={submittingFeedback}
              className="text-sm bg-green-600 text-white rounded px-3 py-1.5 hover:bg-green-700 disabled:opacity-40 transition"
            >
              ✓ Klasifikasi Benar
            </button>
            {!showSalahForm ? (
              <button
                onClick={() => setShowSalahForm(true)}
                disabled={submittingFeedback}
                className="text-sm bg-red-50 border border-red-300 text-red-700 rounded px-3 py-1.5 hover:bg-red-100 disabled:opacity-40 transition"
              >
                ✗ Salah, seharusnya:
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <select
                  value={salahClassification}
                  onChange={(e) => setSalahClassification(e.target.value)}
                  className="border border-gray-300 rounded px-2 py-1.5 text-sm"
                >
                  {FEEDBACK_CLASSIFICATIONS.map(c => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
                <button
                  onClick={() => handleFeedback('salah', salahClassification)}
                  disabled={submittingFeedback}
                  className="text-sm bg-red-600 text-white rounded px-3 py-1.5 hover:bg-red-700 disabled:opacity-40 transition"
                >
                  {submittingFeedback ? 'Mengirim…' : 'Kirim'}
                </button>
                <button
                  onClick={() => setShowSalahForm(false)}
                  className="text-sm text-gray-400 hover:text-gray-600"
                >
                  Batal
                </button>
              </div>
            )}
          </div>
        )}
      </SectionCard>

      {/* ── PANEL 4: COMMENTS ────────────────────────────────────────────── */}
      <SectionCard title="Komentar Internal">
        {/* Comment list */}
        {comments.length === 0 ? (
          <p className="text-sm text-gray-400 italic mb-3">Belum ada komentar.</p>
        ) : (
          <div className="space-y-3 mb-4">
            {comments.map(c => (
              <div key={c.id} className="border border-gray-200 rounded px-3 py-2 bg-gray-50">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-semibold text-gray-700">
                    {c.author_username ?? `User #${c.author_id}`}
                  </span>
                  <span className="text-xs text-gray-400">
                    {new Date(c.created_at).toLocaleString('id-ID')}
                  </span>
                </div>
                <p className="text-sm text-gray-800 whitespace-pre-wrap">{c.body}</p>
              </div>
            ))}
          </div>
        )}

        {/* Comment input */}
        {canComment && (
          <div className="flex gap-2 items-start">
            <textarea
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              placeholder="Tulis catatan internal..."
              rows={2}
              maxLength={2000}
              className="flex-1 border border-gray-300 rounded px-2 py-1.5 text-sm resize-none"
            />
            <button
              onClick={handleComment}
              disabled={!commentBody.trim() || submittingComment}
              className="text-sm bg-blue-600 text-white rounded px-3 py-1.5 hover:bg-blue-700 disabled:opacity-40 transition whitespace-nowrap"
            >
              {submittingComment ? 'Mengirim…' : 'Kirim'}
            </button>
          </div>
        )}
      </SectionCard>

      {/* ── PANEL 5: AUDIT HISTORY (admin/auditor only) ───────────────────── */}
      {canSeeAudit && (
        <SectionCard title="Riwayat Perubahan (Audit)">
          {auditLog.length === 0 ? (
            <p className="text-sm text-gray-400 italic">Belum ada riwayat audit.</p>
          ) : (
            <div className="space-y-2">
              {auditLog.map(entry => (
                <div key={entry.id} className="flex gap-3 text-sm">
                  <span className="w-36 shrink-0 text-xs text-gray-400 pt-0.5">
                    {new Date(entry.created_at).toLocaleString('id-ID')}
                  </span>
                  <div className="flex-1 min-w-0">
                    <span className="font-medium text-gray-700">
                      {ACTION_LABEL[entry.action] ?? entry.action}
                    </span>
                    {entry.user_id != null && (
                      <span className="ml-2 text-xs text-gray-400">oleh user #{entry.user_id}</span>
                    )}
                    <p className="text-xs text-gray-500 mt-0.5 break-words">
                      {formatDetail(entry.detail)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      )}

    </div>
  )
}
