/** Ausschließlich erfundene Beispieldaten für die Erstbefüllung und Referenzansicht. */
export type CostCtrl = 'pflicht' | 'delivery' | 'revenue' | 'nice'

/** Eine Roh-Definition aus FIRM_VAL: [name, kat, m24, m25, m26, active, ctrl]. */
export interface FirmDef {
  name: string
  cat: string
  m24: number
  m25: number
  m26: number
  active: boolean
  ctrl: CostCtrl
}

/** Monats-Matrix je Anbieter: m25 = [Jan..Dez] (12), m26 = [Jan..Jun] (6). */
export interface FirmMonthly {
  m25: number[]
  m26: number[]
}

export const MON = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']

export const FIRM_VAL: FirmDef[] = []

export const PRIV_SEED: Array<[string, number]> = []

export const FIRM_LAST: Record<string, string> = {}

export const PRIV_LAST: Record<string, string> = {}

export const FIRM_MONTHLY: Record<string, FirmMonthly> = {}

export const FIRM_VST: Record<string, boolean> = {}

export const FIRM_BUDGET: Record<string, boolean> = {}

export const FIRM_INFO: Record<string, string> = {}

/** Seed-Objekt je Firmenposten. */
export interface FirmSeed {
  name: string
  cat: string
  m24: number
  m25: number
  m26: number
  active: boolean
  last: string
  once: boolean
  mkey: string
  vst: boolean
  ctrl: CostCtrl
}

/** Default-Firmenliste (Seed). */
export function defFirm(): FirmSeed[] {
  return FIRM_VAL.map((x) => ({
    name: x.name, cat: x.cat, m24: x.m24, m25: x.m25, m26: x.m26,
    active: x.active, last: FIRM_LAST[x.name] || '', once: false,
    mkey: x.name, vst: FIRM_VST[x.name] === true, ctrl: x.ctrl,
  }))
}

export interface PrivSeed {
  name: string
  amt: number
  active: boolean
  last: string
}

/** Default-Privatliste (Seed). */
export function defPriv(): PrivSeed[] {
  return PRIV_SEED.map((x) => ({ name: x[0], amt: x[1], active: true, last: PRIV_LAST[x[0]] || '' }))
}
