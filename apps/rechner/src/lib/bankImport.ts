import type { BankAnalyzeResponse, BankGroup, BankTransaction, BankCadence, BankGroupType, ImportPreviewResponse } from './api/breakeven'
const norm = (s: string) => s.trim().toLocaleLowerCase().replace(/\s+/g, ' ')
const rund = (n: number) => Math.round(n * 100) / 100
export function csvLesen(text: string): string[][] {
  const counts: Record<string,number> = {';':0, ',':0, '\t':0}
  let quoted=false
  for (const c of text.slice(0,4096)) { if (c === '"') quoted=!quoted; else if (!quoted && c in counts) counts[c]++ }
  const sep=Object.keys(counts).sort((a,b) => counts[b]-counts[a])[0]
  const rows: string[][] = []; let row: string[] = [], cell = '', quote = false
  text = text.replace(/^\uFEFF/, '')
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (c === '"') { if (quote && text[i + 1] === '"') { cell += '"'; i++ } else quote = !quote }
    else if (!quote && (c === sep || c === '\n')) {
      row.push(cell.trim()); cell = ''
      if (c === '\n') { if (row.some(Boolean)) rows.push(row); row = [] }
    } else if (c !== '\r') cell += c
  }
  if (quote) throw new Error('Nicht geschlossenes Anführungszeichen in der CSV-Datei.')
  row.push(cell.trim()); if (row.some(Boolean)) rows.push(row)
  return rows
}
export function betrag(raw: string): number {
  let s = raw.replace(/EUR|€|\s/gi, '')
  if (/^[+-]?\d{1,3}(\.\d{3})+(,\d{1,2})?$/.test(s) || s.includes(',')) s = s.replace(/\./g, '').replace(',', '.')
  if (!/^[+-]?\d+(\.\d{1,2})?$/.test(s)) throw new Error('Unlesbarer Betrag: ' + raw)
  const n = Number(s); if (!Number.isFinite(n)) throw new Error('Ungültiger Betrag')
  return n
}
function datum(raw: string): string | null {
  let s = raw
  const m = raw.match(/^(\d{2})\.(\d{2})\.(\d{2}|\d{4})$/)
  if (m) s = `${m[3].length === 2 ? '20' : ''}${m[3]}-${m[2]}-${m[1]}`
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return null
  const d = new Date(s + 'T00:00:00Z')
  return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === s ? s : null
}
const median = (ns: number[]) => { const v = [...ns].sort((a,b) => a-b); return v.length % 2 ? v[(v.length-1)/2] : (v[v.length/2-1] + v[v.length/2])/2 }
const clean = (s: string) => s.replace(/^.*SVWZ\+/, '').replace(/^(EREF|KREF|MREF|CRED|DEBT|COAM|ABWA|ABWE)\+\S*\s*/, '').trim().slice(0,140)
const cards = /abrechnung karte|kartenabrechnung|kartenzahlung sammel/i
const authority = /finanzamt|landeshauptkasse|bundeskasse|hauptzollamt|stadtkasse|kreiskasse|gemeindekasse|zollamt|hauptzoll|oberfinanz/i
export function bankAnalyse(text: string): BankAnalyzeResponse {
  const rows = csvLesen(text)
  const header = rows.slice(0,20).findIndex(r => r.some(c => /empf|auftraggeber/i.test(c)) && r.some(c => /verwendungszweck/i.test(c)) && r.some(c => /betrag/i.test(c)) && r.some(c => /buchungsdatum|buchungstag/i.test(c)))
  if (header < 0) return { kind: 'grid' }
  const h = rows[header], col = (re: RegExp) => h.findIndex(c => re.test(c)), ni = col(/empf|auftraggeber/i), ai = col(/betrag/i), di = col(/buchungsdatum|buchungstag/i), zi = col(/verwendungszweck/i), ii = col(/iban|kontonummer/i)
  const auto = col(/automat/i), sammel = col(/sammler|samml/i)
  const buckets = new Map<string,{name:string; iban:string; card:boolean; incoming:boolean; tx:BankTransaction[]}>()
  const warnings: string[] = [], dates: string[] = []
  let incoming_count = 0, outgoing_count = 0, incoming_sum = 0, outgoing_sum = 0, skipped = 0, ambiguous = 0
  const data = rows.slice(header+1)
  if (data.length > 8000) throw new Error('Höchstens 8.000 Bankbewegungen pro Datei. Bitte Zeitraum eingrenzen.')
  for (const r of data) {
    let amount: number
    try { amount = betrag(r[ai] ?? '') } catch { skipped++; continue }
    if (!amount) continue
    if (/^[+-]?\d{1,3}\.\d{3}$/.test(r[ai])) ambiguous++
    const date = datum(r[di] ?? ''); if (date) dates.push(date)
    let name = r[ni] || '(ohne Empfänger)', iban = r[ii] ?? ''
    const zweck = clean(r[zi] ?? ''), truth = (s: string) => /^(ja|j|yes|true|1)$/i.test(s)
    let card = cards.test(name) || (truth(r[auto] ?? '') && truth(r[sammel] ?? ''))
    let merchant = ''
    if (card && zweck.includes('//')) { merchant = zweck.split('//')[0].trim(); if (!/[a-z]/i.test(merchant)) merchant = '' }
    if (merchant) { name = merchant.slice(0,60); iban = ''; card = false }
    const incoming = amount > 0
    if (incoming) { incoming_count++; incoming_sum += amount } else { outgoing_count++; outgoing_sum += amount }
    const key = (merchant ? 'CARD:' + norm(merchant) : iban || 'NAME:' + norm(name)) + ':' + incoming
    const bucket = buckets.get(key) ?? { name, iban, card, incoming, tx: [] }
    bucket.card ||= card; bucket.tx.push({ date, amount, zweck }); buckets.set(key, bucket)
  }
  const groups: BankGroup[] = []
  for (const b of buckets.values()) {
    const ds = b.tx.flatMap(t => t.date ? [t.date] : []).sort(), months = new Set(ds.map(d => d.slice(0,7))).size
    const amounts = b.tx.map(t => Math.abs(t.amount)), min = Math.min(...amounts), max = Math.max(...amounts)
    const gaps = ds.slice(1).map((d,i) => (Date.parse(d)-Date.parse(ds[i]))/86400000).filter(n => n > 0)
    const gap = gaps.length ? median(gaps) : 0
    const cadence: BankCadence = !gap ? 'einmalig' : gap <= 45 ? 'monatlich' : gap <= 135 ? 'quartalsweise' : gap <= 400 ? 'jährlich' : 'unregelmaessig'
    const type: BankGroupType = b.incoming ? 'einzahlung' : /privatentnahme|umbuchung|eigenübertrag/i.test(b.name) ? 'umbuchung_entnahme' : b.card ? 'karten_sammel' : authority.test(b.name) ? 'steuer_termin' : months >= 3 ? 'wiederkehrend' : 'einmalig'
    const stable = b.incoming ? null : max <= min * 1.3, typical = rund(median(amounts))
    const month_amounts: Record<string,number[]> = {}
    for (const t of b.tx) if (t.date) { const y=t.date.slice(2,4), m=Number(t.date.slice(5,7))-1; month_amounts[y] ??= Array(Math.max(...ds.filter(d => d.slice(2,4) === y).map(d => Number(d.slice(5,7))))).fill(0); month_amounts[y][m] = rund(month_amounts[y][m] + Math.abs(t.amount)) }
    groups.push({ month_amounts, name:b.name, iban:b.iban, type, cadence, stable, occurrences:b.tx.length, months,
      amount_typical:typical, amount_min:min, amount_max:max,
      amount_monthly: type === 'wiederkehrend' ? rund(typical / (cadence === 'quartalsweise' ? 3 : cadence === 'jährlich' ? 12 : 1)) : typical,
      total:rund(b.tx.reduce((s,t) => s+t.amount,0)), confidence: months >= 6 && b.tx.length >= 6 && stable && cadence === 'monatlich' ? 'hoch' : months >= 3 ? 'mittel' : 'niedrig',
      sample_zweck:b.tx[0].zweck, first_date:ds[0] ?? null, last_date:ds[ds.length-1] ?? null,
      transactions:[...b.tx].sort((a,c) => (c.date ?? '').localeCompare(a.date ?? '')).slice(0,60) })
  }
  dates.sort(); const months_covered = new Set(dates.map(d => d.slice(0,7))).size
  if (skipped) warnings.push(`${skipped} Zeilen ohne lesbaren Betrag wurden übersprungen.`)
  if (ambiguous) warnings.push(`${ambiguous} Beträge mit mehrdeutigem Punkt wurden als Tausender gelesen. Bitte prüfen.`)
  if (months_covered < 12) warnings.push(`Teilzeitraum: ${months_covered} Monate. Keine Hochrechnung aufs Volljahr.`)
  if (!incoming_count || !outgoing_count) warnings.push('Nur eine Zahlungsrichtung erkannt. Vorzeichen und Soll/Haben prüfen.')
  warnings.push('Eigene Konten und Privatentnahmen selbst prüfen. Es sind keine Kontoinhaber hinterlegt.')
  if (groups.length > 400) throw new Error('Mehr als 400 Empfängergruppen. Bitte Zeitraum eingrenzen.')
  groups.sort((a,b) => Number(a.type === 'einzahlung')-Number(b.type === 'einzahlung') || Math.abs(b.total)-Math.abs(a.total))
  return { kind:'bank', groups, warnings, months_covered, period_from:dates[0] ?? null, period_to:dates[dates.length-1] ?? null,
    incoming_count,outgoing_count,incoming_sum:rund(incoming_sum),outgoing_sum:rund(outgoing_sum) }
}
export function importVorschau(text: string, filename: string, existing: Record<string,unknown>[], firm: boolean): ImportPreviewResponse {
  const data = csvLesen(text), header = data.shift()?.map(norm) ?? []
  const ni = header.findIndex(s => /^(name|bezeichnung|posten)$/.test(s)), ai = header.findIndex(s => /^(betrag|amount|monatsbetrag)$/.test(s)), ci = header.findIndex(s => /^(kategorie|category)$/.test(s))
  if (ni < 0 || ai < 0) throw new Error('CSV braucht die Spalten Name und Betrag (Monatsbetrag).')
  if (data.length > 2000) throw new Error('Höchstens 2.000 Kostenzeilen pro Datei.')
  const seen = new Set<string>()
  const rows = data.map((r,i) => {
    const name = r[ni]?.trim(), amount = betrag(r[ai] ?? ''), category = r[ci] ?? ''
    if (!name || name.length > 80 || amount < 0) throw new Error(`Ungültige Kostenzeile ${i+2}`)
    const key = norm(name) + (firm ? '|' + category : '')
    if (seen.has(key)) throw new Error(`Doppelte Position in der Datei: ${name}`)
    seen.add(key)
    return { name, amount, category, vst:false, once:false,
      row_status: existing.some(r => norm(String(r.name)) === norm(name) && (!firm || r.category === category)) ? 'duplicate' as const : 'new' as const }
  })
  const duplicate = rows.filter(r => r.row_status === 'duplicate').length
  return { rows, filename, warnings:['Beträge sind Monatswerte. Vorsteuer und Firma/Privat bitte selbst prüfen.'], counts:{ total:rows.length, new:rows.length-duplicate, duplicate }, source_format:'csv', source_kind:'upload' }
}
