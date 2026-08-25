export interface Signal {
  rule_name: string
  matched_text: string
  weight: number
  category: string
  sub_category?: string
}

const CATEGORY_COLOR: Record<string, string> = {
  judol:      'text-red-600',
  hoaks:      'text-purple-600',
  structural: 'text-orange-500',
}

// Sub-category tag colors — keyed by prefix before ":"
const SUB_CATEGORY_COLOR: Record<string, string> = {
  'judol:promosi':          'bg-red-50 text-red-600 border-red-200',
  'judol:afiliasi':         'bg-rose-50 text-rose-600 border-rose-200',
  'judol:domain':           'bg-red-50 text-red-700 border-red-200',
  'judol:kasino':           'bg-orange-50 text-orange-600 border-orange-200',
  'judol:togel':            'bg-orange-50 text-orange-700 border-orange-200',
  'judol:sportsbook':       'bg-amber-50 text-amber-700 border-amber-200',
  'judol:provider':         'bg-yellow-50 text-yellow-700 border-yellow-200',
  'judol:umum':             'bg-red-50 text-red-600 border-red-200',
  'hoaks:phishing':         'bg-purple-50 text-purple-700 border-purple-200',
  'hoaks:kesehatan':        'bg-violet-50 text-violet-700 border-violet-200',
  'hoaks:politik':          'bg-indigo-50 text-indigo-700 border-indigo-200',
  'hoaks:viral':            'bg-fuchsia-50 text-fuchsia-700 border-fuchsia-200',
  'structural:kontak':      'bg-gray-50 text-gray-600 border-gray-200',
  'structural:url_shortener':'bg-gray-50 text-gray-600 border-gray-200',
  'structural:urgensi':     'bg-orange-50 text-orange-500 border-orange-200',
  'structural:gaya_agresif':'bg-yellow-50 text-yellow-600 border-yellow-200',
  'structural:media_sosial':'bg-sky-50 text-sky-600 border-sky-200',
}

export default function SignalList({ signals }: { signals: Signal[] }) {
  if (!signals.length) {
    return <p className="text-gray-400 text-sm italic">Tidak ada sinyal terdeteksi.</p>
  }

  return (
    <div className="space-y-2">
      {signals.map((s, i) => (
        <div key={i} className="flex items-start gap-3 text-sm border border-gray-200 rounded px-3 py-2 bg-white">
          <span className={`font-mono font-bold min-w-[28px] text-center ${CATEGORY_COLOR[s.category] ?? 'text-gray-600'}`}>
            +{s.weight}
          </span>
          <div className="flex-1 min-w-0">
            <span className="font-medium text-gray-700">{s.rule_name}</span>
            <span className="ml-2 text-gray-400 text-xs">
              "{s.matched_text}"
            </span>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            {s.sub_category && (
              <span className={`text-xs px-1.5 py-0.5 rounded border font-medium ${SUB_CATEGORY_COLOR[s.sub_category] ?? 'bg-gray-50 text-gray-500 border-gray-200'}`}>
                {s.sub_category}
              </span>
            )}
            <span className={`text-xs capitalize font-medium ${CATEGORY_COLOR[s.category] ?? 'text-gray-500'}`}>
              {s.category}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}
