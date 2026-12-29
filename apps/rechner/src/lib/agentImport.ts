import { prüfeVorbelegung, type Vorbelegung } from './daten'
import { PREFIX } from './storage'

const ÜBERNOMMEN = PREFIX + 'agent-import-übernommen'

/** Lädt ./import.json; null, wenn keine Datei da ist oder genau diese schon übernommen wurde. */
export async function ladeAgentImport(): Promise<Vorbelegung | null> {
  const response = await fetch('./import.json', { cache: 'no-store' })
  if (response.status === 404) return null
  if (!response.ok) throw new Error('Import vom KI-Agenten konnte nicht geladen werden.')
  const text = await response.text()
  let daten: unknown
  try { daten = JSON.parse(text) } catch { throw new Error('Import vom KI-Agenten ist kein gültiges JSON.') }
  const geprüft = prüfeVorbelegung(daten)
  return localStorage.getItem(ÜBERNOMMEN) === JSON.stringify(geprüft) ? null : geprüft
}

/** Merkt sich den übernommenen Import, damit er nach dem Neuladen nicht erneut angeboten wird. */
export function merkeAgentImport(v: Vorbelegung): void {
  localStorage.setItem(ÜBERNOMMEN, JSON.stringify(v))
}

export const AGENT_AUFTRAG = `Bereite einen Import für den Steuer-Rechner vor. Lies das Profil unter ~/Steuer-Skills/profil.yaml bzw. dem Pfad aus STEUER_SKILLS_PROFIL, die Steuerpaket-Übergabe im Ordner ~/Steuer-Skills/daten/steuerpaket (bzw. $STEUER_SKILLS_DATEN/steuerpaket) und, falls vorhanden, einen Bankexport.
Lies in skills/rechner/SKILL.md den Abschnitt „Format der Vorbelegung“. Schreibe nur belegte Werte im Format von vorbelegung.json mit genau diesen Feldern und Regeln in eine JSON-Datei. Nichts erfinden, Unbekanntes weglassen. Umsatzsteuer-Kennzahlen sind kein Gewinn. Firmen- und Privatkosten nur bei belegter Zuordnung übernehmen.
Rufe im Ordner des Steuer-Skills-Pakets (der Ordner, der skills/rechner enthält) auf:
python skills/rechner/scripts/agent_import.py --eingabe <datei.json>
Ersetze <datei.json> durch den Pfad deiner JSON-Datei. Mit --prüfen kannst du vorab ohne Schreiben prüfen. Nenne anschließend die verwendeten Quellen und die fehlenden Angaben. Die Übernahme bestätigt der Nutzer in der App nach „Neu laden“.`
