import { Check, Copy, Eye, EyeOff } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useToast } from '../hooks/useToast'

export type EnvRow = {
  key: string
  value: string
  description?: string
}

type EnvTableProps = {
  rows: EnvRow[]
}

function maskValue(value: string) {
  if (!value) return '••••••••'
  const len = Math.min(Math.max(value.length, 8), 18)
  return '•'.repeat(len)
}

export default function EnvTable(props: EnvTableProps) {
  const toast = useToast()
  const [revealed, setRevealed] = useState<Record<string, boolean>>({})
  const [copiedKey, setCopiedKey] = useState<string | null>(null)

  const rows = useMemo(() => props.rows ?? [], [props.rows])

  if (rows.length === 0) {
    return <div className="text-sm text-white/60">No ENV documented.</div>
  }

  const onCopy = async (key: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value)
      setCopiedKey(key)
      toast.push('Copied!')
      window.setTimeout(() => setCopiedKey(null), 900)
    } catch {
      toast.push('Copy failed')
    }
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-[620px] w-full border-separate border-spacing-0">
        <thead>
          <tr>
            <th className="sticky top-0 bg-black/10 px-3 py-2 text-left text-xs font-semibold tracking-wider text-white/60">
              Key
            </th>
            <th className="sticky top-0 bg-black/10 px-3 py-2 text-left text-xs font-semibold tracking-wider text-white/60">
              Value
            </th>
            <th className="sticky top-0 bg-black/10 px-3 py-2 text-left text-xs font-semibold tracking-wider text-white/60">
              Notes
            </th>
            <th className="sticky top-0 bg-black/10 px-3 py-2 text-right text-xs font-semibold tracking-wider text-white/60">
              Actions
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const isRevealed = Boolean(revealed[row.key])
            const displayValue = isRevealed ? row.value : maskValue(row.value)

            return (
              <tr key={row.key} className="border-t border-white/10">
                <td className="whitespace-nowrap px-3 py-2 align-top font-mono text-xs text-white/85">
                  {row.key}
                </td>
                <td className="px-3 py-2 align-top">
                  <div className="select-all rounded-md border border-white/10 bg-black/20 px-2 py-1 font-mono text-xs text-white/80">
                    {displayValue}
                  </div>
                </td>
                <td className="px-3 py-2 align-top text-sm text-white/60">
                  {row.description ?? ''}
                </td>
                <td className="whitespace-nowrap px-3 py-2 align-top">
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-white/10 text-white hover:bg-white/15"
                      onClick={() =>
                        setRevealed((prev) => ({
                          ...prev,
                          [row.key]: !isRevealed,
                        }))
                      }
                      aria-label={isRevealed ? 'Hide value' : 'Reveal value'}
                    >
                      {isRevealed ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>

                    <button
                      type="button"
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-white/10 text-white hover:bg-white/15"
                      onClick={() => onCopy(row.key, row.value)}
                      aria-label="Copy value"
                    >
                      {copiedKey === row.key ? (
                        <Check size={16} className="text-cyan" />
                      ) : (
                        <Copy size={16} />
                      )}
                    </button>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
