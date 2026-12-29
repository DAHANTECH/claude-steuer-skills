import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { resolveTheme, THEME_KEY, type Theme } from './theme'

const ThemeContext = createContext<{ theme: Theme; toggle: () => void } | null>(null)

function storedTheme() {
  try { return localStorage.getItem(THEME_KEY) } catch { return null }
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState(() => resolveTheme(storedTheme(), window.matchMedia('(prefers-color-scheme: dark)').matches))
  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    document.documentElement.style.colorScheme = theme
  }, [theme])
  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const update = () => setTheme(resolveTheme(storedTheme(), media.matches))
    media.addEventListener('change', update)
    window.addEventListener('storage', update)
    return () => { media.removeEventListener('change', update); window.removeEventListener('storage', update) }
  }, [])
  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    try { localStorage.setItem(THEME_KEY, next) } catch { /* Umschalten bleibt ohne Speicherung möglich. */ }
    setTheme(next)
  }
  return <ThemeContext.Provider value={{ theme, toggle }}>{children}</ThemeContext.Provider>
}

export function useTheme() {
  const value = useContext(ThemeContext)
  if (!value) throw new Error('ThemeProvider fehlt.')
  return value
}
