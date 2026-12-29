import { lesen, schreiben } from '../storage'
import { importVorschau, bankAnalyse } from '../bankImport'
import type { JahresendIst } from './jahresendrechner'
export const isDemo = false
export const DEFAULT_SETTING = { marge_pct: 0, wunsch_mon: 0, verheiratet: false, kinder: 0, kist_satz: 0, soli_on: true, ust_satz: 19, ust_mode: 'netto' }
type Row = Record<string, unknown> & { id: string }
type State = Record<string, unknown>
const jetzt = () => new Date().toISOString()
export function leereIst(): JahresendIst {
  const wert = () => ({ wert: null, quelle: 'Keine importierten Angaben', stand: null })
  return { kontostand: wert(), gewinnBisher: wert(), vorauszahlungenEst: wert(), vorauszahlungenGewst: wert(), hebesatz: wert(), ueberschussRuhigMonat: wert(), vorauszahlungenFolgejahr: wert() }
}
function startwert(path: string): unknown {
  if (path === '/company-profile') return { profile: null }
  if (path === '/breakeven/setting') return DEFAULT_SETTING
  if (path === '/budget-setting') return { manual_income: null }
  if (path.endsWith('/import/last')) return { last_import: null }
  if (path.endsWith('/ist')) return leereIst()
  if (path.startsWith('/jahresendrechner/')) return null
  if (['/breakeven/firm-costs','/breakeven/priv-costs','/budget-items'].includes(path)) return { items: [] }
  throw new Error('Unbekannter lokaler Datenpfad: ' + path)
}
function record(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Objekt erwartet')
  return value as Record<string, unknown>
}
function zeile(body: Record<string, unknown>, position: number): Row {
  return { active: true, once: false, vst: false, ctrl: 'nice', freq_override: '', mkey: '', m24: 0, m25: 0, m26: 0,
    ...body, id: crypto.randomUUID(), position, created_at: jetzt(), updated_at: null }
}
export function lokal(method: string, path: string, payload?: unknown): unknown {
  const state = lesen<State>('daten', {})
  const get = (p: string) => state[p] ?? startwert(p)
  if (method === 'GET') return get(path)
  const body = record(payload ?? {})
  let result: unknown
  if (path === '/breakeven/import/classify') {
    return { used_ki: false, suggestions: (body.rows as {name: string}[]).map(r => ({ name: r.name, target: 'priv', category: '', source: 'default' })) }
  }
  if (path === '/breakeven/reset') {
    state['/breakeven/firm-costs'] = { items: [] }; state['/breakeven/priv-costs'] = { items: [] }
    state['/breakeven/firm-costs/import/last'] = { last_import: null }; state['/breakeven/priv-costs/import/last'] = { last_import: null }
    result = { firm: 0, priv: 0 }
  } else if (path === '/company-profile') {
    result = { profile: { ...record((get(path) as {profile: unknown}).profile ?? {}), ...body } }; state[path] = result
  } else if (path === '/breakeven/setting' || path === '/budget-setting') {
    result = { ...record(get(path)), ...body }; state[path] = result
  } else if (/^\/jahresendrechner\/\d{4}(\/ist)?$/.test(path)) {
    if (path.endsWith('/ist')) result = body
    else {
      const old = get(path) as {revision?: number} | null
      if ((old?.revision ?? 0) !== (body.revision ?? 0)) throw Object.assign(new Error('Plan wurde geändert. Bitte neu laden.'), {status:409})
      result = { ...body, revision: (old?.revision ?? 0) + 1 }
    }
    state[path] = result
  } else {
    const match = path.match(/^(\/breakeven\/(firm-costs|priv-costs)|\/budget-items)(?:\/(.*))?$/)
    if (!match) throw new Error('Dieser Vorgang steht lokal nicht zur Verfügung.')
    const base = match[1], rest = match[3] ?? '', firm = match[2] === 'firm-costs'
    let items = [...(get(base) as {items: Row[]}).items]
    if (rest === 'seed') {
      const seeded = items.length === 0
      if (seeded) items = (body.items as Record<string, unknown>[]).map(zeile)
      result = { seeded, count: items.length }
    } else if (rest === 'active') {
      const ids = body.ids as string[]
      items = items.map(r => ids.includes(r.id) ? { ...r, active: body.active } : r)
      result = { updated: ids.length }
    } else if (rest === 'reorder') {
      const ids = body.ids as string[]
      if (ids.length !== items.length || new Set(ids).size !== items.length || ids.some(id => !items.some(r => r.id === id))) throw new Error('Ungültige Reihenfolge')
      items = ids.map((id, position) => ({ ...items.find(r => r.id === id)!, position }))
      result = { updated: items.length }
    } else if (rest === 'import/commit') {
      let inserted = 0, updated = 0
      for (const raw of body.rows as Record<string, unknown>[]) {
        if (typeof raw.name !== 'string' || !raw.name.trim() || typeof raw.amount !== 'number' || !Number.isFinite(raw.amount) || raw.amount < 0) throw new Error('Ungültige Importzeile')
        const name = raw.name.trim(), category = String(raw.category ?? '')
        const index = items.findIndex(r => String(r.name).toLocaleLowerCase() === name.toLocaleLowerCase() && (!firm || r.category === category))
        const patch = firm ? { name, category, ['m' + body.target_year]: raw.amount, vst: !!raw.vst, once: !!raw.once } : { name, amt: raw.amount }
        if (raw.month_amounts) Object.assign(patch, {month_amounts:raw.month_amounts})
        if (index >= 0) { items[index] = { ...items[index], ...patch, updated_at: jetzt() }; updated++ }
        else { items.push(zeile(patch, items.length)); inserted++ }
      }
      const log = { id: crypto.randomUUID(), list_kind: firm ? 'firm' : 'priv', source_format: body.source_format,
        source_kind: 'upload', filename: body.filename, target_year: body.target_year ?? body.audit_year,
        inserted_count: inserted, updated_count: updated, committed_at: jetzt() }
      state[base + '/import/last'] = { last_import: log }
      result = { inserted, updated, last_import: log }
    } else if (!rest && method === 'POST') {
      const item = zeile(body, items.length); items.push(item); result = { item }
    } else {
      const [id, flag] = rest.split('/')
      const index = items.findIndex(r => r.id === id)
      if (index < 0) throw new Error('Position nicht gefunden')
      if (method === 'DELETE') { items.splice(index, 1); result = { deleted: true } }
      else {
        items[index] = { ...items[index], ...body, ...(flag === 'freq' ? { once: false } : {}), updated_at: jetzt() }
        result = { item: items[index] }
      }
    }
    state[base] = { items }
  }
  schreiben('daten', state)
  return result
}
export const apiClient = {
  async get<T>(path: string, _signal?: AbortSignal): Promise<T> { return lokal('GET', path) as T },
  async post<T>(path: string, body: unknown): Promise<T> { return lokal('POST', path, body) as T },
  async put<T>(path: string, body: unknown): Promise<T> { return lokal('PUT', path, body) as T },
  async patch<T>(path: string, body: unknown): Promise<T> { return lokal('PATCH', path, body) as T },
  async delete<T>(path: string): Promise<T> { return lokal('DELETE', path) as T },
  async upload<T>(path: string, form: FormData): Promise<T> {
    const file = form.get('file') as File
    if (!file || !/\.(csv|txt)$/i.test(file.name)) throw new Error('Bitte eine CSV-Datei wählen.')
    if (file.size > 10 * 1024 * 1024) throw new Error('Datei ist größer als 10 MB.')
    const bytes=await file.arrayBuffer()
    let text=new TextDecoder('utf-8').decode(bytes)
    if (text.includes('\uFFFD')) text=new TextDecoder('windows-1252').decode(bytes)
    if (path === '/breakeven/import/bank/analyze') return bankAnalyse(text) as T
    const base = path.split('/import/')[0]
    const existing = lokal('GET', base) as {items: Row[]}
    return importVorschau(text, file.name, existing.items, base.includes('firm-costs')) as T
  },
}
