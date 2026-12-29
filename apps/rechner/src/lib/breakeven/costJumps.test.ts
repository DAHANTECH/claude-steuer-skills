import { expect, it } from 'vitest'
import { costJumps, jumpFactor, isValidJumpPct, jumpTitle } from './costJumps'
import type { MatrixItem } from './monthMatrix'
const item: MatrixItem = {id:'probe',name:'Software-Abo',category:'Software',active:true,once:false,freq_override:'',mkey:'',month_amounts:{'26':[37,37,37,37,37,111]}}
it('erkennt importierte Kostensprünge ohne statische Referenzdaten', () => {
  const jumps=costJumps([item],40)
  expect(jumps).toHaveLength(1);expect(jumps[0]).toMatchObject({cur:111,med:37,pct:200,ci:5})
  expect(jumpTitle(jumps[0])).toContain('Jun 2026')
})
it('schließt inaktive, einmalige, alte und zu kurze Verläufe aus', () => {
  for (const patch of [{active:false},{once:true},{freq_override:'once' as const},{month_amounts:{'26':[37,111]}},{month_amounts:{'26':[37,37,111,0,0,0]}}]) expect(costJumps([{...item,...patch}],40)).toEqual([])
  expect(costJumps([{...item,once:true,freq_override:'mon'}],40)).toHaveLength(1)
})
it('prüft absolute und relative Schwellen unabhängig', () => {
  expect(costJumps([{...item,month_amounts:{'26':[5,5,5,10]}}],40)).toEqual([])
  expect(costJumps([{...item,month_amounts:{'26':[37,37,37,60]}}],100)).toEqual([])
  expect(jumpFactor(NaN)).toBe(1.4);expect(jumpFactor(500)).toBe(2)
  expect(isValidJumpPct(40)).toBe(true);expect(isValidJumpPct(-1)).toBe(false)
})
