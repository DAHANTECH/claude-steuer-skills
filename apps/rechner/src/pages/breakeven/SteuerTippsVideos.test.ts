import { describe, expect, it } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'
import { eindeutigeVideos } from './SteuerTippsVideos'
import { STEUER_TIPPS_ADVICE } from './steuerTippsAdvice'

describe('Videos in Schritt 3', () => {
  it('entfernt doppelte Videos und behält die Reihenfolge', () => {
    const a = { url: 'https://www.youtube.com/watch?v=aaaaaaaaaaa', titel: 'A' }
    const b = { url: 'https://www.youtube.com/watch?v=bbbbbbbbbbb', titel: 'B' }
    expect(eindeutigeVideos([{ video: a }, {}, { video: b }, { video: a }])).toEqual([a, b])
  })

  it('zeigt ohne Ziel alle Videos der Tipps', () => {
    const urls = STEUER_TIPPS_ADVICE.flatMap((t) => (t.video ? [t.video.url] : []))
    expect(eindeutigeVideos(STEUER_TIPPS_ADVICE).map((v) => v.url)).toEqual([...new Set(urls)])
    expect(urls.length).toBeGreaterThan(0)
  })

  it('CSP erlaubt nur youtube-nocookie als Frame und keine fremden Bilder', () => {
    const html = readFileSync(new URL('../../../index.html', import.meta.url), 'utf8')
    const csp = html.match(/Content-Security-Policy" content="([^"]+)"/)![1]
    expect(csp).toContain('frame-src https://www.youtube-nocookie.com;')
    expect(csp).toMatch(/img-src 'self' data: blob:;/)
  })

  it('keine Komponente lädt Vorschaubilder von YouTube vor dem Klick', () => {
    const dir = new URL('./', import.meta.url)
    for (const datei of readdirSync(dir).filter((d) => d.endsWith('.tsx'))) {
      expect(readFileSync(new URL(datei, dir), 'utf8'), datei).not.toMatch(/ytThumbnailUrl|i\.ytimg\.com/)
    }
  })
})
