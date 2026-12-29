import { appStorage } from '@/lib/storage'
import { isDemo } from '@/lib/api/client'
import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import { PLANJAHR_MAX, PLANJAHR_MIN } from '@/lib/tax/estimate2026'

interface AppState {
  selectedYear: number
  setYear: (year: number) => void
}

export const useAppStore = create<AppState>()(
  persist(
    set => ({
      selectedYear: isDemo ? 2026 : Math.min(PLANJAHR_MAX, Math.max(PLANJAHR_MIN, new Date().getFullYear())),
      setYear: (year: number) => set({ selectedYear: year }),
    }),
    { name: 'steuer-rechner-app-state', storage: createJSONStorage(() => appStorage) }
  )
)
