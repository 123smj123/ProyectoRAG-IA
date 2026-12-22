import { api } from './api'
import type { ChatResponse } from '../types'

export async function askQuestion(question: string): Promise<ChatResponse> {
  const { data } = await api.post<ChatResponse>('/chat', { question })
  return data
}