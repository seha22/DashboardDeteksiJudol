import { useEffect, useState, useCallback } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'

interface KeywordItem {
  id: number
  keyword: string
  weight: number
  category: string
  sub_category: string
  is_active: boolean
  created_by: number | null
  created_at: string
  updated_at: string | null
  source: string
}

const CATEGORY_COLOR: Record<string, string> = {
  judol: 'bg-red-100 text-red-700',
  hoaks: 'bg-purple-100 text-purple-700',
}

const EMPTY_FORM = { keyword: '', weight: 15, category: 'judol', sub_category: '' }

export default function Keywords() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'

  const [keywords, setKeywords] = useState<KeywordItem[]>([])
  const [loading, setLoading] = useState(false)
  const [showInactive, setShowInactive] = useState(false)

  // Create form state
  const [form, setForm] = useState(EMPTY_FORM)
  const [formError, setFormError] = useState<string | null>(null)
  const [formLoading, setFormLoading] = useState(false)

  // Inline edit state
  const [editId, setEditId] = useState<number | null>(null)
  const [editForm, setEditForm] = useState(EMPTY_FORM)

  const fetchKeywords = useCallback(async () => {
    setLoading(true)
    try {
      const resp = await api.get<KeywordItem[]>(
        `/keywords/?include_inactive=${showInactive}`
      )
      setKeywords(resp.data)
    } finally {
      setLoading(false)
    }
  }, [showInactive])

  useEffect(() => { fetchKeywords() }, [fetchKeywords])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    setFormLoading(true)
    try {
      await api.post('/keywords/', {
        keyword: form.keyword.trim(),
        weight: Number(form.weight),
        category: form.category,
        sub_category: form.sub_category.trim(),
      })
      setForm(EMPTY_FORM)
      fetchKeywords()
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } }
      setFormError(e.response?.data?.detail ?? 'Gagal menambah keyword.')
    } finally {
      setFormLoading(false)
    }
  }

  const startEdit = (kw: KeywordItem) => {
    setEditId(kw.id)
    setEditForm({
      keyword: kw.keyword,
      weight: kw.weight,
      category: kw.category,
      sub_category: kw.sub_category,
    })
  }

  const handleUpdate = async (id: number) => {
    try {
      await api.put(`/keywords/${id}`, {
        keyword: editForm.keyword.trim(),
        weight: Number(editForm.weight),
        category: editForm.category,
        sub_category: editForm.sub_category.trim(),
      })
      setEditId(null)
      fetchKeywords()
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } }
      alert(e.response?.data?.detail ?? 'Gagal mengupdate keyword.')
    }
  }

  const handleDelete = async (id: number, keyword: string) => {
    if (!confirm(`Nonaktifkan keyword "${keyword}"?`)) return
    try {
      await api.delete(`/keywords/${id}`)
      fetchKeywords()
    } catch {
      alert('Gagal menghapus keyword.')
    }
  }

  const handleReactivate = async (id: number) => {
    try {
      await api.put(`/keywords/${id}`, { is_active: true })
      fetchKeywords()
    } catch {
      alert('Gagal mengaktifkan kembali keyword.')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-800">Kelola Keyword Deteksi</h2>
          <p className="text-xs text-gray-400 mt-0.5">
            Keyword kustom digabung dengan keyword bawaan saat deteksi berjalan.
          </p>
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer">
          <input
            type="checkbox"
            checked={showInactive}
            onChange={(e) => setShowInactive(e.target.checked)}
            className="rounded"
          />
          Tampilkan tidak aktif
        </label>
      </div>

      {/* Add keyword form — admin only */}
      {isAdmin && (
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Tambah Keyword Baru</h3>
          <form onSubmit={handleCreate} className="flex flex-wrap gap-2 items-end">
            <div className="flex flex-col gap-1">
              <label className="text-xs text-gray-500">Keyword</label>
              <input
                type="text"
                required
                value={form.keyword}
                onChange={(e) => setForm({ ...form, keyword: e.target.value })}
                placeholder="contoh: dewa slot"
                className="border border-gray-300 rounded px-2 py-1.5 text-sm w-48"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs text-gray-500">Kategori</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="border border-gray-300 rounded px-2 py-1.5 text-sm"
              >
                <option value="judol">judol</option>
                <option value="hoaks">hoaks</option>
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs text-gray-500">Sub-kategori</label>
              <input
                type="text"
                value={form.sub_category}
                onChange={(e) => setForm({ ...form, sub_category: e.target.value })}
                placeholder="judol:promosi"
                className="border border-gray-300 rounded px-2 py-1.5 text-sm w-36"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs text-gray-500">Bobot (1–100)</label>
              <input
                type="number"
                required
                min={1}
                max={100}
                value={form.weight}
                onChange={(e) => setForm({ ...form, weight: Number(e.target.value) })}
                className="border border-gray-300 rounded px-2 py-1.5 text-sm w-20"
              />
            </div>
            <button
              type="submit"
              disabled={formLoading}
              className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-4 py-1.5 rounded transition disabled:opacity-50"
            >
              {formLoading ? 'Menyimpan...' : 'Tambah'}
            </button>
          </form>
          {formError && (
            <p className="text-red-600 text-xs mt-2">{formError}</p>
          )}
        </div>
      )}

      {/* Keyword table */}
      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        {loading ? (
          <div className="p-6 text-center text-gray-400 text-sm">Memuat...</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-500 uppercase border-b border-gray-100">
                <th className="px-4 py-2">Keyword</th>
                <th className="px-4 py-2">Kategori</th>
                <th className="px-4 py-2">Sub-kategori</th>
                <th className="px-4 py-2">Bobot</th>
                <th className="px-4 py-2">Status</th>
                {isAdmin && <th className="px-4 py-2">Aksi</th>}
              </tr>
            </thead>
            <tbody>
              {keywords.map((kw) => (
                <tr
                  key={kw.id}
                  className={`border-b border-gray-50 ${!kw.is_active ? 'opacity-40' : ''}`}
                >
                  {editId === kw.id ? (
                    <>
                      <td className="px-4 py-2">
                        <input
                          value={editForm.keyword}
                          onChange={(e) => setEditForm({ ...editForm, keyword: e.target.value })}
                          className="border border-gray-300 rounded px-2 py-1 text-sm w-full"
                        />
                      </td>
                      <td className="px-4 py-2">
                        <select
                          value={editForm.category}
                          onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
                          className="border border-gray-300 rounded px-2 py-1 text-sm"
                        >
                          <option value="judol">judol</option>
                          <option value="hoaks">hoaks</option>
                        </select>
                      </td>
                      <td className="px-4 py-2">
                        <input
                          value={editForm.sub_category}
                          onChange={(e) => setEditForm({ ...editForm, sub_category: e.target.value })}
                          className="border border-gray-300 rounded px-2 py-1 text-sm w-full"
                        />
                      </td>
                      <td className="px-4 py-2">
                        <input
                          type="number"
                          min={1}
                          max={100}
                          value={editForm.weight}
                          onChange={(e) => setEditForm({ ...editForm, weight: Number(e.target.value) })}
                          className="border border-gray-300 rounded px-2 py-1 text-sm w-16"
                        />
                      </td>
                      <td className="px-4 py-2" />
                      <td className="px-4 py-2 flex gap-2">
                        <button
                          onClick={() => handleUpdate(kw.id)}
                          className="text-xs bg-blue-600 text-white px-2 py-1 rounded hover:bg-blue-700"
                        >
                          Simpan
                        </button>
                        <button
                          onClick={() => setEditId(null)}
                          className="text-xs border border-gray-300 px-2 py-1 rounded hover:bg-gray-50"
                        >
                          Batal
                        </button>
                      </td>
                    </>
                  ) : (
                    <>
                      <td className="px-4 py-2 font-mono text-gray-700">{kw.keyword}</td>
                      <td className="px-4 py-2">
                        <span className={`text-xs px-2 py-0.5 rounded font-medium ${CATEGORY_COLOR[kw.category] ?? 'bg-gray-100 text-gray-600'}`}>
                          {kw.category}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-gray-400 text-xs">{kw.sub_category || '—'}</td>
                      <td className="px-4 py-2 font-mono text-gray-600">{kw.weight}</td>
                      <td className="px-4 py-2">
                        <span className={`text-xs px-2 py-0.5 rounded font-medium ${kw.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-400'}`}>
                          {kw.is_active ? 'Aktif' : 'Nonaktif'}
                        </span>
                      </td>
                      {isAdmin && (
                        <td className="px-4 py-2 flex gap-2">
                          {kw.is_active ? (
                            <>
                              <button
                                onClick={() => startEdit(kw)}
                                className="text-xs text-blue-600 hover:underline"
                              >
                                Edit
                              </button>
                              <button
                                onClick={() => handleDelete(kw.id, kw.keyword)}
                                className="text-xs text-red-500 hover:underline"
                              >
                                Nonaktifkan
                              </button>
                            </>
                          ) : (
                            <button
                              onClick={() => handleReactivate(kw.id)}
                              className="text-xs text-green-600 hover:underline"
                            >
                              Aktifkan
                            </button>
                          )}
                        </td>
                      )}
                    </>
                  )}
                </tr>
              ))}
              {keywords.length === 0 && (
                <tr>
                  <td colSpan={isAdmin ? 6 : 5} className="px-4 py-6 text-center text-gray-400">
                    Belum ada keyword kustom.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      <p className="text-xs text-gray-400">
        Menampilkan {keywords.length} keyword kustom.
        Keyword bawaan (hardcoded) tidak ditampilkan di sini.
      </p>
    </div>
  )
}
