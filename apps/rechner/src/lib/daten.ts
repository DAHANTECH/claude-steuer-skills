import { PREFIX, lesen } from './storage'
import { DEFAULT_SETTING, leereIst } from './api/client'
import { grundwerte } from '../pages/jahresendrechner/hilfen'
import { DEFAULT_KERN_INPUT } from '../pages/calculator/kernView'
import { PLANJAHR_MAX, PLANJAHR_MIN } from './tax/estimate2026'
export interface Kosten { name: string; betrag: number; turnus: 'monatlich' | 'vierteljährlich' | 'jährlich' | 'einmalig'; vorsteuer: boolean }
export interface Vorbelegung {
  jahr?: number; gewinn_vorjahr?: number; gewinn_bisher?: number; familienstand?: string; zusammenveranlagung?: boolean;
  kinder?: number; kirchensteuer?: boolean; bundesland?: string; gewerbesteuer_hebesatz?: number;
  fixkosten_firma?: Kosten[]; fixkosten_privat?: Kosten[]
}
function objekt(v: unknown): v is Record<string, unknown> { return !!v && typeof v === 'object' && !Array.isArray(v) }
function sicher(v: unknown): void {
  if (typeof v === 'number' && !Number.isFinite(v)) throw new Error('Ungültige Zahl')
  if (v && typeof v === 'object') for (const [k,w] of Object.entries(v)) {
    if (['__proto__','constructor','prototype'].includes(k)) throw new Error('Ungültiger Schlüssel')
    sicher(w)
  }
}
export function prüfeVorbelegung(v: unknown): Vorbelegung {
  if (!objekt(v)) throw new Error('Vorbelegung muss ein Objekt sein.')
  sicher(v)
  const allowed = ['jahr','gewinn_vorjahr','gewinn_bisher','familienstand','zusammenveranlagung','kinder','kirchensteuer','bundesland','gewerbesteuer_hebesatz','fixkosten_firma','fixkosten_privat']
  for (const key of Object.keys(v)) if (!allowed.includes(key)) throw new Error('Unbekanntes Vorbelegungsfeld: ' + key)
  for (const key of ['jahr','gewinn_vorjahr','gewinn_bisher','kinder','gewerbesteuer_hebesatz']) {
    if (key in v && (typeof v[key] !== 'number' || !Number.isFinite(v[key]))) throw new Error('Zahl erwartet: ' + key)
  }
  if (v.jahr !== undefined && (!Number.isInteger(v.jahr) || Number(v.jahr) < PLANJAHR_MIN || Number(v.jahr) > PLANJAHR_MAX)) throw new Error(`Unterstützte Planjahre: ${PLANJAHR_MIN} bis ${PLANJAHR_MAX}.`)
  if (v.kinder !== undefined && (!Number.isInteger(v.kinder) || Number(v.kinder) < 0)) throw new Error('Ungültige Kinderzahl')
  if (v.gewerbesteuer_hebesatz !== undefined && Number(v.gewerbesteuer_hebesatz) < 0) throw new Error('Ungültiger Hebesatz')
  for (const key of ['zusammenveranlagung','kirchensteuer']) if (key in v && typeof v[key] !== 'boolean') throw new Error('Wahrheitswert erwartet: ' + key)
  for (const key of ['familienstand','bundesland']) if (key in v && typeof v[key] !== 'string') throw new Error('Text erwartet: ' + key)
  if (v.zusammenveranlagung && !['verheiratet','eingetragene_partnerschaft'].includes(String(v.familienstand))) throw new Error('Zusammenveranlagung braucht einen passenden Familienstand.')
  if (v.kirchensteuer && !v.bundesland) throw new Error('Für Kirchensteuer fehlt das Bundesland.')
  for (const key of ['fixkosten_firma','fixkosten_privat']) if (key in v) {
    if (!Array.isArray(v[key])) throw new Error('Kostenliste erwartet')
    for (const cost of v[key]) {
      if (!objekt(cost) || typeof cost.name !== 'string' || !cost.name.trim() || typeof cost.betrag !== 'number' || !Number.isFinite(cost.betrag) || cost.betrag < 0 || !['monatlich','vierteljährlich','jährlich','einmalig'].includes(String(cost.turnus)) || typeof cost.vorsteuer !== 'boolean') throw new Error('Ungültiger Kostenposten')
    }
  }
  return v as Vorbelegung
}
/** Geräteeinstellungen: keine Rechnerdaten, nicht exportiert, beim Import erhalten. */
export const GERÄTESCHLÜSSEL = [PREFIX+'theme', PREFIX+'accent', PREFIX+'agent-import-übernommen']
export function hatDaten(): boolean { return Object.keys(localStorage).some(k => k.startsWith(PREFIX) && !GERÄTESCHLÜSSEL.includes(k)) }
export function vorbelegen(raw: unknown): void {
  const v = prüfeVorbelegung(raw), jahr = v.jahr ?? 2026
  // Der Fixkostenrechner führt Monatswerte nur bis 2026; für spätere Planjahre ist 2026 die Kostenbasis.
  const kostenjahr = String(Math.min(jahr, 2026)).slice(2)
  const data = lesen<Record<string, unknown>>('daten', {})
  const ki = v.kirchensteuer === undefined ? undefined : !v.kirchensteuer ? 0 : ['Bayern','Baden-Württemberg'].includes(v.bundesland ?? '') ? 8 : 9
  const kern = { ...DEFAULT_KERN_INPUT, ...lesen('kern', {}) }
  if (v.gewinn_bisher !== undefined) kern.gewinn = v.gewinn_bisher
  if (v.zusammenveranlagung !== undefined) kern.verheiratet = v.zusammenveranlagung
  if (v.kinder !== undefined) kern.kinder = v.kinder
  if (ki !== undefined) kern.kiStSatz = ki
  if (v.gewerbesteuer_hebesatz !== undefined) kern.hebesatz = v.gewerbesteuer_hebesatz
  const setting = { ...DEFAULT_SETTING, ...(data['/breakeven/setting'] as object ?? {}), verheiratet:kern.verheiratet, kinder:kern.kinder, kist_satz:kern.kiStSatz }
  data['/breakeven/setting'] = setting
  const profile = (data['/company-profile'] as {profile?: object})?.profile ?? {}
  data['/company-profile'] = { profile: { ...profile, ...(v.bundesland !== undefined ? {bundesland:v.bundesland} : {}), ...(v.gewerbesteuer_hebesatz !== undefined ? {gewst_hebesatz:v.gewerbesteuer_hebesatz} : {}) } }
  const ist = { ...leereIst(), ...(data[`/jahresendrechner/${jahr}/ist`] as object ?? {}) }
  const plan = { ...(data[`/jahresendrechner/${jahr}`] as object ?? {}) } as Record<string, unknown>
  if (v.gewinn_bisher !== undefined) { ist.gewinnBisher = { wert:v.gewinn_bisher, quelle:'Vorbelegung', stand:null }; plan.gewinnOhneEntscheidungen = v.gewinn_bisher }
  if (v.gewerbesteuer_hebesatz !== undefined) { ist.hebesatz = { wert:v.gewerbesteuer_hebesatz, quelle:'Vorbelegung', stand:null }; plan.hebesatz = v.gewerbesteuer_hebesatz }
  data[`/jahresendrechner/${jahr}/ist`] = ist; data[`/jahresendrechner/${jahr}`] = plan
  for (const [field,path,firm] of [['fixkosten_firma','/breakeven/firm-costs',true],['fixkosten_privat','/breakeven/priv-costs',false]] as const) {
    if (!v[field]) continue
    data[path] = { items:v[field]!.map((c,position) => {
      const monthly = c.betrag / ((c.turnus === 'jährlich' || c.turnus === 'einmalig') ? 12 : c.turnus === 'vierteljährlich' ? 3 : 1)
      return { id:crypto.randomUUID(), name:c.name, position, active:true, created_at:new Date().toISOString(), updated_at:null,
        ...(firm ? { category:'', m24:0,m25:0,m26:0,['m'+kostenjahr]:monthly, once:c.turnus === 'einmalig', vst:c.vorsteuer, ctrl:'nice', mkey:'', freq_override:c.turnus === 'einmalig' ? 'once' : c.turnus === 'jährlich' ? 'jahr' : 'mon' } : { amt:c.turnus === 'einmalig' ? 0 : monthly }),
        turnus:c.turnus, betrag:c.betrag, vorsteuer:c.vorsteuer }
    }) }
  }
  // Alle Änderungen gemeinsam sichern; keine halb übernommene Vorbelegung bei vollem Speicher.
  const values = exportDaten().werte
  values[PREFIX+'daten'] = JSON.stringify(data); values[PREFIX+'kern'] = JSON.stringify(kern)
  values[PREFIX+'vorbelegung'] = JSON.stringify(v)
  values[PREFIX+'steuer-rechner.breakeven.year'] = JSON.stringify(kostenjahr)
  values[PREFIX+'steuer-rechner-app-state'] = JSON.stringify({state:{selectedYear:jahr},version:0})
  importDaten({format:'steuer-rechner',version:1,werte:values})
}
export function exportDaten() {
  const werte: Record<string,string> = {}
  for (let i=0;i<localStorage.length;i++) { const k=localStorage.key(i)!; if (k.startsWith(PREFIX) && !GERÄTESCHLÜSSEL.includes(k)) werte[k]=localStorage.getItem(k)! }
  return { format:'steuer-rechner', version:1, werte }
}
export function importDaten(raw: unknown): void {
  if (!objekt(raw) || raw.format !== 'steuer-rechner' || raw.version !== 1 || !objekt(raw.werte)) throw new Error('Kein unterstützter Rechner-Export (Version 1).')
  sicher(raw)
  const next = Object.fromEntries(Object.entries(raw.werte).filter(([k]) => !GERÄTESCHLÜSSEL.includes(k)))
  for (const [k,v] of Object.entries(next)) {
    if (!k.startsWith(PREFIX) || typeof v !== 'string') throw new Error('Ungültiger Speichereintrag')
    if (v.length > 10_000_000) throw new Error('Speichereintrag zu groß')
    try { sicher(JSON.parse(v)) } catch { if ([PREFIX+'daten',PREFIX+'kern',PREFIX+'vorbelegung'].includes(k)) throw new Error('Ungültige JSON-Daten') }
  }
  if (next[PREFIX+'daten']) {
    const state = JSON.parse(String(next[PREFIX+'daten']))
    if (!objekt(state)) throw new Error('Ungültiger Datenbestand')
    for (const [k,v] of Object.entries(state)) {
      if (!/^\/(company-profile|budget-items|budget-setting|breakeven\/(setting|firm-costs|priv-costs)(\/import\/last)?|jahresendrechner\/\d{4}(\/ist)?)$/.test(k)) throw new Error('Unbekannter Datenpfad')
      if (v !== null && !objekt(v)) throw new Error('Ungültige Datenstruktur')
      if (/costs$|budget-items$/.test(k) && (!objekt(v) || !Array.isArray(v.items) || v.items.some(r => !objekt(r) || typeof r.id !== 'string'))) throw new Error('Ungültige Kostenliste')
      if (objekt(v) && /costs$|budget-items$/.test(k)) {
        const ids = new Set<string>()
        for (const row of v.items as Record<string,unknown>[]) {
          if (ids.has(String(row.id))) throw new Error('Doppelte Positions-ID')
          ids.add(String(row.id))
          const required = k.endsWith('firm-costs') ? ['name','category','active','once','vst','ctrl','freq_override','m24','m25','m26'] : k.endsWith('priv-costs') ? ['name','active','amt'] : ['label','amount']
          for (const field of required) if (!(field in row)) throw new Error('Unvollständige Position: '+field)
          for (const field of ['m24','m25','m26','amt','amount']) if (field in row && (typeof row[field] !== 'number' || Number(row[field]) < 0)) throw new Error('Ungültiger Kostenbetrag')
          for (const field of ['name','label','category']) if (field in row && typeof row[field] !== 'string') throw new Error('Ungültige Bezeichnung')
          for (const field of ['active','once','vst']) if (field in row && typeof row[field] !== 'boolean') throw new Error('Ungültiger Schalter')
          if (row.freq_override !== undefined && !['','mon','jahr','once'].includes(String(row.freq_override))) throw new Error('Ungültiger Rhythmus')
          if (row.month_amounts !== undefined && (!objekt(row.month_amounts) || Object.entries(row.month_amounts).some(([y,a]) => !/^\d{2}$/.test(y) || !Array.isArray(a) || a.length > 12 || a.some(n => typeof n !== 'number' || n < 0)))) throw new Error('Ungültige Monatsreihe')
        }
      }
      if (k.endsWith('/ist')) {
        if (!objekt(v)) throw new Error('Ist-Werte fehlen')
        for (const field of Object.keys(leereIst())) {
          const entry=v[field]
          if (!objekt(entry) || !('wert' in entry) || typeof entry.quelle !== 'string' || (entry.stand !== null && typeof entry.stand !== 'string')) throw new Error('Ungültiger Ist-Wert: '+field)
          if (field === 'vorauszahlungenFolgejahr') {
            if (entry.wert !== null && (!objekt(entry.wert) || ['gewstQuartal','estQuartal','ustSondervorauszahlung'].some(f => (entry.wert as Record<string,unknown>)[f] !== null && typeof (entry.wert as Record<string,unknown>)[f] !== 'number'))) throw new Error('Ungültige Vorauszahlungen')
          } else if (entry.wert !== null && typeof entry.wert !== 'number') throw new Error('Ungültiger Ist-Betrag')
        }
      }
      if (k === '/breakeven/setting') {
        if (!objekt(v)) throw new Error('Einstellungen fehlen')
        for (const [field,original] of Object.entries(DEFAULT_SETTING)) if (typeof v[field] !== typeof original) throw new Error('Ungültige Einstellung: '+field)
        if (!['netto','brutto'].includes(String(v.ust_mode))) throw new Error('Ungültiger Umsatzmodus')
      }
      if (objekt(v) && /^\/jahresendrechner\/\d{4}$/.test(k)) {
        const basis=grundwerte(Number(k.split('/')[2]))
        for (const [field,value] of Object.entries(v)) {
          const original=(basis as unknown as Record<string,unknown>)[field]
          if (original !== undefined && original !== null && typeof value !== typeof original) throw new Error('Ungültiges Planfeld: '+field)
        }
        if (v.positionen !== undefined && (!Array.isArray(v.positionen) || v.positionen.some(p => !objekt(p) || typeof p.betrag !== 'number' || typeof p.name !== 'string' || !['ware','ausgabe','vorsorge','privat'].includes(String(p.art))))) throw new Error('Ungültige Planpositionen')
        for (const field of ['vergütung','vorauszahlungenFolgejahr']) if (v[field] !== undefined) {
          if (!objekt(v[field]) || Object.keys(basis[field as 'vergütung' | 'vorauszahlungenFolgejahr']).some(f => typeof (v[field] as Record<string,unknown>)[f] !== 'number')) throw new Error('Unvollständiges Planfeld: '+field)
        }
      }

    }
  }
  if (next[PREFIX+'kern']) {
    const kern=JSON.parse(String(next[PREFIX+'kern']))
    if (!objekt(kern)) throw new Error('Ungültige Finanzrechnerdaten')
    for (const [k,v] of Object.entries(kern)) if (k in DEFAULT_KERN_INPUT && typeof v !== typeof DEFAULT_KERN_INPUT[k as keyof typeof DEFAULT_KERN_INPUT]) throw new Error('Ungültiges Finanzrechnerfeld: '+k)
    if (!['eu','gmbh'].includes(String(kern.rechtsform))) throw new Error('Ungültige Rechtsform')
  }
  const old = exportDaten().werte
  try {
    for (const k of Object.keys(old)) localStorage.removeItem(k)
    for (const [k,v] of Object.entries(next)) localStorage.setItem(k,v as string)
  } catch (e) {
    for (const k of Object.keys(next)) localStorage.removeItem(k)
    for (const [k,v] of Object.entries(old)) localStorage.setItem(k,v)
    throw e
  }
}
export async function ladeVorbelegung(): Promise<Vorbelegung | null> {
  const r = await fetch('./vorbelegung.json', { cache:'no-store' })
  if (r.status === 404) return null
  if (!r.ok) throw new Error('Vorbelegung konnte nicht geladen werden.')
  return prüfeVorbelegung(await r.json())
}
