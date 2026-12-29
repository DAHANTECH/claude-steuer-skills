import { afterEach, describe, expect, it, vi } from 'vitest'
import { ladeAgentImport } from './agentImport'

afterEach(() => vi.unstubAllGlobals())

describe('Agent-Import abrufen', () => {
  it('behandelt 404 als fehlendes Angebot ohne JSON-Auswertung', async () => {
    const json = vi.fn()
    const fetch = vi.fn().mockResolvedValue({ status: 404, ok: false, json })
    vi.stubGlobal('fetch', fetch)
    expect(await ladeAgentImport()).toBeNull()
    expect(fetch).toHaveBeenCalledWith('./import.json', { cache: 'no-store' })
    expect(json).not.toHaveBeenCalled()
  })
  it('liefert gültige Angaben ohne sie zu speichern', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ jahr: 2026, kinder: 0 }))))
    const setItem = vi.fn()
    vi.stubGlobal('localStorage', { setItem })
    expect(await ladeAgentImport()).toEqual({ jahr: 2026, kinder: 0 })
    expect(setItem).not.toHaveBeenCalled()
  })
  it.each([{ unbekannt: 1 }, { kinder: 'zwei' }, { jahr: 2027 }, { kirchensteuer: true }])('prüft mit den vorhandenen Vorbelegungsregeln: %j', async data => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(data))))
    await expect(ladeAgentImport()).rejects.toThrow()
  })
  it('meldet HTTP-Fehler', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 500 })))
    await expect(ladeAgentImport()).rejects.toThrow('konnte nicht geladen werden')
  })
  it('meldet ungültiges JSON', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>')))
    await expect(ladeAgentImport()).rejects.toThrow()
  })
  it('meldet Netzwerkfehler', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Netzwerkfehler')))
    await expect(ladeAgentImport()).rejects.toThrow('Netzwerkfehler')
  })
})
