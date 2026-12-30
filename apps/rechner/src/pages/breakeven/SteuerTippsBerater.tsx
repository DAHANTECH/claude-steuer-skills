import { matchAdvice, naechsterSchritt, type Position } from './steuerTippsAdvice'
import type { BreakEvenTaxParams } from '@/lib/breakeven/engine'
import { EduBox } from './EduBox'
import { IabRechner } from './IabRechner'
import { GmbhVergleichTable } from './GmbhVergleichTable'
import { SteuerTippsVideos, eindeutigeVideos } from './SteuerTippsVideos'
import { ChevronsDownUp, ChevronsUpDown } from 'lucide-react'
import { Fragment, useState } from 'react'

// Hebt variable Geld-/Prozent-Werte (€, %) im Fliesstext farblich hervor - die Live-Zahlen aus dem
// Lebensrechner, damit der Nutzer seine eigenen Zahlen sofort erkennt. Datums-/Paragraf-/Jahresangaben
// (31.12., § 7g, Stand 2026) bleiben unberuehrt, da sie kein € oder % tragen.
const NUM_RE = /([+-]?\d{1,3}(?:\.\d{3})*(?:,\d+)?\s?(?:€|%))/g
function highlightNums(text: string): React.ReactNode {
  return text.split(NUM_RE).map((part, i) =>
    i % 2 === 1
      ? <span key={i} style={{ color: 'var(--color-accent-text)', fontWeight: 600 }}>{part}</span>
      : <Fragment key={i}>{part}</Fragment>,
  )
}

// Strategischer SteuerTipps-Berater: "Dein nächster Schritt" (prioritaer) + positionsabhaengige Tipps.
// Kern ("Fuer dich") immer sichtbar, Bildung in standardmaessig offener EduBox. Bei Unterdeckung werden die
// Struktur-Tipps (GmbH/IAB) gedimmt + als zweitrangig markiert (Luecke zuerst).
export function SteuerTippsBerater({ position, params }: { position: Position; params: BreakEvenTaxParams }) {
  const advices = matchAdvice(position)
  const ns = naechsterSchritt(position)
  // Master-Auf/Zu der grauen EduBox-Akkordeons. Gespeichert werden die ZUGEKLAPPTEN ids (leer =
  // alle offen, byte-treu zum bisherigen Default); so erscheinen auch neu passende Tipps offen.
  const [collapsed, setCollapsed] = useState<Set<string>>(() => new Set())
  const anyOpen = advices.some((a) => !collapsed.has(a.id))
  const toggleAllEdu = () => setCollapsed(anyOpen ? new Set(advices.map((a) => a.id)) : new Set())
  const toggleEdu = (id: string) => setCollapsed((prev) => {
    const next = new Set(prev)
    if (next.has(id)) next.delete(id); else next.add(id)
    return next
  })
  const secLabel: React.CSSProperties = {
    fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-muted)',
  }

  // "Ergänzende Videos": die Videos der zur Position passenden Tipps, dedupliziert, Reihenfolge = Prio.
  const videos = eindeutigeVideos(advices)

  return (
    <>
      {/* "Nächster Schritt" als Akzent-Tipcard (Owner-Mockup V1): 2px-Akzent-Oberkante + sanfter
          Primary-Tint hebt die EINE wichtigste Aktion farblich ab - genau die abgestufte, scannbare
          Empfehlungs-Optik, die der Owner wiederhergestellt haben wollte. */}
      <div style={{ background: 'color-mix(in srgb, var(--color-primary-500) 6%, var(--color-surface))', border: '1px solid var(--color-border)', borderTop: '2px solid var(--color-primary-500)', padding: '12px 14px', marginBottom: 12 }}>
        <span style={{ ...secLabel, display: 'block', marginBottom: 3, color: 'var(--color-accent-text)' }}>Dein nächster Schritt</span>
        <span style={{ fontSize: 14, fontWeight: 500, lineHeight: 1.5, color: 'var(--color-text-primary)' }}>{highlightNums(ns.text)}</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, margin: '14px 0 8px' }}>
        <span style={secLabel}>Planungshinweise für deine Position</span>
        {/* Master-Toggle der grauen Zusatzinfo-Akkordeons (alle auf einmal auf-/zuklappen). */}
        <button
          type="button"
          onClick={toggleAllEdu}
          aria-pressed={!anyOpen}
          title={anyOpen ? 'Alle Erklärungen zuklappen' : 'Alle Erklärungen aufklappen'}
          style={{
            display: 'inline-flex', alignItems: 'center', gap: 4, height: 24, padding: '0 8px',
            fontSize: 10.5, fontWeight: 600, cursor: 'pointer', color: 'var(--color-text-muted)',
            background: 'var(--color-surface)', border: '1px solid var(--color-border-strong)',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          {anyOpen ? <ChevronsDownUp size={13} aria-hidden /> : <ChevronsUpDown size={13} aria-hidden />}
          {anyOpen ? 'Alle zuklappen' : 'Alle aufklappen'}
        </button>
      </div>

      {advices.map((a) => {
        const dim = ns.istUnterdeckung && (a.id === 'gmbh-schwelle' || a.id === 'grenzsteuer-iab')
        return (
          <div key={a.id} style={{ padding: '12px 0', borderTop: '1px solid var(--color-border)', opacity: dim ? 0.5 : 1 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--color-text-primary)' }}>
              {a.titel}
              {a.gate === 'stb' && (
                <span style={{ fontSize: 9.5, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.04em', color: 'var(--color-text-muted)', border: '1px solid var(--color-border)', borderRadius: 999, padding: '1px 7px', marginLeft: 8 }}>
                  grosse Entscheidung
                </span>
              )}
            </div>
            {dim && (
              <div style={{ fontSize: 11, fontStyle: 'italic', color: 'var(--color-text-muted)', marginTop: 3 }}>
                Bei Unterdeckung zweitrangig - erst die Lücke schließen.
              </div>
            )}
            <div style={{ fontSize: 12.5, lineHeight: 1.55, marginTop: 4, color: 'var(--color-text-primary)' }}>{highlightNums(a.kern(position))}</div>

            {a.id === 'gmbh-schwelle' && <GmbhVergleichTable position={position} params={params} />}
            {a.id === 'grenzsteuer-iab' && <IabRechner grenzPct={position.grenzPct} />}

            <EduBox label={a.bildung.frage} open={!collapsed.has(a.id)} onToggle={() => toggleEdu(a.id)}>
              {a.bildung.absaetze.map((t, i) => (
                <p key={`abs-${i}`} style={{ margin: '0 0 6px', fontSize: 12.5, lineHeight: 1.55, color: 'var(--color-text-secondary)' }}>{t}</p>
              ))}
              {a.bildung.beispiele.map((t, i) => (
                <div key={`bsp-${i}`} style={{ fontSize: 12.5, lineHeight: 1.5, margin: '3px 0', color: 'var(--color-text-secondary)' }}>• {t}</div>
              ))}
            </EduBox>

            <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', marginTop: 7 }}>
              <b style={{ color: 'var(--color-text-primary)' }}>→</b> {highlightNums(a.aktion(position))}
            </div>
          </div>
        )
      })}

      {videos.length > 0 && (
        <div style={{ marginTop: 16, paddingTop: 16, borderTop: '1px solid var(--color-border)' }}>
          <SteuerTippsVideos videos={videos} />
        </div>
      )}
    </>
  )
}
