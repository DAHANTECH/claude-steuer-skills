import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { runInNewContext } from 'node:vm'
import { resolveTheme } from './theme'

describe('Darstellung auflösen', () => {
  it.each([
    ['light', true, 'light'], ['dark', false, 'dark'],
    [null, true, 'dark'], [null, false, 'light'], ['ungültig', true, 'dark'],
  ] as const)('berücksichtigt Einstellung %s und System %s', (stored, system, expected) => {
    expect(resolveTheme(stored, system)).toBe(expected)
  })

  const html = readFileSync(new URL('../../../index.html', import.meta.url), 'utf8')
  const script = html.match(/<script>([\s\S]*?)<\/script>/)![1]
  it('erlaubt das frühe Skript gezielt durch die CSP', () => {
    const hash = createHash('sha256').update(script).digest('base64')
    expect(html).toContain(`script-src 'self' 'sha256-${hash}'`)
  })
  it.each([['light', true], ['dark', false], [null, true], ['ungültig', false]] as const)(
    'setzt %s vor dem Rendern wie der Provider', (stored, system) => {
      const classes = new Set<string>()
      const root = { classList: {
        toggle: (name: string, active: boolean) => active ? classes.add(name) : classes.delete(name),
        add: (name: string) => classes.add(name),
      }, style: { colorScheme: '' } }
      runInNewContext(script, {
        localStorage: { getItem: (key: string) => key.endsWith(':theme') ? stored : 'magenta' },
        matchMedia: () => ({ matches: system }), document: { documentElement: root },
      })
      expect(classes.has('dark')).toBe(resolveTheme(stored, system) === 'dark')
      expect(root.style.colorScheme).toBe(resolveTheme(stored, system))
      expect(classes.has('accent-magenta')).toBe(true)
    },
  )
  it('nutzt bei gesperrtem Speicher die Systemeinstellung', () => {
    let dark = false
    runInNewContext(script, {
      localStorage: { getItem: () => { throw new Error('Speicher gesperrt') } },
      matchMedia: () => ({ matches: true }),
      document: { documentElement: { classList: { toggle: (_: string, value: boolean) => { dark = value } }, style: {} } },
    })
    expect(dark).toBe(true)
  })
})
