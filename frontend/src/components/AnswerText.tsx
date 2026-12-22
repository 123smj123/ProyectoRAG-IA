interface AnswerTextProps {
  text: string
  availableSources: number[]
  onCitationClick: (number: number) => void
}

/** Muestra la respuesta convirtiendo las citas [n] en botones que abren la fuente. */
export default function AnswerText({ text, availableSources, onCitationClick }: AnswerTextProps) {
  const parts = text.split(/(\[\d+\])/g)

  return (
    <p className="whitespace-pre-wrap">
      {parts.map((part, index) => {
        const match = /^\[(\d+)\]$/.exec(part)
        if (!match) return part
        const number = Number(match[1])
        if (!availableSources.includes(number)) return part
        return (
          <button
            key={index}
            type="button"
            className="mx-0.5 rounded bg-blue-100 px-1 text-xs font-semibold text-blue-800 hover:bg-blue-200"
            aria-label={`Ver fuente ${number}`}
            onClick={() => onCitationClick(number)}
          >
            {number}
          </button>
        )
      })}
    </p>
  )
}