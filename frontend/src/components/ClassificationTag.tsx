type Props = { classification: string }

const MAP: Record<string, string> = {
  judol:  'bg-red-100 text-red-800 border-red-300',
  hoaks:  'bg-purple-100 text-purple-800 border-purple-300',
  mixed:  'bg-orange-100 text-orange-800 border-orange-300',
  clean:  'bg-green-100 text-green-800 border-green-300',
}

const LABEL: Record<string, string> = {
  judol: 'Judol',
  hoaks: 'Hoaks',
  mixed: 'Campuran',
  clean: 'Bersih',
}

export default function ClassificationTag({ classification }: Props) {
  const cls = MAP[classification] ?? 'bg-gray-100 text-gray-700 border-gray-300'
  const label = LABEL[classification] ?? classification
  return (
    <span className={`inline-block rounded border text-xs font-semibold px-2 py-0.5 ${cls}`}>
      {label}
    </span>
  )
}
