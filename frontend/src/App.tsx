import { useQuery } from '@tanstack/react-query'
import ChatPanel from './components/ChatPanel'
import DocumentPanel from './components/DocumentPanel'
import { useDocuments } from './hooks/useDocuments'
import { getHealth } from './services/health.ts'

function BackendStatus() {
  const { data, isPending, isError } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 30_000,
  })
  const ok = !isPending && !isError && data.status === 'ok'

  return (
    <span className="flex items-center gap-2 text-sm text-slate-600">
      <span
        aria-hidden="true"
        className={`h-2.5 w-2.5 rounded-full ${isPending ? 'bg-slate-400' : ok ? 'bg-green-500' : 'bg-red-500'}`}
      />
      {isPending ? 'Comprobando backend…' : ok ? 'Backend conectado' : 'Backend no disponible'}
    </span>
  )
}

function App() {
  const documents = useDocuments()
  const hasDocuments = (documents.data ?? []).some((d) => d.status === 'processed')

  return (
    <div className="flex h-screen flex-col bg-slate-100 text-slate-900">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3">
        <h1 className="text-xl font-semibold">Proyecto RAG - IA</h1>
        <BackendStatus />
      </header>
      <main className="mx-auto grid min-h-0 w-full max-w-6xl flex-1 gap-6 p-6 lg:grid-cols-[320px_1fr]">
        <DocumentPanel />
        <ChatPanel hasDocuments={hasDocuments} />
      </main>
    </div>
  )
}

export default App