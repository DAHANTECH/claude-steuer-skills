import React, { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter, NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Jahresende from './pages/jahresendrechner'
import Rechtsform from './pages/calculator'
import Fixkosten from './pages/breakeven'
import { exportDaten, importDaten, hatDaten, ladeVorbelegung, vorbelegen, type Vorbelegung } from './lib/daten'
import { useAppStore } from './app/store/appStore'
import { PLANJAHRE, setzeTarifjahr } from './lib/tax/estimate2026'
import './styles/globals.css'
const query = new QueryClient({defaultOptions:{queries:{retry:false,refetchOnWindowFocus:false}}})
function App({angebot,hinweis}: {angebot:Vorbelegung|null;hinweis:string}) {
  const [message,setMessage] = useState(hinweis)
  const jahr = useAppStore(s => s.selectedYear), setYear = useAppStore(s => s.setYear)
  // Alle Rechner rechnen mit dem Tarif des Planjahres; vor dem Rendern der Seiten setzen.
  const tarif = setzeTarifjahr(jahr)
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(exportDaten(),null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.href=url;a.download='steuer-rechner.json';a.click();URL.revokeObjectURL(url)
  }
  return <>
    <header style={{display:'flex',gap:16,flexWrap:'wrap',alignItems:'center',padding:'16px 24px',borderBottom:'1px solid var(--color-border)',background:'var(--color-surface)'}}>
      <strong>Steuer-Rechner</strong>
      <nav aria-label="Rechner" style={{display:'flex',gap:16,flexWrap:'wrap'}}>
        <NavLink to="/jahresende">Jahresendrechner</NavLink><NavLink to="/rechtsform">Finanzrechner / Rechtsform</NavLink><NavLink to="/fixkosten">Fixkosten / Break-Even</NavLink>
      </nav>
      <label>Planjahr <select value={jahr} onChange={e => setYear(Number(e.target.value))}>{PLANJAHRE.map(y => <option key={y}>{y}</option>)}</select></label>
      <button onClick={download}>Daten exportieren</button>
      <label style={{cursor:'pointer'}}>Daten importieren<input type="file" accept=".json,application/json" style={{display:'none'}} onChange={async e => {
        const f=e.target.files?.[0]; if (!f) return
        try {
          if (f.size > 10_000_000) throw new Error('Datei ist größer als 10 MB.')
          const data=JSON.parse(await f.text())
          if (hatDaten() && !window.confirm('Gespeicherte Rechnerdaten durch diesen Import ersetzen? Vorher bei Bedarf exportieren.')) return
          importDaten(data); location.reload()
        } catch (err) {setMessage(err instanceof Error ? err.message : 'Import fehlgeschlagen')}
      }}/></label>
    </header>
    <main style={{padding:24,maxWidth:1600,margin:'auto'}}>
      <p style={{marginBottom:16,color:'var(--color-text-secondary)'}}>Schätzung für Deutschland. {tarif.hinweis} Planjahre sind Szenarien; für Österreich nicht geeignet. Fehlende Angaben bitte eintragen. Speicherung nur in diesem Browser.</p>
      {message && <p role="alert">{message}</p>}
      {angebot && <p>Vorbelegung verfügbar <button onClick={() => {
        if (!window.confirm('Vorbelegte Felder und enthaltene Kostenlisten übernehmen? Bestehende Werte dieser Felder werden ersetzt.')) return
        try {vorbelegen(angebot);location.reload()} catch(e){setMessage(String(e))}
      }}>Vorbelegung übernehmen</button></p>}
      <Routes key={jahr}><Route path="/jahresende" element={<Jahresende/>}/><Route path="/rechtsform" element={<Rechtsform/>}/><Route path="/fixkosten" element={<Fixkosten/>}/><Route path="*" element={<Navigate to="/jahresende" replace/>}/></Routes>
    </main>
    <footer style={{padding:24,borderTop:'1px solid var(--color-border)'}}>Keine Steuerberatung. Lizenz AGPL-3.0, Quelltext: <a href="https://github.com/DAHANTECH/claude-steuer-skills">github.com/DAHANTECH/claude-steuer-skills</a></footer>
  </>
}
async function start() {
  let angebot:Vorbelegung|null=null, hinweis=''
  try { const v=await ladeVorbelegung(); if (v) {if (hatDaten()) angebot=v;else {vorbelegen(v);await useAppStore.persist.rehydrate()}} }
  catch(e) {hinweis=e instanceof Error?e.message:'Vorbelegung nicht verfügbar. Manuelle Eingabe möglich.'}
  createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={query}><HashRouter><App angebot={angebot} hinweis={hinweis}/></HashRouter></QueryClientProvider></React.StrictMode>)
}
void start()
