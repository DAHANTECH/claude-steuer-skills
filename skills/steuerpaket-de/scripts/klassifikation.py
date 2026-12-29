"""Negativliste mit begründeten Profilregeln. Rechtsstand: 29.12.2026."""
import re
from dataclasses import dataclass
from decimal import Decimal

from belegexport import Beleg, cent

NULL = Decimal('0.00')


@dataclass(frozen=True)
class Einordnung:
    art: str
    satz: Decimal
    netto: Decimal
    steuer: Decimal
    vorsteuer: Decimal
    grund: str
    fundstelle: str


def klassifiziere(beleg: Beleg, regeln, kleinunternehmer=False):
    """Erste passende Regel gewinnt; Regeln sind in der Profilreihenfolge priorisiert."""
    art, satz = '19', Decimal(19)
    grund = '19-%-Standard der Negativliste; Rechnung und betriebliche Verwendung prüfen'
    fundstelle = '§ 12 Abs. 1, § 15 Abs. 1 Satz 1 Nr. 1 UStG'
    for regel in regeln:
        text = beleg.partner if regel['feld'] == 'partner' else beleg.text
        if re.search(regel['muster'], text, re.IGNORECASE):
            art = regel['satz']
            satz = Decimal(regel.get('rc_satz', '19') if art == 'reverse-charge'
                           else art if art in ('0', '7', '19') else '0')
            grund, fundstelle = regel['begründung'], regel['fundstelle']
            if art == 'reverse-charge':
                art = 'rc-eu' if regel['rc_fall'] == 'eu-dienstleistung' else 'rc-drittland'
                fundstelle += '; § 13b Abs. ' + ('1' if art == 'rc-eu' else '2 Nr. 1')
                fundstelle += ', Abs. 5, § 15 Abs. 1 Satz 1 Nr. 4 UStG'
            break
    if beleg.steuersatz is not None:
        erwartet = NULL if art.startswith('rc-') or art == 'privat' else satz
        if art != 'privat' and beleg.steuersatz != erwartet:
            raise ValueError(f'{beleg.id}: Steuer in % widerspricht der Regel; Beleg prüfen')
    if art.startswith('rc-'):
        netto = beleg.brutto  # Rechnung ohne deutsche USt; keine Brutto-Herausrechnung.
        steuer = cent(netto * satz / 100)
        vorsteuer = NULL if kleinunternehmer else steuer
    else:
        steuer = cent(beleg.brutto * satz / (100 + satz))
        netto = beleg.brutto - steuer
        vorsteuer = NULL if kleinunternehmer or art == 'privat' else steuer
    if kleinunternehmer:
        grund += '; eigener Kleinunternehmerstatus: kein Vorsteuerabzug, RC-Steuer bleibt'
        fundstelle += '; § 19 Abs. 1, § 15 Abs. 2 UStG'
    if art == 'privat':
        grund += '; keine Betriebsausgabe und keine Vorsteuer'
        fundstelle += '; § 12 Nr. 1 EStG, § 15 Abs. 1 UStG'
    return Einordnung(art, satz, netto, steuer, vorsteuer, grund, fundstelle)
