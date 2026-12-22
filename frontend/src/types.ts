export interface DocumentSummary {
  id: string
  filename: string
  status: 'processing' | 'processed' | 'failed' | string
  page_count: number
  chunk_count: number
  error_message: string | null
  created_at: string
}

export interface ChatSource {
  number: number
  chunk_id: string
  document_id: string
  filename: string
  page: number
  distance: number
  text: string
}

export interface ChatResponse {
  answer: string
  sources: ChatSource[]
}