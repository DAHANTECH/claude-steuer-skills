import React, { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Jahresende from './pages/jahresendrechner'
import Rechtsform from './pages/calculator'
import Fixkosten from './pages/breakeven'
import { exportDaten, importDaten, hatDaten, ladeVorbelegung, vorbelegen, type Vorbelegung } from './lib/daten'
import { useAppStore } from './app/store/appStore'
import { AppShell } from './app/layout/AppShell'
import { Topbar } from './app/layout/Topbar'
import { AgentImportDialog } from './app/layout/AgentImportDialog'
import { ThemeProvider } from './app/providers/ThemeProvider'
import { ladeAgentImport, merkeAgentImport } from './lib/agentImport'
import { setzeTarifjahr } from './lib/tax/estimate2026'
import './styles/globals.css'
const query = new QueryClient({defaultOptions:{queries:{retry:false,refetchOnWindowFocus:false}}})
function App({angebot,hinweis,agentAngebot}: {angebot:Vorbelegung|null;hinweis:string;agentAngebot:Vorbelegung|null}) {
  const [message,setMessage] = useState(hinweis)
  const jahr = useAppStore(s => s.selectedYear)
  // Alle Rechner rechnen mit dem Tarif des Planjahres; vor dem Rendern der Seiten setzen.
  const tarif = setzeTarifjahr(jahr)
  const [agentImport, setAgentImport] = useState(agentAngebot)
  const [agentOpen, setAgentOpen] = useState(false)
  async function reloadAgent() {
    const data = await ladeAgentImport()
    setAgentImport(data)
    return data !== null
  }
  const agentHinweis = agentImport && <div className="rechner-agent-notice">
    <span>Import vom KI-Agenten verfügbar</span>
    <button type="button" onClick={() => {
      if (!window.confirm('Import vom KI-Agenten übernehmen? Enthaltene Felder und Kostenlisten ersetzen bestehende Werte. Vorher bei Bedarf exportieren.')) return
      try { vorbelegen(agentImport); merkeAgentImport(agentImport); location.reload() } catch (error) { setMessage(String(error)); setAgentOpen(false) }
    }}>Import übernehmen</button>
    <details><summary>Werte ansehen</summary><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify(agentImport,null,2)}</pre></details>
  </div>
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(exportDaten(),null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.href=url;a.download='steuer-rechner.json';a.click();URL.revokeObjectURL(url)
  }
  return <AppShell topbar={<Topbar download={download} openAgent={() => setAgentOpen(true)} importFile={async e => {
        const f=e.target.files?.[0]; if (!f) return
        try {
          if (f.size > 10_000_000) throw new Error('Datei ist größer als 10 MB.')
          const data=JSON.parse(await f.text())
          if (hatDaten() && !window.confirm('Gespeicherte Rechnerdaten durch diesen Import ersetzen? Vorher bei Bedarf exportieren.')) return
          importDaten(data); location.reload()
        } catch (err) {setMessage(err instanceof Error ? err.message : 'Import fehlgeschlagen')}
      }} />} footer={<footer style={{padding:24,borderTop:'1px solid var(--color-border)'}}>Keine Steuerberatung. Lizenz AGPL-3.0, Quelltext: <a href="https://github.com/DAHANTECH/claude-steuer-skills">github.com/DAHANTECH/claude-steuer-skills</a></footer>}>
      <p style={{marginBottom:16,color:'var(--color-text-secondary)'}}>Schätzung für Deutschland. {tarif.hinweis} Planjahre sind Szenarien; für Österreich nicht geeignet. Fehlende Angaben bitte eintragen. Speicherung nur in diesem Browser.</p>
      {agentOpen && <AgentImportDialog onClose={() => setAgentOpen(false)} reload={reloadAgent}>{agentHinweis}</AgentImportDialog>}
      {!agentOpen && agentHinweis}
      {message && <p role="alert">{message}</p>}
      {angebot && <p>Vorbelegung verfügbar <button onClick={() => {
        if (!window.confirm('Vorbelegte Felder und enthaltene Kostenlisten übernehmen? Bestehende Werte dieser Felder werden ersetzt.')) return
        try {vorbelegen(angebot);location.reload()} catch(e){setMessage(String(e))}
      }}>Vorbelegung übernehmen</button></p>}
      <Routes key={jahr}><Route path="/jahresende" element={<Jahresende/>}/><Route path="/rechtsform" element={<Rechtsform/>}/><Route path="/fixkosten" element={<Fixkosten/>}/><Route path="*" element={<Navigate to="/jahresende" replace/>}/></Routes>
  </AppShell>
}
async function start() {
  let angebot:Vorbelegung|null=null, hinweis=''
  try { const v=await ladeVorbelegung(); if (v) {if (hatDaten()) angebot=v;else {vorbelegen(v);await useAppStore.persist.rehydrate()}} }
  catch(e) {hinweis=e instanceof Error?e.message:'Vorbelegung nicht verfügbar. Manuelle Eingabe möglich.'}
  let agentAngebot:Vorbelegung|null=null
  try { agentAngebot=await ladeAgentImport() } catch(e) { hinweis += (hinweis ? ' ' : '') + (e instanceof Error ? e.message : 'Agent-Import nicht verfügbar.') }
  createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={query}><ThemeProvider><HashRouter><App angebot={angebot} hinweis={hinweis} agentAngebot={agentAngebot}/></HashRouter></ThemeProvider></QueryClientProvider></React.StrictMode>)
}
void start()
