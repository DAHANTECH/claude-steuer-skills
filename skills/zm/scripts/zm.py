#!/usr/bin/env python3
"""ZM je USt-IdNr. und Art aufbereiten. Fundstelle: § 18a UStG, ../SKILL.md."""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_DOWN
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug


def betrag(wert):
    if not isinstance(wert, str) or not re.fullmatch(r'-?[0-9]{1,12}\.[0-9]{2}', wert):
        raise ValueError('Betrag muss Dezimaltext mit zwei Nachkommastellen sein')
    return Decimal(wert)


def vorbereiten(daten, p):
    if not isinstance(daten, dict):
        raise ValueError("Eingabe muss ein JSON-Objekt sein")
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Profil ungültig: ' + '; '.join(fehler))
    eu = profilwerkzeug.EU - {'DE'}
    if p['firma']['sitzland'] != 'DE' or 'b2b' not in p['verkauf']['kunden'] or not eu.intersection(p['verkauf']['verkaufsländer']):
        raise ValueError('Deutsche ZM nur mit EU-B2B im Profil')
    if not re.fullmatch(r'DE[0-9]{9}', p['firma'].get('ust_idnr', '')):
        raise ValueError('Eigene deutsche USt-IdNr. erforderlich')
    if set(daten) - {'zeitraum', 'zm', 'periodenzuordnung_geprüft', 'quartalsmeldung_zulässig',
                     'quartalssummen', 'leistungen_monatlich', 'berichtigung'}:
        raise ValueError('Unbekannte ZM-Eingabefelder')
    zeitraum = daten.get('zeitraum', '')
    match = re.fullmatch(r'(20[0-9]{2})-(0[1-9]|1[0-2]|Q[1-4])', zeitraum)
    if not match:
        raise ValueError('Zeitraum muss JJJJ-MM oder JJJJ-Q1 bis Q4 sein')
    jahr, teil = int(match[1]), match[2]
    monat = int(teil[1]) * 3 if teil.startswith('Q') else int(teil)
    frist = date(jahr + (monat == 12), 1 if monat == 12 else monat + 1, 25)
    if daten.get('periodenzuordnung_geprüft') is not True:
        raise ValueError('Periodenzuordnung nach § 18a Abs. 8 bestätigen')
    if 'berichtigung' in daten and daten['berichtigung'] is not False:
        raise ValueError('Berichtigung nur nach separater Prüfung der ursprünglichen Meldezeilen')
    zeilen = daten.get('zm')
    if not isinstance(zeilen, list):
        raise ValueError('Liste zm fehlt')
    gruppen = {}
    for z in zeilen:
        if not isinstance(z, dict):
            raise ValueError('Jede Meldezeile muss ein Objekt sein')
        uid, art = z['ust_idnr'], z['art']
        land = 'GR' if uid.startswith('EL') else uid[:2]
        if not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{8,12}', uid) or land not in eu or land not in p['verkauf']['verkaufsländer']:
            raise ValueError('Empfänger-USt-IdNr. muss aus einem EU-Auslandsland im Profil stammen')
        if art not in ('L', 'S'):
            raise ValueError('Nur L (Lieferung) und S (sonstige Leistung) unterstützt')
        nachweis = z.get('nachweis')
        if z.get('uid_geprüft') is not True or not isinstance(nachweis, str) or not nachweis.strip():
            raise ValueError('Dokumentierte USt-IdNr.-Prüfung fehlt')
        if art == 'L' and (z.get('versandland') != 'DE' or z.get('gelangen_geprüft') is not True):
            raise ValueError('Lieferung verlangt Versand ab DE und geprüften Gelangensnachweis')
        gruppen[(uid, art)] = gruppen.get((uid, art), Decimal(0)) + betrag(z['betrag'])
    if teil.startswith('Q') and any(art == 'L' for _, art in gruppen):
        index = jahr * 4 + int(teil[1]) - 1
        quartale = [f'{(index-i)//4}-Q{(index-i)%4+1}' for i in range(5)]
        summen = daten.get('quartalssummen')
        if not isinstance(summen, dict) or set(summen) != set(quartale) or daten.get('quartalsmeldung_zulässig') is not True:
            raise ValueError('Quartalsmeldung: laufendes und vier Vorquartale samt Berechtigung belegen')
        werte = {q: betrag(summen[q]) for q in quartale}
        if any(w < 0 or w > 50000 for w in werte.values()):
            raise ValueError('Quartalsgrenze von 50.000 EUR überschritten oder unplausibel')
        if werte[zeitraum] < sum((w for (_, art), w in gruppen.items() if art == 'L' and w > 0), Decimal(0)):
            raise ValueError('Quartalssumme kleiner als enthaltene Lieferungen')
    if not teil.startswith('Q') and any(art == 'S' for _, art in gruppen) and daten.get('leistungen_monatlich') is not True:
        raise ValueError('Monatliche Meldung von Leistungen nach § 18a Abs. 3 ausdrücklich prüfen')
    ausgabe = [{'ust_idnr': uid, 'art': art, 'betrag': str(int(w.to_integral_value(rounding=ROUND_DOWN))),
                'rohbetrag': f'{w:.2f}', 'rundungsrest': f'{w - int(w):.2f}'}
               for (uid, art), w in sorted(gruppen.items())]
    return {'status': 'ENTWURF, NICHT ÜBERMITTELT' if ausgabe else 'KEINE MELDUNG, KEINE NULLMELDUNG',
            'zeitraum': zeitraum, 'ust_idnr': p['firma']['ust_idnr'], 'zeilen': ausgabe,
            'grundfrist': frist.isoformat(),
            'offen': ['§ 108 Abs. 3 AO: Wochenende und zuständige Feiertage prüfen',
                      'L gegen Kz 41 und S gegen Kz 21 vor Rundung abstimmen',
                      'Belege, USt-IdNr.-Nachweise und Vollständigkeit unabhängig prüfen',
                      'Übermittelte Formulare auf Doppelabgabe prüfen']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--zeitraum', required=True)
    parser.add_argument('--datei', type=Path, required=True)
    parser.add_argument('--ausführen', action='store_true', help='Nur lokale Eintragungsliste speichern')
    args = parser.parse_args(argv)
    try:
        daten = json.loads(args.datei.read_text(encoding='utf-8'))
        if not isinstance(daten, dict) or daten.get('zeitraum') != args.zeitraum:
            raise ValueError('Zeitraum in Datei und Aufruf verschieden')
        ergebnis = vorbereiten(daten, profilwerkzeug.lade(args.profil))
        if args.ausführen:
            ziel = profilwerkzeug.daten_pfad('zm', args.zeitraum)
            ziel.mkdir(parents=True, exist_ok=False)
            (ziel / 'eintragung.json').write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('Lokaler Entwurf gespeichert.' if args.ausführen else 'Probelauf geprüft, keine Datei geschrieben.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
