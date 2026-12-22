import type { ChatSource } from '../types'

interface SourceListProps {
  sources: ChatSource[]
  openNumber: number | null
  onToggle: (number: number) => void
}

export default function SourceList({ sources, openNumber, onToggle }: SourceListProps) {
  if (sources.length === 0) return null

  return (
    <div className="mt-3 border-t border-slate-200 pt-2">
      <p className="text-xs font-semibold text-slate-600">Fuentes ({sources.length})</p>
      <ul className="mt-1 flex flex-col gap-1">
        {sources.map((source) => {
          const open = openNumber === source.number
          const similarity = Math.max(0, Math.round((1 - source.distance) * 100))
          return (
            <li key={source.chunk_id} className="rounded border border-slate-200 bg-slate-50">
              <button
                type="button"
                className="flex w-full items-center justify-between gap-2 px-2 py-1 text-left text-xs hover:bg-slate-100"
                aria-expanded={open}
                onClick={() => onToggle(source.number)}
              >
                <span className="truncate">
                  [{source.number}] {source.filename} · página {source.page}
                </span>
                <span className="shrink-0 text-slate-500">{similarity}% similitud</span>
              </button>
              {open && (
                <p className="border-t border-slate-200 px-2 py-1 text-xs whitespace-pre-wrap text-slate-700">
                  {source.text}
                </p>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}