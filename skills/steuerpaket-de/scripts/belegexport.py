"""Strenger DATEV-Belegexport-Leser; keine Ableitung von Beträgen aus Dateinamen."""
import csv
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

SPALTEN = (
    'Beleg-ID', 'Belegart', 'Belegtyp', 'Geschäftspartner-Name', 'Rechnungs-Nr.',
    'Rechnungsdatum', 'Rechnungsbetrag', 'WKZ', 'Herkunft', 'Buchungstext', 'Steuer in %',
)
CENT = Decimal('0.01')


def cent(wert):
    return wert.quantize(CENT, rounding=ROUND_HALF_UP)


def dezimal(text):
    """Deutsches Exportformat, ohne Exponenten oder stilles Raten bei Punktbeträgen."""
    text = str(text).strip()
    if not re.fullmatch(r'-?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?', text):
        raise ValueError(f'Ungültiger deutscher Zahlenwert: {text!r}')
    return Decimal(text.replace('.', '').replace(',', '.'))


def datum(text):
    for format_ in ('%d.%m.%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(text, format_).date()
        except ValueError:
            pass
    raise ValueError(f'Ungültiges Datum: {text!r}')


@dataclass(frozen=True)
class Beleg:
    id: str
    art: str
    typ: str
    partner: str
    nummer: str
    datum: date
    brutto: Decimal
    text: str
    steuersatz: Decimal | None


def lese(pfad: Path):
    """Fehler und Dubletten stoppen den gesamten Lauf; nichts wird still ausgelassen."""
    belege, ids, identitäten = [], set(), set()
    with Path(pfad).open(encoding='utf-8-sig', newline='') as datei:
        leser = csv.DictReader(datei, delimiter=';')
        köpfe = leser.fieldnames or []
        fehlen = set(SPALTEN) - set(köpfe)
        if fehlen:
            raise ValueError('DATEV-Export: fehlende Spalten: ' + ', '.join(sorted(fehlen)))
        if len(set(köpfe)) != len(köpfe):
            raise ValueError('DATEV-Export: doppelte Spaltennamen')
        for nr, roh in enumerate(leser, 2):
            try:
                if None in roh or any(v is None for v in roh.values()):
                    raise ValueError('Spaltenzahl stimmt nicht mit Kopfzeile überein')
                r = {k: v.strip() for k, v in roh.items()}
                for feld in ('Beleg-ID', 'Belegtyp', 'Geschäftspartner-Name',
                             'Rechnungs-Nr.', 'Rechnungsdatum', 'Rechnungsbetrag'):
                    if not r[feld]:
                        raise ValueError(f'{feld} fehlt')
                if r['Belegtyp'] not in ('Rechnungseingang', 'Rechnungsausgang'):
                    raise ValueError('Belegtyp nicht unterstützt; Export auf Rechnungen begrenzen')
                betrag = cent(dezimal(r['Rechnungsbetrag']))
                if not r['Belegart'] and betrag < 0:
                    r['Belegart'] = 'G'
                if r['Belegart'] not in ('R', 'G'):
                    raise ValueError('Belegart muss R oder G sein')
                if (r['WKZ'] or 'EUR').upper() != 'EUR':
                    raise ValueError('Fremdwährung: geprüfte EUR-Umrechnung erforderlich')
                # G und negatives Vorzeichen dürfen eine Gutschrift nicht doppelt umkehren.
                if r['Belegart'] == 'G':
                    betrag = -abs(betrag)
                identität = (r['Belegtyp'], r['Geschäftspartner-Name'].casefold(),
                             r['Rechnungs-Nr.'].casefold(), r['Belegart'])
                if r['Beleg-ID'] in ids or identität in identitäten:
                    raise ValueError('Doppelter Beleg oder gleiche Partner-/Rechnungsnummer; prüfen')
                ids.add(r['Beleg-ID'])
                identitäten.add(identität)
                belege.append(Beleg(
                    r['Beleg-ID'], r['Belegart'], r['Belegtyp'], r['Geschäftspartner-Name'],
                    r['Rechnungs-Nr.'], datum(r['Rechnungsdatum']), betrag,
                    r['Herkunft'] + ' ' + r['Buchungstext'],
                    dezimal(r['Steuer in %']) if r['Steuer in %'] else None,
                ))
            except ValueError as fehler:
                raise ValueError(f'DATEV-Zeile {nr}: {fehler}') from fehler
    if not belege:
        raise ValueError('DATEV-Export enthält keine Belege')
    return belege
