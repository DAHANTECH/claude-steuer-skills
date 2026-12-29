import { expect, it } from 'vitest'
import { defFirm, defPriv, FIRM_MONTHLY, FIRM_VAL, PRIV_SEED, MON } from './breakevenData'
it('startet ohne fremde Kosten und Monatsverläufe', () => {
  expect(defFirm()).toEqual([]); expect(defPriv()).toEqual([])
  expect(FIRM_VAL).toEqual([]); expect(PRIV_SEED).toEqual([]); expect(FIRM_MONTHLY).toEqual({})
  expect(MON).toHaveLength(12)
})
