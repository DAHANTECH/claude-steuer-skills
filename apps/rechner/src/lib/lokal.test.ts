import { readFileSync } from 'node:fs'
import { firmYearSum } from './breakeven/engine'
import { beforeEach, expect, it, vi } from 'vitest'
import { apiClient, lokal } from './api/client'
import { PREFIX, appStorage } from './storage'
import { exportDaten, importDaten, vorbelegen, hatDaten, prüfeVorbelegung, ladeVorbelegung } from './daten'
import { bankAnalyse, betrag, csvLesen, importVorschau } from './bankImport'
import { costJumps } from './breakeven/costJumps'
import type { FirmCost, BankAnalysis } from './api/breakeven'
function speicher() {
  const data: Record<string,string> = {}
  return new Proxy(data,{get(t,k) {
    if(k==='getItem') return (s:string) => t[s] ?? null
    if(k==='setItem') return (s:string,v:string) => {t[s]=String(v)}
    if(k==='removeItem') return (s:string) => {delete t[s]}
    if(k==='key') return (i:number) => Object.keys(t)[i] ?? null
    if(k==='length') return Object.keys(t).length
    return t[k as string]
  }})
}
beforeEach(() => {vi.restoreAllMocks();vi.stubGlobal('localStorage',speicher())})
it('speichert getrennt, roundtrip mit Export/Import und lässt fremde Schlüssel unberührt', () => {
  localStorage.setItem('fremd','bleibt');appStorage.setItem('ansicht','1')
  const e=exportDaten();expect(e.werte).toEqual({[PREFIX+'ansicht']:'1'})
  appStorage.setItem('ansicht','2');importDaten(e)
  expect(appStorage.getItem('ansicht')).toBe('1');expect(localStorage.getItem('fremd')).toBe('bleibt')
  expect(() => importDaten({...e,werte:{fremd:'kaputt'}})).toThrow()
  expect(localStorage.getItem('fremd')).toBe('bleibt')
})
it('weist fehlerhaften Import vor dem Schreiben zurück', () => {
  appStorage.setItem('ansicht','1')
  for(const raw of [{}, {format:'steuer-rechner',version:2,werte:{}}, {format:'steuer-rechner',version:1,werte:{[PREFIX+'daten']:'[]'}},JSON.parse('{"format":"steuer-rechner","version":1,"werte":{"__proto__":{}}}')]) expect(() => importDaten(raw)).toThrow()
  expect(appStorage.getItem('ansicht')).toBe('1')
})
it('CRUD, fokussierte Flags und Reihenfolge arbeiten lokal', async () => {
  const {item:a}=await apiClient.post<{item:FirmCost}>('/breakeven/firm-costs',{name:'Miete',m26:73,category:'Raum'})
  const {item:b}=await apiClient.post<{item:FirmCost}>('/breakeven/firm-costs',{name:'Software',m26:37,category:'Software'})
  await apiClient.patch(`/breakeven/firm-costs/${a.id}/vst`,{vst:true})
  await apiClient.put(`/breakeven/firm-costs/${a.id}`,{m26:79})
  await apiClient.post('/breakeven/firm-costs/reorder',{ids:[b.id,a.id]})
  const {items}=await apiClient.get<{items:FirmCost[]}>('/breakeven/firm-costs')
  expect(items.map(i => i.id)).toEqual([b.id,a.id]);expect(items[1].vst).toBe(true)
  await apiClient.patch('/breakeven/firm-costs/active',{ids:[a.id],active:false})
  await apiClient.delete(`/breakeven/firm-costs/${b.id}`)
  expect((await apiClient.get<{items:FirmCost[]}>('/breakeven/firm-costs')).items).toHaveLength(1)
})
it('schützt Jahresendpläne vor veralteten Revisionen', async () => {
  const path='/jahresendrechner/2026'
  expect(await apiClient.get(path)).toBeNull()
  expect(await apiClient.put(path,{revision:0,gewinnOhneEntscheidungen:73})).toMatchObject({revision:1})
  await expect(apiClient.put(path,{revision:0})).rejects.toThrow()
  expect(await apiClient.get(path)).toMatchObject({gewinnOhneEntscheidungen:73})
})
it('Vorbelegung übernimmt belegte Felder und rechnet Jahreskosten auf Monate um', () => {
  expect(hatDaten()).toBe(false)
  vorbelegen({jahr:2026,gewinn_bisher:7312.45,familienstand:'verheiratet',zusammenveranlagung:true,kinder:1,kirchensteuer:false,fixkosten_firma:[{name:'Versicherung',betrag:876,turnus:'jährlich',vorsteuer:false}]})
  const {items}=lokal('GET','/breakeven/firm-costs') as {items:FirmCost[]}
  expect(items[0]).toMatchObject({m26:73,freq_override:'jahr'})
  expect(JSON.parse(appStorage.getItem('kern')!)).toMatchObject({gewinn:7312.45,verheiratet:true,kiStSatz:0})
  expect(lokal('GET','/jahresendrechner/2026')).toMatchObject({gewinnOhneEntscheidungen:7312.45})
  expect(hatDaten()).toBe(true)
  expect(() => prüfeVorbelegung({gewinn_bisher:'unbekannt'})).toThrow()
})
it('fehlende optionale Datei bleibt leer, defekte Vorbelegung wird gemeldet', async () => {
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:404}))
  expect(await ladeVorbelegung()).toBeNull()
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:200,ok:true,json:async () => ({kinder:-1})}))
  await expect(ladeVorbelegung()).rejects.toThrow()
})
it('CSV liest Anführungszeichen, Zeilenumbrüche und deutsche Zahlen', () => {
  expect(csvLesen('Name;Betrag\n"Miete; Halle";"1.073,25"')).toEqual([['Name','Betrag'],['Miete; Halle','1.073,25']])
  expect(betrag('1.073,25')).toBe(1073.25);expect(() => betrag('NaN')).toThrow()
  expect(() => csvLesen('"offen')).toThrow()
  const preview=importVorschau('Name;Betrag\nMiete;73','kosten.txt',[{name:'Miete',category:''}],true)
  expect(preview.counts).toEqual({total:1,new:0,duplicate:1})
  expect(() => importVorschau('Name;Betrag\nMiete;73\nMiete;73','kosten.txt',[],true)).toThrow()
})
it('Bankanalyse trennt Steuer, Einnahmen und wiederkehrende Ausgaben und erhält Monatsdaten', () => {
  const csv='Buchungsdatum;Empfänger;Verwendungszweck;Betrag\n'+[
    '01.01.2026;Software-Abo;Abo;-37,00','01.02.2026;Software-Abo;Abo;-37,00','01.03.2026;Software-Abo;Abo;-37,00','01.04.2026;Software-Abo;Abo;-111,00',
    '01.02.2026;Finanzamt;Vorauszahlung;-281,00','02.02.2026;Kunde;Rechnung;917,00',
  ].join('\n')
  const b=bankAnalyse(csv) as BankAnalysis
  expect(b.outgoing_count).toBe(5);expect(b.incoming_sum).toBe(917)
  expect(b.groups.find(g=>g.name==='Finanzamt')?.type).toBe('steuer_termin')
  const g=b.groups.find(g=>g.name==='Software-Abo')!
  expect(g.type).toBe('wiederkehrend');expect(g.month_amounts?.['26']).toEqual([37,37,37,111])
  lokal('POST','/breakeven/firm-costs/import/commit',{target_year:'26',source_format:'csv',filename:'erfunden.txt',rows:[{name:g.name,amount:g.amount_monthly,month_amounts:g.month_amounts}]})
  const {items}=lokal('GET','/breakeven/firm-costs') as {items:FirmCost[]}
  expect(costJumps(items,40)).toHaveLength(1)
})
it('Bankimport schreibt erst nach Bestätigung und wiederholter Import aktualisiert', () => {
  const data={target_year:'26',filename:'kosten.txt',rows:[{name:'Miete',category:'Raum',amount:73}]}
  expect(lokal('POST','/breakeven/firm-costs/import/commit',data)).toMatchObject({inserted:1,updated:0})
  expect(lokal('POST','/breakeven/firm-costs/import/commit',data)).toMatchObject({inserted:0,updated:1})
  expect(lokal('POST','/breakeven/import/classify',{rows:[{name:'Software'}]})).toMatchObject({used_ki:false,suggestions:[{target:'priv'}]})
})
it('weist unvollständige Ist-Daten und ungültige Einstellungen im JSON-Import zurück', () => {
  for (const state of [{'/jahresendrechner/2026/ist':{}},{'/breakeven/setting':{marge_pct:'falsch'}},{'/jahresendrechner/2026':{vergütung:{}}}]) {
    expect(() => importDaten({format:'steuer-rechner',version:1,werte:{[PREFIX+'daten']:JSON.stringify(state)}})).toThrow()
  }
  expect(hatDaten()).toBe(false)
})
it('erkennt Bank-CSV auch mit Vorspann und verhindert falsche Wiederkehr bei ungültigen Daten', () => {
  const b=bankAnalyse('Kontobewegungen\nBuchungstag;Empfänger;Verwendungszweck;Betrag\n31.02.2026;Software;Abo;-37,00\n01.03.2026;Software;Abo;-37,00') as BankAnalysis
  expect(b.kind).toBe('bank');expect(b.groups[0].type).toBe('einmalig')
  expect(b.months_covered).toBe(1)
})

it('verteilt einmalige Firmenkosten auf zwölf Monate ohne den Jahresbetrag zu vervielfachen', () => {
  vorbelegen({jahr:2026,fixkosten_firma:[{name:'Ausstattung',betrag:2400,turnus:'einmalig',vorsteuer:false}]})
  const {items}=lokal('GET','/breakeven/firm-costs') as {items:FirmCost[]}
  expect(items[0]).toMatchObject({m26:200,once:true,freq_override:'once'})
  expect(firmYearSum(items,'26') * 12).toBe(2400)
})
it('Vorbelegung für Planjahr 2027 nutzt die Monatswerte 2026 als Kostenbasis', () => {
  vorbelegen({jahr:2027,fixkosten_firma:[{name:'Versicherung',betrag:1200,turnus:'jährlich',vorsteuer:false}]})
  const {items}=lokal('GET','/breakeven/firm-costs') as {items:FirmCost[]}
  expect(items[0]).toMatchObject({m26:100})
  expect(localStorage.getItem(PREFIX+'steuer-rechner.breakeven.year')).toBe('"26"')
  expect(()=>vorbelegen({jahr:2028})).toThrow('Unterstützte Planjahre: 2024 bis 2027.')
})
it('begrenzt das anfängliche Planjahr auf die angebotenen Jahre', async () => {
  vi.useFakeTimers()
  try {
    for (const [jahr,erwartet] of [[2023,2024],[2025,2025],[2026,2026],[2027,2027],[2028,2027]]) {
      vi.setSystemTime(new Date(jahr,0,1))
      vi.resetModules()
      const {useAppStore}=await import('../app/store/appStore')
      expect(useAppStore.getState().selectedYear).toBe(erwartet)
    }
  } finally { vi.useRealTimers() }
})
it('erhält Bankmonatsreihen außerhalb der Planjahre bei Export, Import und Vorbelegung', () => {
  const analyse=bankAnalyse('Buchungsdatum;Empfänger;Verwendungszweck;Betrag\n01.01.2023;Versicherung;Beitrag;-40,00\n01.01.2027;Versicherung;Beitrag;-40,00') as BankAnalysis
  const gruppe=analyse.groups.find(g=>g.name==='Versicherung')!
  expect(gruppe.month_amounts).toEqual({'23':[40],'27':[40]})
  for (const art of ['firm','priv']) {
    lokal('POST',`/breakeven/${art}-costs/import/commit`,{target_year:'26',rows:[{name:gruppe.name,amount:gruppe.amount_monthly,month_amounts:gruppe.month_amounts}]})
  }
  const exportiert=exportDaten()
  importDaten(exportiert)
  expect(exportDaten()).toEqual(exportiert)
  vorbelegen({kinder:0})
  for (const art of ['firm','priv']) {
    expect(lokal('GET',`/breakeven/${art}-costs`)).toMatchObject({items:[{month_amounts:{'23':[40],'27':[40]}}]})
  }
  const ungültig=exportDaten()
  const daten=JSON.parse(ungültig.werte[PREFIX+'daten'])
  daten['/breakeven/firm-costs'].items[0].month_amounts={'2027':[40]}
  ungültig.werte[PREFIX+'daten']=JSON.stringify(daten)
  expect(()=>importDaten(ungültig)).toThrow('Ungültige Monatsreihe')
})
it('verwendet neutrale neue Platzhalter für Kosten und Gewinn', () => {
  const quelle=(pfad:string)=>readFileSync(new URL(pfad,import.meta.url),'utf-8')
  expect(quelle('../pages/breakeven/FirmCostList.tsx')).toContain('placeholder="+ Firmen-Posten (z. B. Software-Abo)"')
  expect(quelle('../pages/breakeven/PrivCostList.tsx')).toContain('placeholder="+ Privaten Posten hinzufügen (z. B. Versicherung)"')
  const kern=quelle('../pages/calculator/KernRechner.tsx')
  expect(kern).toContain('placeholder="96.000"')
  expect(kern).toContain('placeholder="8.000"')
})

it('exportiert Geräteeinstellungen nicht und erhält sie beim Import', () => {
  localStorage.setItem(PREFIX+'theme', 'dark')
  localStorage.setItem(PREFIX+'daten', '{}')
  expect(Object.keys(exportDaten().werte)).not.toContain(PREFIX+'theme')
  importDaten({format:'steuer-rechner',version:1,werte:{[PREFIX+'theme']:'light',[PREFIX+'daten']:'{}'}})
  expect(localStorage.getItem(PREFIX+'theme')).toBe('dark')
  localStorage.removeItem(PREFIX+'theme')
})
it('zählt reine Darstellungseinstellungen nicht als Rechnerdaten', () => {
  localStorage.setItem(PREFIX+'theme', 'dark')
  localStorage.setItem(PREFIX+'accent', 'teal')
  expect(hatDaten()).toBe(false)
  localStorage.setItem(PREFIX+'daten', '{}')
  expect(hatDaten()).toBe(true)
})
