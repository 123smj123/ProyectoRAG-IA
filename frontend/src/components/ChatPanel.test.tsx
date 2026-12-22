import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AxiosError } from 'axios'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { askQuestion } from '../services/chat'
import { renderWithClient } from '../test/utils'
import ChatPanel from './ChatPanel'

vi.mock('../services/chat')

const answer = {
  answer: 'Debe escalar el riesgo [1].',
  sources: [
    {
      number: 1,
      chunk_id: 'c1',
      document_id: 'd1',
      filename: 'test.pdf',
      page: 2,
      distance: 0.1,
      text: 'Texto del fragmento fuente',
    },
  ],
}

describe('ChatPanel', () => {
  beforeEach(() => {
    vi.mocked(askQuestion).mockReset()
  })

  it('pide subir un documento cuando no hay ninguno y bloquea el envío', () => {
    renderWithClient(<ChatPanel hasDocuments={false} />)

    expect(screen.getByText(/Sube un documento PDF/)).toBeInTheDocument()
    expect(screen.getByLabelText('Tu pregunta')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
  })

  it('no permite enviar una pregunta vacía', () => {
    renderWithClient(<ChatPanel hasDocuments />)

    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
  })

  it('envía la pregunta y muestra la respuesta con sus fuentes', async () => {
    vi.mocked(askQuestion).mockResolvedValue(answer)
    const user = userEvent.setup()
    renderWithClient(<ChatPanel hasDocuments />)

    await user.type(screen.getByLabelText('Tu pregunta'), '  ¿Qué hago primero?  ')
    await user.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(askQuestion).toHaveBeenCalledWith('¿Qué hago primero?')
    expect(await screen.findByText(/Debe escalar el riesgo/)).toBeInTheDocument()
    expect(screen.getByText('¿Qué hago primero?')).toBeInTheDocument()
    expect(screen.getByText(/test\.pdf · página 2/)).toBeInTheDocument()
    expect(screen.getByText('90% similitud')).toBeInTheDocument()
    expect(screen.getByLabelText('Tu pregunta')).toHaveValue('')
  })

  it('envía con Intro y deja Mayús+Intro para el salto de línea', async () => {
    vi.mocked(askQuestion).mockResolvedValue(answer)
    const user = userEvent.setup()
    renderWithClient(<ChatPanel hasDocuments />)

    await user.type(screen.getByLabelText('Tu pregunta'), 'Hola{Shift>}{Enter}{/Shift}mundo')
    expect(askQuestion).not.toHaveBeenCalled()

    await user.keyboard('{Enter}')
    await waitFor(() => expect(askQuestion).toHaveBeenCalledWith('Hola\nmundo'))
  })

  it('abre el texto de la fuente al pulsar la cita [1]', async () => {
    vi.mocked(askQuestion).mockResolvedValue(answer)
    const user = userEvent.setup()
    renderWithClient(<ChatPanel hasDocuments />)
    await user.type(screen.getByLabelText('Tu pregunta'), 'Pregunta{Enter}')

    await screen.findByText(/Debe escalar el riesgo/)
    expect(screen.queryByText('Texto del fragmento fuente')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Ver fuente 1' }))

    expect(screen.getByText('Texto del fragmento fuente')).toBeInTheDocument()
  })

  it('muestra el error del backend en el chat', async () => {
    const error = new AxiosError('fail')
    error.response = { status: 502, data: { detail: 'Modelo no disponible' } } as AxiosError['response']
    vi.mocked(askQuestion).mockRejectedValue(error)
    const user = userEvent.setup()
    renderWithClient(<ChatPanel hasDocuments />)

    await user.type(screen.getByLabelText('Tu pregunta'), 'Pregunta{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent('Modelo no disponible')
  })
})
