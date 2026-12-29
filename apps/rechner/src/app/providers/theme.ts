export type Theme = 'light' | 'dark'
export const THEME_KEY = 'steuer-rechner:theme'

export function resolveTheme(stored: string | null, systemDark: boolean): Theme {
  return stored === 'light' || stored === 'dark' ? stored : systemDark ? 'dark' : 'light'
}
