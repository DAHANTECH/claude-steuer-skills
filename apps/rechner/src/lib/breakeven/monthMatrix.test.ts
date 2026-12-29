import { expect, it } from 'vitest'
import { buildMonthMatrix, resolveMonthly, type MatrixItem } from './monthMatrix'
const items: MatrixItem[] = [
 {id:'a',name:'Miete',category:'Raum',active:true,once:false,freq_override:'mon',mkey:'',month_amounts:{'26':[73,73,73]}},
 {id:'b',name:'Software',category:'Software',active:false,once:false,freq_override:'jahr',mkey:'',month_amounts:{'26':[0,219,0]}},
]
it('zeigt tatsächliche Monate, Summen und aktive Einträge zuerst', () => {
 const m=buildMonthMatrix(items,{year:'26'})
 expect(m.months).toHaveLength(3);expect(m.colSums).toEqual([73,292,73]);expect(m.grand).toBe(438)
 expect(m.rows[0].name).toBe('Miete')
})
it('filtert Suche, Rhythmus und Aktivstatus auch in Summen', () => {
 expect(buildMonthMatrix(items,{year:'26',search:'Software'}).grand).toBe(219)
 expect(buildMonthMatrix(items,{year:'26',onlyActive:true}).colSums).toEqual([73,73,73])
 expect(buildMonthMatrix(items,{year:'26',type:'mon'}).rows).toHaveLength(1)
})
it('Nullverlauf überschreibt Schätzung, fehlender Verlauf verteilt Monatswert', () => {
 expect(resolveMonthly({...items[0],month_amounts:{'26':[0,0]},mval:73},'26',3)).toEqual([0,0,0])
 expect(resolveMonthly({...items[0],month_amounts:undefined,mval:73},'26',3)).toEqual([73,73,73])
 expect(resolveMonthly(items[0],'24',12)).toEqual([])
})
