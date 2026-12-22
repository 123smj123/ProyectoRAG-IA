import { useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { askQuestion } from '../services/chat'
import { getErrorMessage } from '../services/errors'
import type { ChatSource } from '../types'
import AnswerText from './AnswerText'
import SourceList from './SourceList'

type NewMessage =
  | { role: 'user'; text: string }
  | { role: 'assistant'; text: string; sources: ChatSource[] }
  | { role: 'error'; text: string }

type Message = NewMessage & { id: number }

function AssistantMessage({ text, sources }: { text: string; sources: ChatSource[] }) {
  const [openNumber, setOpenNumber] = useState<number | null>(null)
  const toggle = (number: number) => setOpenNumber((current) => (current === number ? null : number))

  return (
    <div className="max-w-[85%] self-start rounded-lg border border-slate-200 bg-white p-3 text-sm shadow-sm">
      <AnswerText
        text={text}
        availableSources={sources.map((s) => s.number)}
        onCitationClick={setOpenNumber}
      />
      <SourceList sources={sources} openNumber={openNumber} onToggle={toggle} />
    </div>
  )
}

interface ChatPanelProps {
  hasDocuments: boolean
}

export default function ChatPanel({ hasDocuments }: ChatPanelProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const nextId = useRef(1)
  const bottomRef = useRef<HTMLDivElement>(null)

  const ask = useMutation({ mutationFn: (text: string) => askQuestion(text) })

  useEffect(() => {
    bottomRef.current?.scrollIntoView?.({ behavior: 'smooth' })
  }, [messages, ask.isPending])

  function addMessage(message: NewMessage) {
    const id = nextId.current++
    setMessages((current) => [...current, { ...message, id }])
  }

  function submit() {
    const text = question.trim()
    if (!text || ask.isPending || !hasDocuments) return
    addMessage({ role: 'user', text })
    setQuestion('')
    ask.mutate(text, {
      onSuccess: (data) =>
        addMessage({ role: 'assistant', text: data.answer, sources: data.sources }),
      onError: (error) => addMessage({ role: 'error', text: getErrorMessage(error) }),
    })
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    submit()
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <section aria-labelledby="chat-title" className="flex min-h-0 flex-col rounded-lg border border-slate-200 bg-slate-50">
      <h2 id="chat-title" className="border-b border-slate-200 px-4 py-3 text-lg font-semibold">
        Pregunta a tus documentos
      </h2>

      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto p-4" aria-live="polite">
        {messages.length === 0 && (
          <p className="m-auto max-w-sm text-center text-sm text-slate-500">
            {hasDocuments
              ? 'Escribe una pregunta sobre el contenido de tus documentos.'
              : 'Sube un documento PDF para empezar a hacer preguntas.'}
          </p>
        )}
        {messages.map((message) =>
          message.role === 'user' ? (
            <div
              key={message.id}
              className="max-w-[85%] self-end rounded-lg bg-blue-600 p-3 text-sm whitespace-pre-wrap text-white"
            >
              {message.text}
            </div>
          ) : message.role === 'assistant' ? (
            <AssistantMessage key={message.id} text={message.text} sources={message.sources} />
          ) : (
            <p
              key={message.id}
              role="alert"
              className="max-w-[85%] self-start rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              {message.text}
            </p>
          ),
        )}
        {ask.isPending && (
          <p role="status" className="self-start text-sm text-slate-500">
            Buscando en los documentos y redactando la respuesta…
          </p>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={onSubmit} className="flex items-end gap-2 border-t border-slate-200 p-3">
        <label htmlFor="question" className="sr-only">
          Tu pregunta
        </label>
        <textarea
          id="question"
          rows={2}
          className="min-h-0 flex-1 resize-none rounded-md border border-slate-300 bg-white p-2 text-sm disabled:bg-slate-100"
          placeholder={hasDocuments ? 'Escribe tu pregunta… (Intro para enviar)' : 'Sube un documento primero'}
          value={question}
          disabled={!hasDocuments}
          maxLength={2000}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={onKeyDown}
        />
        <button
          type="submit"
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          disabled={!hasDocuments || ask.isPending || question.trim() === ''}
        >
          Enviar
        </button>
      </form>
    </section>
  )
}