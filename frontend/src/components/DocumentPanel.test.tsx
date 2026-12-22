import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { deleteDocument, listDocuments, uploadDocument } from '../services/documents'
import { renderWithClient } from '../tests/utils'
import type { DocumentSummary } from '../types'
import DocumentPanel from './DocumentPanel'

vi.mock('../services/documents')

const doc: DocumentSummary = {
  id: 'd1',
  filename: 'informe.pdf',
  status: 'processed',
  page_count: 3,
  chunk_count: 12,
  error_message: null,
  created_at: '2026-12-21T09:00:00Z',
}

function pdf(name = 'nuevo.pdf') {
  return new File(['%PDF-1.4'], name, { type: 'application/pdf' })
}

describe('DocumentPanel', () => {
  beforeEach(() => {
    vi.mocked(listDocuments).mockReset().mockResolvedValue([])
    vi.mocked(uploadDocument).mockReset()
    vi.mocked(deleteDocument).mockReset()
  })

  it('indica cuando no hay documentos', async () => {
    renderWithClient(<DocumentPanel />)

    expect(await screen.findByText('Todavía no hay documentos.')).toBeInTheDocument()
  })

  it('lista los documentos con sus datos', async () => {
    vi.mocked(listDocuments).mockResolvedValue([doc])
    renderWithClient(<DocumentPanel />)

    expect(await screen.findByText('informe.pdf')).toBeInTheDocument()
    expect(screen.getByText(/Listo · 3 pág\. · 12 fragmentos/)).toBeInTheDocument()
  })

  it('rechaza archivos que no son PDF sin llamar al backend', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderWithClient(<DocumentPanel />)

    await user.upload(
      screen.getByLabelText('Subir PDF'),
      new File(['hola'], 'notas.txt', { type: 'text/plain' }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('Solo se admiten archivos PDF.')
    expect(uploadDocument).not.toHaveBeenCalled()
  })

  it('sube un PDF válido y recarga la lista', async () => {
    vi.mocked(uploadDocument).mockResolvedValue(doc)
    const user = userEvent.setup()
    renderWithClient(<DocumentPanel />)
    await screen.findByText('Todavía no hay documentos.')
    vi.mocked(listDocuments).mockResolvedValue([doc])

    await user.upload(screen.getByLabelText('Subir PDF'), pdf())

    expect(vi.mocked(uploadDocument).mock.calls[0][0].name).toBe('nuevo.pdf')
    expect(await screen.findByText('informe.pdf')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('subido correctamente')
  })

  it('muestra el error del backend al subir (por ejemplo, duplicado)', async () => {
    const { AxiosError } = await import('axios')
    const error = new AxiosError('fail')
    error.response = { status: 409, data: { detail: 'Este documento ya está subido.' } } as never
    vi.mocked(uploadDocument).mockRejectedValue(error)
    const user = userEvent.setup()
    renderWithClient(<DocumentPanel />)

    await user.upload(screen.getByLabelText('Subir PDF'), pdf())

    expect(await screen.findByRole('alert')).toHaveTextContent('Este documento ya está subido.')
  })

  it('pide confirmación antes de eliminar y luego elimina', async () => {
    vi.mocked(listDocuments).mockResolvedValue([doc])
    vi.mocked(deleteDocument).mockResolvedValue()
    const user = userEvent.setup()
    renderWithClient(<DocumentPanel />)

    await user.click(await screen.findByRole('button', { name: 'Eliminar informe.pdf' }))
    expect(deleteDocument).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Sí, eliminar' }))

    await waitFor(() => expect(vi.mocked(deleteDocument).mock.calls[0][0]).toBe('d1'))
  })

  it('permite cancelar la eliminación', async () => {
    vi.mocked(listDocuments).mockResolvedValue([doc])
    const user = userEvent.setup()
    renderWithClient(<DocumentPanel />)

    await user.click(await screen.findByRole('button', { name: 'Eliminar informe.pdf' }))
    await user.click(screen.getByRole('button', { name: 'Cancelar' }))

    expect(deleteDocument).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: 'Eliminar informe.pdf' })).toBeInTheDocument()
  })
})
