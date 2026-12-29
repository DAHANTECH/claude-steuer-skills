import { prüfeVorbelegung, type Vorbelegung } from './daten'

export async function ladeAgentImport(): Promise<Vorbelegung | null> {
  const response = await fetch('./import.json', { cache: 'no-store' })
  if (response.status === 404) return null
  if (!response.ok) throw new Error('Import vom KI-Agenten konnte nicht geladen werden.')
  return prüfeVorbelegung(await response.json())
}

export const AGENT_AUFTRAG = `Bereite einen Import für den Steuer-Rechner vor. Lies das Profil unter ~/Steuer-Skills/profil.yaml bzw. dem Pfad aus STEUER_SKILLS_PROFIL, die Steuerpaket-Übergabe unter daten_pfad('steuerpaket') und, falls vorhanden, einen Bankexport.
Lies in skills/rechner/SKILL.md den Abschnitt „Format der Vorbelegung“. Schreibe nur belegte Werte im Format von vorbelegung.json mit genau diesen Feldern und Regeln in eine JSON-Datei. Nichts erfinden, Unbekanntes weglassen. Umsatzsteuer-Kennzahlen sind kein Gewinn. Firmen- und Privatkosten nur bei belegter Zuordnung übernehmen.
Rufe im Repo auf:
python skills/rechner/scripts/agent_import.py --eingabe <datei.json>
Ersetze <datei.json> durch den Pfad deiner JSON-Datei. Mit --prüfen kannst du vorab ohne Schreiben prüfen. Nenne anschließend die verwendeten Quellen und die fehlenden Angaben. Die Übernahme bestätigt der Nutzer in der App nach „Neu laden“.`
