import { Moon, Sun } from 'lucide-react'
import { useTheme } from '../providers/ThemeProvider'

export function AppearancePod() {
  const { theme, toggle } = useTheme()
  const label = theme === 'dark' ? 'Helles Design aktivieren' : 'Dunkles Design aktivieren'
  return <button type="button" className="rechner-theme" onClick={toggle} title={label} aria-label={label}>
    {theme === 'dark' ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
  </button>
}
