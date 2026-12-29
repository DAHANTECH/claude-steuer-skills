#!/usr/bin/env python3
"""Monatsabgleich aus Exporten und separatem Vollständigkeitsnachweis. Kein Versand."""
import argparse
import calendar
import csv
import importlib.util
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.profil import daten_pfad, lade, profil_pfad, prüfe

spec = importlib.util.spec_from_file_location('datev_abgleich', ROOT / 'skills/datev-zuordnung/scripts/abgleich.py')
abgleich = importlib.util.module_from_spec(spec)
spec.loader.exec_module(abgleich)


def abschließen(monat, umsätze, belege, profil, nachweis, heute=None):
    heute = heute or date.today()
    if not re.fullmatch(r'\d{4}-\d{2}', monat):
        raise ValueError('Monat muss JJJJ-MM sein')
    start = date.fromisoformat(monat + '-01')
    ende = date(start.year, start.month, calendar.monthrange(start.year, start.month)[1])
    bank, bankfehler, _ = abgleich.validiere(umsätze, 'bank')
    _, belegfehler, _ = abgleich.validiere(belege, 'beleg')
    if bankfehler or belegfehler:
        raise ValueError('Ungültige Exportzeilen; zuerst Abgleichsfehler beheben')
    bewegungen = [u for u in bank if start <= abgleich.datum(u['datum']) <= ende]
    sperren = []
    if len({u['währung'] for u in bewegungen}) > 1:
        sperren.append('Gemischte Währungen müssen getrennt geprüft werden')
    if nachweis['monat'] != monat or nachweis['von'] != start.isoformat() or nachweis['bis'] != ende.isoformat():
        sperren.append('Nachweis deckt den Monat nicht genau ab')
    stand = abgleich.datum(nachweis['stand'])
    if not ende + timedelta(days=3) <= stand <= heute or heute - stand > timedelta(days=2):
        sperren.append('Scan muss nach Monatsende +3 Tage und höchstens zwei Tage alt sein')
    for feld, anzahl in (('bank_anzahl', len(bewegungen)), ('beleg_anzahl', len(belege))):
        if type(nachweis[feld]) is not int or nachweis[feld] != anzahl:
            sperren.append(f'{feld}: Vollständigkeitszahl stimmt nicht')
    for feld in ('alle_konten', 'belegexport_vollständig', 'quellen_geprüft'):
        if nachweis[feld] is not True:
            sperren.append(f'{feld}: nicht bestätigt')
    # Unabhängige Auszugsquelle, keine aus diesen Exporten berechneten Sollwerte verwenden.
    for richtung in ('eingang', 'ausgang'):
        summe = sum((abs(abgleich.betrag(u['betrag'])) for u in bewegungen
                     if (abgleich.betrag(u['betrag']) > 0) == (richtung == 'eingang')), abgleich.Decimal(0))
        if summe != abgleich.betrag(nachweis['summe_' + richtung]):
            sperren.append(f'Summe {richtung}: Abweichung vom unabhängigen Kontoauszug')
    if not str(nachweis['auszugsquelle']).strip():
        sperren.append('Unabhängige Auszugsquelle fehlt')
    # Den gesamten gelieferten Bankbestand auf Mehrfachverwendung prüfen, dann Monat filtern.
    zuordnung = abgleich.abgleichen(bank, belege, profil)
    ids = {u['id'] for u in bewegungen}
    index = {z['umsatz_id']: z for liste in zuordnung.values() for z in liste if z['umsatz_id'] in ids}
    belegindex = {b['id']: b for b in belege}
    nicht_abgleichbar = [z for z in zuordnung['fehler'] if z['status'] == 'NICHT_ABGLEICHBAR'
                        and (start <= abgleich.datum(belegindex[z['beleg_id']]['datum']) <= ende
                             or belegindex[z['beleg_id']]['umsatz_id'] in ids)]
    gruppen = {'erledigt': [], 'offen_in_datev': [], 'lücken': [], 'sonderfälle': [],
               'nicht_abgleichbar': nicht_abgleichbar}
    for u in bewegungen:
        z = dict(index[u['id']])
        b = belegindex.get(z['beleg_id'])
        if z['status'] == 'SONDERFALL':
            ziel = 'sonderfälle' if u['geprüft'] == 'ja' else 'offen_in_datev'
        elif (z['status'] == 'BEREITS_ZUGEORDNET' and u['geprüft'] == 'ja'
              and b and all(b[k] == 'ja' for k in ('bezahlt', 'verbucht', 'inhalt_geprüft'))):
            ziel = 'erledigt'
        elif z['status'] == 'KEIN_TREFFER':
            ziel = 'lücken'
        else:
            ziel = 'offen_in_datev'
        gruppen[ziel].append(z)
    if gruppen['offen_in_datev'] or gruppen['lücken'] or nicht_abgleichbar:
        sperren.append('Offene Fälle verhindern den Abschluss')
    return dict(monat=monat, erstellt=datetime.now(timezone.utc).isoformat(),
                nachweis={'stand': nachweis['stand']}, status='GESPERRT' if sperren else 'BEREIT_ZUR_ÜBERGABE',
                sperren=sperren, zähler={k: len(v) for k, v in gruppen.items()}, **gruppen)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('monat')
    parser.add_argument('--profil', type=Path, default=profil_pfad())
    parser.add_argument('--umsätze', type=Path, required=True)
    parser.add_argument('--belege', type=Path, required=True)
    parser.add_argument('--nachweis', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if not re.fullmatch(r'\d{4}-\d{2}', args.monat):
            raise ValueError('Monat muss JJJJ-MM sein')
        date.fromisoformat(args.monat + '-01')
        ausgabe = daten_pfad('datev', f'abschluss_{args.monat}.json')
        if ausgabe.resolve() in {p.resolve() for p in (args.profil, args.umsätze, args.belege, args.nachweis)}:
            raise ValueError('Ausgabe würde Eingabe überschreiben')
        abgleich.veralten(ausgabe)
        profil = lade(args.profil)
        fehler, _ = prüfe(profil)
        if fehler:
            raise ValueError('Profil ungültig')
        ergebnis = abschließen(args.monat, abgleich.csv_lesen(args.umsätze, abgleich.BANK),
                               abgleich.csv_lesen(args.belege, abgleich.BELEG), profil,
                               json.loads(args.nachweis.read_text(encoding='utf-8')))
        ausgabe.parent.mkdir(parents=True, exist_ok=True)
        ausgabe.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': ergebnis['status'], 'zähler': ergebnis['zähler']}, ensure_ascii=False))
        return 2 if ergebnis['sperren'] else 0
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        print(f'ABBRUCH: unvollständige oder ungültige Eingabe ({exc})', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
