import { useRef, useState } from 'react'
import type { ChangeEvent, DragEvent } from 'react'
import { useDeleteDocument, useDocuments, useUploadDocument } from '../hooks/useDocuments'
import { getErrorMessage } from '../services/errors'
import type { DocumentSummary } from '../types'

export const MAX_UPLOAD_MB = 20

const STATUS_LABELS: Record<string, string> = {
  processing: 'Procesando',
  processed: 'Listo',
  failed: 'Error',
}

function validateFile(file: File): string | null {
  const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
  if (!isPdf) return 'Solo se admiten archivos PDF.'
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return `El archivo supera el máximo de ${MAX_UPLOAD_MB} MB.`
  }
  return null
}

function DocumentItem({ document }: { document: DocumentSummary }) {
  const [confirming, setConfirming] = useState(false)
  const remove = useDeleteDocument()

  return (
    <li className="rounded-lg border border-slate-200 bg-white p-3">
      <p className="truncate font-medium" title={document.filename}>
        {document.filename}
      </p>
      <p className="mt-1 text-xs text-slate-500">
        {STATUS_LABELS[document.status] ?? document.status} · {document.page_count} pág. ·{' '}
        {document.chunk_count} fragmentos
      </p>
      {document.status === 'failed' && document.error_message && (
        <p className="mt-1 text-xs text-red-600">{document.error_message}</p>
      )}
      {remove.isError && (
        <p role="alert" className="mt-1 text-xs text-red-600">
          {getErrorMessage(remove.error)}
        </p>
      )}
      <div className="mt-2 flex items-center gap-2 text-xs">
        {confirming ? (
          <>
            <span>¿Eliminar?</span>
            <button
              type="button"
              className="rounded bg-red-600 px-2 py-1 text-white hover:bg-red-700 disabled:opacity-50"
              disabled={remove.isPending}
              onClick={() => remove.mutate(document.id, { onSettled: () => setConfirming(false) })}
            >
              Sí, eliminar
            </button>
            <button
              type="button"
              className="rounded px-2 py-1 hover:bg-slate-100"
              onClick={() => setConfirming(false)}
            >
              Cancelar
            </button>
          </>
        ) : (
          <button
            type="button"
            className="rounded px-2 py-1 text-red-600 hover:bg-red-50"
            aria-label={`Eliminar ${document.filename}`}
            onClick={() => setConfirming(true)}
          >
            Eliminar
          </button>
        )}
      </div>
    </li>
  )
}

export default function DocumentPanel() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)
  const documents = useDocuments()
  const upload = useUploadDocument()

  function handleFile(file: File | undefined) {
    if (!file) return
    const problem = validateFile(file)
    setLocalError(problem)
    if (problem) return
    upload.mutate(file)
  }

  function onChange(event: ChangeEvent<HTMLInputElement>) {
    handleFile(event.target.files?.[0])
    event.target.value = '' // permite volver a elegir el mismo archivo
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    handleFile(event.dataTransfer.files[0])
  }

  const error = localError ?? (upload.isError ? getErrorMessage(upload.error) : null)

  return (
    <section aria-labelledby="documents-title" className="flex min-h-0 flex-col gap-4">
      <h2 id="documents-title" className="text-lg font-semibold">
        Documentos
      </h2>

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`rounded-lg border-2 border-dashed p-4 text-center text-sm transition-colors ${
          dragging ? 'border-blue-500 bg-blue-50' : 'border-slate-300 bg-white'
        }`}
      >
        <p className="text-slate-600">Arrastra un PDF aquí o</p>
        <button
          type="button"
          className="mt-2 rounded-md bg-blue-600 px-3 py-1.5 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          disabled={upload.isPending}
          onClick={() => inputRef.current?.click()}
        >
          {upload.isPending ? 'Procesando…' : 'Seleccionar PDF'}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          aria-label="Subir PDF"
          onChange={onChange}
        />
        <p className="mt-2 text-xs text-slate-500">Máximo {MAX_UPLOAD_MB} MB</p>
        {upload.isPending && (
          <p role="status" className="mt-2 text-xs text-slate-600">
            Extrayendo texto y generando embeddings. Puede tardar unos segundos…
          </p>
        )}
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-red-50 p-2 text-sm text-red-700">
          {error}
        </p>
      )}
      {upload.isSuccess && !error && (
        <p role="status" className="rounded-md bg-green-50 p-2 text-sm text-green-700">
          «{upload.data.filename}» subido correctamente.
        </p>
      )}

      <div className="min-h-0 flex-1 overflow-y-auto">
        {documents.isPending && <p className="text-sm text-slate-500">Cargando documentos…</p>}
        {documents.isError && (
          <p role="alert" className="text-sm text-red-700">
            {getErrorMessage(documents.error)}
          </p>
        )}
        {documents.isSuccess && documents.data.length === 0 && (
          <p className="text-sm text-slate-500">Todavía no hay documentos.</p>
        )}
        {documents.isSuccess && documents.data.length > 0 && (
          <ul className="flex flex-col gap-2">
            {documents.data.map((document) => (
              <DocumentItem key={document.id} document={document} />
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}