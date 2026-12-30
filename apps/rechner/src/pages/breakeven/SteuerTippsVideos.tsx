import { useEffect, useState } from 'react'
import { create } from 'zustand'
import { Play, ExternalLink } from 'lucide-react'
import { ytEmbedUrl, type SteuerTippsVideo } from './steuerTippsAdvice'
import { SteuerTippsVideoModal } from './SteuerTippsVideoModal'

// Video-Karten für Schritt 3. Datenschutz: Vor dem Klick lädt die App nichts von YouTube, auch kein
// Vorschaubild (neutraler Platzhalter). Erst der Klick öffnet den Player mit
// youtube-nocookie.com; die CSP in index.html erlaubt als Frame nur diesen Host.
// Kanal/Blog-Verweise (istKanal) öffnen extern in einem neuen Tab.

// Aktives Video liegt außerhalb des Schrittinhalts: Schritt 3 darf zuklappen, der minimierte
// Player läuft weiter (SteuerTippsPlayer ist im Fixkostenrechner außerhalb der Schritte eingehängt).
type AktivesVideo = { embedUrl: string; titel: string }
export const useSteuerTippsPlayer = create<{ aktiv: AktivesVideo | null; setAktiv: (v: AktivesVideo | null) => void }>((set) => ({
  aktiv: null,
  setAktiv: (aktiv) => set({ aktiv }),
}))

export function SteuerTippsPlayer() {
  const aktiv = useSteuerTippsPlayer((s) => s.aktiv)
  const setAktiv = useSteuerTippsPlayer((s) => s.setAktiv)
  // Verlässt man den Fixkostenrechner, endet das Video; sonst öffnete es sich bei der Rückkehr erneut.
  useEffect(() => () => setAktiv(null), [setAktiv])
  if (!aktiv) return null
  return <SteuerTippsVideoModal key={aktiv.embedUrl} embedUrl={aktiv.embedUrl} titel={aktiv.titel} onClose={() => setAktiv(null)} />
}

/** Videos der übergebenen Tipps, dedupliziert nach url, Reihenfolge bleibt erhalten. */
export function eindeutigeVideos(liste: { video?: SteuerTippsVideo }[]): SteuerTippsVideo[] {
  const gesehen = new Set<string>()
  const videos: SteuerTippsVideo[] = []
  for (const eintrag of liste) {
    if (eintrag.video && !gesehen.has(eintrag.video.url)) {
      gesehen.add(eintrag.video.url)
      videos.push(eintrag.video)
    }
  }
  return videos
}

function VideoCard({ video, onOpen }: { video: SteuerTippsVideo; onOpen: (embedUrl: string, titel: string) => void }) {
  const [hover, setHover] = useState(false)
  const embed = video.istKanal ? null : ytEmbedUrl(video.url)
  const cardStyle: React.CSSProperties = {
    display: 'block', textAlign: 'left', width: '100%', font: 'inherit', padding: 0,
    border: '1px solid var(--color-border)', borderRadius: 'var(--radius-md)', overflow: 'hidden',
    background: 'var(--color-surface)', cursor: 'pointer',
    boxShadow: hover ? 'var(--shadow-card)' : 'none', transition: 'box-shadow .15s',
  }
  const hov = {
    onMouseEnter: () => setHover(true), onMouseLeave: () => setHover(false),
    onFocus: () => setHover(true), onBlur: () => setHover(false),
  }
  const inner = (
    <>
      <div style={{ position: 'relative', aspectRatio: '16 / 9', background: '#1f2937', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ width: 40, height: 40, borderRadius: 999, background: 'rgba(255,255,255,0.92)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#1f2937' }}>
          <Play size={18} fill="currentColor" aria-hidden />
        </div>
      </div>
      <div style={{ padding: '9px 11px' }}>
        <div style={{ fontSize: 12.5, fontWeight: 600, lineHeight: 1.3, color: 'var(--color-text-primary)' }}>{video.titel}</div>
        <div style={{ fontSize: 11, color: 'var(--color-text-muted)', marginTop: 2, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          {embed ? 'YouTube, lädt erst beim Klick' : 'Externer Link'}
          {!embed && <ExternalLink size={10} aria-hidden style={{ flex: '0 0 auto' }} />}
        </div>
      </div>
    </>
  )
  return embed ? (
    <button type="button" {...hov} onClick={() => onOpen(embed, video.titel)} title="Video im Fenster abspielen" style={cardStyle}>
      {inner}
    </button>
  ) : (
    <a href={video.url} target="_blank" rel="noopener noreferrer" {...hov} title="In neuem Tab öffnen" style={{ ...cardStyle, textDecoration: 'none' }}>
      {inner}
    </a>
  )
}

export function SteuerTippsVideos({ videos, titel = 'Ergänzende Videos' }: { videos: SteuerTippsVideo[]; titel?: string }) {
  const setAktiv = useSteuerTippsPlayer((s) => s.setAktiv)
  if (videos.length === 0) return null
  return (
    <div>
      <div style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-muted)', marginBottom: 8 }}>{titel}</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
        {videos.map((v) => (
          <VideoCard key={v.url} video={v} onOpen={(embedUrl, t) => setAktiv({ embedUrl, titel: t })} />
        ))}
      </div>
    </div>
  )
}
