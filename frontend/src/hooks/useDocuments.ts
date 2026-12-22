import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { deleteDocument, listDocuments, uploadDocument } from '../services/documents'

const DOCUMENTS_KEY = ['documents']

export function useDocuments() {
  return useQuery({ queryKey: DOCUMENTS_KEY, queryFn: listDocuments })
}

export function useUploadDocument() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: uploadDocument,
    onSuccess: () => client.invalidateQueries({ queryKey: DOCUMENTS_KEY }),
  })
}

export function useDeleteDocument() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => client.invalidateQueries({ queryKey: DOCUMENTS_KEY }),
  })
}