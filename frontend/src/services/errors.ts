import { isAxiosError } from 'axios'

/** Convierte cualquier error en un mensaje en español apto para mostrar al usuario. */
export function getErrorMessage(error: unknown): string {
  if (isAxiosError(error)) {
    if (!error.response) {
      return 'No se pudo conectar con el servidor. ¿Está el backend arrancado?'
    }
    const detail = error.response.data?.detail
    if (typeof detail === 'string') return detail
    if (error.response.status === 422) return 'Los datos enviados no son válidos.'
    return `Error del servidor (${error.response.status}).`
  }
  return 'Ha ocurrido un error inesperado.'
}