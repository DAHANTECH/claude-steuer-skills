#!/usr/bin/env python3
"""Belegte Angaben aus Profil und ausdrücklichen Rechner-Übergaben übernehmen."""
import argparse
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
import profil

FELDER = {'jahr', 'gewinn_vorjahr', 'gewinn_bisher', 'familienstand', 'zusammenveranlagung',
          'kinder', 'kirchensteuer', 'bundesland', 'gewerbesteuer_hebesatz', 'fixkosten_firma', 'fixkosten_privat'}
# Gleiche Grenzen wie PLANJAHRE in apps/rechner/src/lib/tax/estimate2026.ts.
PLANJAHR_MIN, PLANJAHR_MAX = 2024, 2027
PERSON = {'familienstand', 'zusammenveranlagung', 'kinder', 'kirchensteuer', 'bundesland'}


def prüfen(daten):
    if not isinstance(daten, dict) or set(daten) - FELDER:
        raise ValueError('Unbekannte Felder in der Rechner-Übergabe')
    import math
    for k in ('jahr', 'gewinn_vorjahr', 'gewinn_bisher', 'kinder', 'gewerbesteuer_hebesatz'):
        if k in daten and (isinstance(daten[k], bool) or not isinstance(daten[k], (int, float)) or not math.isfinite(daten[k])):
            raise ValueError(f'Ungültige Zahl: {k}')
    if 'jahr' in daten and daten['jahr'] not in range(PLANJAHR_MIN, PLANJAHR_MAX + 1):
        raise ValueError(f'Unterstützte Planjahre: {PLANJAHR_MIN} bis {PLANJAHR_MAX}')
    if 'kinder' in daten and (daten['kinder'] < 0 or int(daten['kinder']) != daten['kinder']):
        raise ValueError('Ungültige Kinderzahl')
    if daten.get('gewerbesteuer_hebesatz', 0) < 0:
        raise ValueError('Ungültiger Hebesatz')
    if daten.get('kirchensteuer') and not daten.get('bundesland'):
        raise ValueError('Für Kirchensteuer fehlt das Bundesland')
    if daten.get('zusammenveranlagung') and daten.get('familienstand') not in ('verheiratet', 'eingetragene_partnerschaft'):
        raise ValueError('Familienstand für Zusammenveranlagung prüfen')
    for k in ('zusammenveranlagung', 'kirchensteuer'):
        if k in daten and not isinstance(daten[k], bool):
            raise ValueError(f'Wahrheitswert erwartet: {k}')
    for k in ('familienstand', 'bundesland'):
        if k in daten and not isinstance(daten[k], str):
            raise ValueError(f'Text erwartet: {k}')
    for k in ('fixkosten_firma', 'fixkosten_privat'):
        if k not in daten:
            continue
        if not isinstance(daten[k], list):
            raise ValueError(f'Liste erwartet: {k}')
        for p in daten[k]:
            if not isinstance(p, dict) or set(p) != {'name', 'betrag', 'turnus', 'vorsteuer'}:
                raise ValueError('Unvollständige Kostenposition')
            if not isinstance(p['name'], str) or not p['name'].strip() or isinstance(p['betrag'], bool) or not isinstance(p['betrag'], (int, float)) or not math.isfinite(p['betrag']) or p['betrag'] < 0:
                raise ValueError('Ungültige Kostenposition')
            if p['turnus'] not in ('monatlich', 'vierteljährlich', 'jährlich', 'einmalig') or not isinstance(p['vorsteuer'], bool):
                raise ValueError('Turnus oder Vorsteuer ungültig')
    return daten


def sammeln(firmenprofil, steuerpaket):
    if firmenprofil.get('firma', {}).get('sitzland') == 'AT':
        raise ValueError('Die übernommenen Rechner verwenden deutsche Steuerregeln, nicht österreichische.')
    ergebnis = {k: v for k, v in firmenprofil.get('person', {}).items() if k in PERSON}
    # Zeitraum ist belegt; die Umsatzsteuer-Kennzahlen sind dagegen kein Gewinn.
    if Path(steuerpaket).exists():
        for datei in sorted(Path(steuerpaket).rglob('kennzahlen.json')):
            übergabe = json.loads(datei.read_text(encoding='utf-8'))
            zeitraum = übergabe.get('zeitraum') if isinstance(übergabe, dict) else None
            treffer = re.fullmatch(r'(20\d{2})-(Q[1-4]|0[1-9]|1[0-2])', str(zeitraum))
            if not treffer:
                raise ValueError('Steuerpaket-Übergabe ohne eindeutigen Zeitraum')
            jahr = int(treffer[1])
            if PLANJAHR_MIN <= jahr <= PLANJAHR_MAX:
                ergebnis['jahr'] = max(ergebnis.get('jahr', jahr), jahr)
    # Nur ausdrücklich bezeichnete Rechner-Übergaben liefern Gewinn- und Kostenangaben.
    for datei in sorted(Path(steuerpaket).rglob('rechner-uebergabe.json')) if Path(steuerpaket).exists() else []:
        daten = prüfen(json.loads(datei.read_text(encoding='utf-8')))
        for k, v in daten.items():
            if k in ergebnis and ergebnis[k] != v:
                raise ValueError(f'Widersprüchliche belegte Angaben für {k}; Übergaben bitte abgleichen.')
            ergebnis[k] = v
    return prüfen(ergebnis)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profil.profil_pfad())
    args = parser.parse_args(argv)
    try:
        daten = sammeln(profil.lade(args.profil), profil.daten_pfad('steuerpaket'))
        ziel = profil.daten_pfad('rechner', 'vorbelegung.json')
        ziel.parent.mkdir(parents=True, exist_ok=True)
        inhalt = json.dumps(daten, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        if ziel.exists() and ziel.read_text(encoding='utf-8') != inhalt:
            # Die Datei entsteht nur aus Profil und Übergaben; die alte Fassung bleibt als Sicherung erhalten.
            ziel.with_name('vorbelegung.json.bak').write_text(ziel.read_text(encoding='utf-8'), encoding='utf-8')
        ziel.write_text(inhalt, encoding='utf-8')
        print(f'Vorbelegung: {ziel} ({len(daten)} belegte Felder)')
        return 0
    except (OSError, ValueError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
