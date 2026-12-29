import { expect, it } from 'vitest'
import { freqOf, isOneOff } from './freq'
it('leitet Rhythmus ausschließlich aus eingegebenen Monatswerten ab', () => {
  expect(freqOf('',false,'').cat).toBe('')
  expect(freqOf('',false,'',{'25':Array(12).fill(37),'26':Array(6).fill(37)}).cat).toBe('mon')
  expect(freqOf('',false,'',{'25':[0,0,81,0,0,81,0,0,81,0,0,81]}).cat).toBe('jahr')
  expect(freqOf('',false,'',{'24':Array(12).fill(37)}).cat).toBe('mon')
})
it('manuelle Overrides haben Vorrang vor einmalig und Monatswerten', () => {
  expect(freqOf('',true,'mon').cat).toBe('mon')
  expect(freqOf('',false,'once',{'26':Array(6).fill(37)}).r).toBe(false)
  expect(freqOf('',false,'jahr').t).toBe('jährlich')
  expect(isOneOff(true,'mon')).toBe(false)
})
it('erkennt variable Beträge und alte Einmalzahlungen', () => {
  expect(freqOf('',false,'',{'25':Array(12).fill(37),'26':[37,37,37,370,37,37]}).varies).toBe(true)
  expect(freqOf('',false,'',{'25':[81,0,0,0,0,0,0,0,0,0,0,0],'26':Array(6).fill(0)}).cat).toBe('once')
})
