import { appStorage } from '@/lib/storage'
import { isDemo } from '@/lib/api/client'
import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

interface AppState {
  selectedYear: number
  setYear: (year: number) => void
}

export const useAppStore = create<AppState>()(
  persist(
    set => ({
      selectedYear: isDemo ? 2026 : Math.min(2026, Math.max(2024, new Date().getFullYear())),
      setYear: (year: number) => set({ selectedYear: year }),
    }),
    { name: 'steuer-rechner-app-state', storage: createJSONStorage(() => appStorage) }
  )
)
