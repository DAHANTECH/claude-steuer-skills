import { useEffect, useRef, useState, type ReactNode } from 'react'
import { AGENT_AUFTRAG } from '../../lib/agentImport'

export function AgentImportDialog({ onClose, reload, children }: { onClose: () => void; reload: () => Promise<boolean>; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  useEffect(() => {
    const element = dialog.current!
    element.showModal()
    return () => element.close()
  }, [])
  return <dialog ref={dialog} className="rechner-dialog" aria-labelledby="agent-title" onCancel={onClose}>
    <h2 id="agent-title">Mit KI-Agent importieren</h2>
    <p>Kopiere diesen Auftrag in deinen KI-Agenten. Lade anschließend die vorbereiteten Daten neu und bestätige die Übernahme.</p>
    <textarea aria-label="Auftragstext für den KI-Agenten" readOnly value={AGENT_AUFTRAG} />
    <div className="rechner-dialog-actions">
      <button type="button" onClick={async () => {
        try { await navigator.clipboard.writeText(AGENT_AUFTRAG); setMessage('Auftrag kopiert.') }
        catch { setMessage('Kopieren nicht möglich. Markiere und kopiere den Auftragstext von Hand.') }
      }}>Kopieren</button>
      <button type="button" disabled={loading} onClick={async () => {
        setLoading(true)
        try { setMessage(await reload() ? 'Import geladen. Bitte prüfe die Werte vor der Übernahme.' : 'Noch kein Import vorhanden.') }
        catch (error) { setMessage(error instanceof Error ? error.message : 'Import fehlgeschlagen.') }
        finally { setLoading(false) }
      }}>{loading ? 'Lädt …' : 'Neu laden'}</button>
      <button type="button" onClick={onClose}>Schließen</button>
    </div>
    <p role="status">{message}</p>
    {children}
  </dialog>
}
