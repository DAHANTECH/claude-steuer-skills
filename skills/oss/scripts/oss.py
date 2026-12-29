#!/usr/bin/env python3
"""OSS-Eintragungsliste für BZSt, ohne Netzwerk. Fundstellen: ../SKILL.md."""
import argparse
import calendar
import json
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug


def betrag(wert):
    if not isinstance(wert, str) or not re.fullmatch(r'[0-9]{1,12}\.[0-9]{2}', wert):
        raise ValueError('Nichtnegativer Betrag als Text mit zwei Nachkommastellen erforderlich')
    return Decimal(wert)


def vorbereiten(daten, p):
    if not isinstance(daten, dict):
        raise ValueError("Eingabe muss ein JSON-Objekt sein")
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Profil ungültig: ' + '; '.join(fehler))
    if p['verkauf'].get('oss') is not True or 'b2c' not in p['verkauf']['kunden']:
        raise ValueError('OSS erfordert verkauf.oss und B2C im Profil')
    if p['firma']['sitzland'] != 'DE' or not re.fullmatch(r'DE[0-9]{9}', p['firma'].get('ust_idnr', '')):
        raise ValueError('BZSt-Vorbereitung nur für DE-Sitz mit deutscher USt-IdNr.')
    if set(daten) - {'zeitraum', 'kennzahlen', 'oss', 'abgrenzung_geprüft', 'nullmeldung'}:
        raise ValueError('Unbekannte OSS-Eingabefelder; insbesondere Berichtigungen separat prüfen')
    zeitraum = daten.get('zeitraum', '')
    match = re.fullmatch(r'(20[0-9]{2})-Q([1-4])', zeitraum)
    if not match:
        raise ValueError('OSS-Zeitraum muss JJJJ-Q1 bis Q4 sein')
    jahr, quartal = map(int, match.groups())
    ende = date(jahr, quartal * 3, calendar.monthrange(jahr, quartal * 3)[1])
    fristjahr, fristmonat = (jahr + 1, 1) if quartal == 4 else (jahr, quartal * 3 + 1)
    frist = date(fristjahr, fristmonat, calendar.monthrange(fristjahr, fristmonat)[1])
    zeilen = daten.get('oss')
    if not isinstance(zeilen, list) or daten.get('abgrenzung_geprüft') is not True:
        raise ValueError('Liste oss und bestätigte abgrenzung_geprüft erforderlich')
    if not zeilen and daten.get('nullmeldung') is not True:
        raise ValueError('Leere Liste ist keine belegte Nullmeldung')
    if zeilen and daten.get('nullmeldung') is True:
        raise ValueError('Nullmeldung enthält Umsätze')
    gruppen = {}
    for z in zeilen:
        if not isinstance(z, dict):
            raise ValueError('Jede Meldezeile muss ein Objekt sein')
        land = z['land']
        if land not in profilwerkzeug.EU - {'DE'} or land not in p['verkauf']['verkaufsländer']:
            raise ValueError('Verbrauchsland muss EU-Ausland und im Profil hinterlegt sein')
        if z.get('versandland') != 'DE' or z.get('kundenart') != 'b2c' or z.get('sondergebiet') is not False:
            raise ValueError('Nur geprüfte B2C-Warenlieferungen ab DE ohne Sondergebiete unterstützt')
        quelle = z.get('satz_fundstelle')
        if z.get('satzart') not in ('STANDARD', 'REDUCED') or not isinstance(quelle, str) or not quelle.strip():
            raise ValueError('Satzart und geprüfte Fundstelle des landesspezifischen Satzes erforderlich')
        satz, netto, steuer = (betrag(z[k]) for k in ('satz', 'netto', 'steuer'))
        if not 0 < satz <= 30 or netto <= 0:
            raise ValueError('Satz oder Bemessungsgrundlage außerhalb unterstützter Standardfälle')
        # Shopdaten können die Steuer aus dem Bruttopreis statt dem Netto berechnen.
        aus_netto = (netto * satz / 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        aus_brutto = ((netto + steuer) * satz / (100 + satz)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        if steuer not in (aus_netto, aus_brutto):
            raise ValueError('Steuer stimmt nicht mit Netto und Satz überein')
        schlüssel = (land, z['satzart'], satz)
        g = gruppen.setdefault(schlüssel, {'netto': Decimal(0), 'steuer': Decimal(0), 'quellen': set()})
        g['netto'] += netto
        g['steuer'] += steuer
        g['quellen'].add(z['satz_fundstelle'])
    ausgabe = []
    for (land, art, satz), g in sorted(gruppen.items()):
        differenz = g['steuer'] - (g['netto'] * satz / 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        ausgabe.append({'land': land, 'satzart': art, 'satz': f'{satz:.2f}',
                        'netto': f"{g['netto']:.2f}", 'steuer': f"{g['steuer']:.2f}",
                        'rundungsdifferenz': f'{differenz:.2f}', 'satz_fundstellen': sorted(g['quellen'])})
    return {'status': 'ENTWURF, NICHT ÜBERMITTELT', 'zeitraum': zeitraum,
            'ust_idnr': p['firma']['ust_idnr'], 'länder': ausgabe,
            'gesamtsteuer': f"{sum((g['steuer'] for g in gruppen.values()), Decimal(0)):.2f}",
            'nullmeldung': not zeilen, 'frist': frist.isoformat(),
            'erst_ab': date.fromordinal(ende.toordinal() + 1).isoformat(),
            'offen': ['Belege und Vollständigkeit unabhängig prüfen',
                      'Portalwerte und Rundungsdifferenzen gegenlesen',
                      'Übermittelte Formulare auf Doppelabgabe prüfen'],
            'zahlung': 'Nutzer zahlt separat; Frist ohne Wochenendverschiebung'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--zeitraum', required=True)
    parser.add_argument('--datei', type=Path, help='Eigene JSON-Länderliste, sonst Steuerpaket-Kennzahlen')
    parser.add_argument('--ausführen', action='store_true', help='Nur lokale Eintragungsliste speichern')
    args = parser.parse_args(argv)
    try:
        if not re.fullmatch(r'20[0-9]{2}-Q[1-4]', args.zeitraum):
            raise ValueError('Ungültiger Zeitraum')
        pfad = args.datei or profilwerkzeug.daten_pfad('steuerpaket', args.zeitraum, 'kennzahlen.json')
        daten = json.loads(pfad.read_text(encoding='utf-8'))
        if not isinstance(daten, dict) or daten.get('zeitraum') != args.zeitraum:
            raise ValueError('Zeitraum in Datei und Aufruf verschieden')
        ergebnis = vorbereiten(daten, profilwerkzeug.lade(args.profil))
        if args.ausführen:
            ziel = profilwerkzeug.daten_pfad('oss', args.zeitraum)
            ziel.mkdir(parents=True, exist_ok=False)
            (ziel / 'eintragung.json').write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('Lokaler Entwurf gespeichert.' if args.ausführen else 'Probelauf geprüft, keine Datei geschrieben.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
