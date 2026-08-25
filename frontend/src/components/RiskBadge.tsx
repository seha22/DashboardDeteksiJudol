type Props = { score: number; size?: 'sm' | 'md' }

export default function RiskBadge({ score, size = 'md' }: Props) {
  const color =
    score >= 80 ? 'bg-red-100 text-red-700 border-red-300' :
    score >= 50 ? 'bg-orange-100 text-orange-700 border-orange-300' :
    score >= 20 ? 'bg-yellow-100 text-yellow-700 border-yellow-300' :
                  'bg-green-100 text-green-700 border-green-300'

  const sizeClass = size === 'sm' ? 'text-xs px-1.5 py-0.5' : 'text-sm px-2 py-1'

  return (
    <span className={`inline-block rounded border font-mono font-semibold ${color} ${sizeClass}`}>
      {score}
    </span>
  )
}
