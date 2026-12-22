import { AxiosError } from 'axios'
import { describe, expect, it } from 'vitest'
import { getErrorMessage } from './errors'

function axiosError(status: number | null, data?: unknown) {
  const error = new AxiosError('fail')
  if (status !== null) {
    error.response = { status, data } as AxiosError['response']
  }
  return error
}

describe('getErrorMessage', () => {
  it('usa el detalle que envía el backend', () => {
    expect(getErrorMessage(axiosError(409, { detail: 'Este documento ya está subido.' }))).toBe(
      'Este documento ya está subido.',
    )
  })

  it('avisa cuando no hay conexión con el servidor', () => {
    expect(getErrorMessage(axiosError(null))).toMatch(/No se pudo conectar/)
  })

  it('trata los errores de validación 422', () => {
    expect(getErrorMessage(axiosError(422, { detail: [{ msg: 'x' }] }))).toMatch(/no son válidos/)
  })

  it('devuelve un mensaje genérico para errores desconocidos', () => {
    expect(getErrorMessage(new Error('boom'))).toBe('Ha ocurrido un error inesperado.')
  })
})
