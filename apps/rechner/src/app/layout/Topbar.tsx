import { Bot } from 'lucide-react'
import type { ChangeEventHandler } from 'react'
import { useAppStore } from '../store/appStore'
import { AppearancePod } from './AppearancePod'
import { PLANJAHRE } from '@/lib/tax/estimate2026'

export function Topbar({ download, importFile, openAgent }: {
  download: () => void; importFile: ChangeEventHandler<HTMLInputElement>; openAgent: () => void
}) {
  const jahr = useAppStore(s => s.selectedYear), setYear = useAppStore(s => s.setYear)
  return <header className="rechner-topbar no-print">
    <label>Planjahr <select value={jahr} onChange={e => setYear(Number(e.target.value))}>{PLANJAHRE.map(y => <option key={y}>{y}</option>)}</select></label>
    <button type="button" onClick={download}>Daten exportieren</button>
    <label className="rechner-file">Daten importieren<input type="file" accept=".json,application/json" onChange={importFile} /></label>
    <button type="button" onClick={openAgent}><Bot size={16} aria-hidden />Mit KI-Agent importieren</button>
    <AppearancePod />
  </header>
}
