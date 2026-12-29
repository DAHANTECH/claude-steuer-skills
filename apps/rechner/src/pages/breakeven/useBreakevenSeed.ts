import { useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api/client'
export function useBreakevenSeed(): void { /* Leerer Start ohne Beispieldaten. */ }
export function useBreakevenAuditSync(): void { /* Keine fremden Kostenmigrationen. */ }
export function useResetBreakeven() {
  const qc = useQueryClient()
  return useMutation({ mutationFn: () => apiClient.post('/breakeven/reset', {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['breakeven'] }) })
}
