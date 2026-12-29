#!/usr/bin/env python3
"""Belegte Rechnerwerte prüfen und als lokalen Agent-Import bereitstellen."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile

# Gleiche Grenzen wie PLANJAHRE in apps/rechner/src/lib/tax/estimate2026.ts.
PLANJAHRE = (2024, 2027)
FELDER = {
    'jahr', 'gewinn_vorjahr', 'gewinn_bisher', 'familienstand',
    'zusammenveranlagung', 'kinder', 'kirchensteuer', 'bundesland',
    'gewerbesteuer_hebesatz', 'fixkosten_firma', 'fixkosten_privat',
}


def daten_pfad(*teile):
    # Gleicher Vertrag wie start.py, ohne zusätzliche Bibliotheken.
    return Path(os.environ.get('STEUER_SKILLS_DATEN') or '~/Steuer-Skills/daten').expanduser().joinpath(*teile)


def zahl(wert):
    # bool ist in Python eine int-Unterklasse, in JSON jedoch keine Zahl.
    try:
        return type(wert) in (int, float) and math.isfinite(wert)
    except OverflowError:
        return False


def sicher(wert):
    if type(wert) in (int, float) and not zahl(wert):
        raise ValueError('Ungültige Zahl')
    if isinstance(wert, dict):
        for feld, inhalt in wert.items():
            if feld in ('__proto__', 'constructor', 'prototype'):
                raise ValueError('Ungültiger Schlüssel: ' + feld)
            sicher(inhalt)
    elif isinstance(wert, list):
        for inhalt in wert:
            sicher(inhalt)


def prüfen(daten):
    """Regeln aus prüfeVorbelegung in apps/rechner/src/lib/daten.ts."""
    if not isinstance(daten, dict):
        raise ValueError('Vorbelegung muss ein Objekt sein.')
    sicher(daten)
    for feld in daten:
        if feld not in FELDER:
            raise ValueError('Unbekanntes Vorbelegungsfeld: ' + feld)
    for feld in ('jahr', 'gewinn_vorjahr', 'gewinn_bisher', 'kinder', 'gewerbesteuer_hebesatz'):
        if feld in daten and not zahl(daten[feld]):
            raise ValueError('Zahl erwartet: ' + feld)
    if 'jahr' in daten:
        jahr = daten['jahr']
        if jahr != int(jahr) or not PLANJAHRE[0] <= jahr <= PLANJAHRE[1]:
            raise ValueError(f'Unterstützte Planjahre: {PLANJAHRE[0]} bis {PLANJAHRE[1]}.')
    if 'kinder' in daten and (daten['kinder'] < 0 or daten['kinder'] != int(daten['kinder'])):
        raise ValueError('Ungültige Kinderzahl')
    if 'gewerbesteuer_hebesatz' in daten and daten['gewerbesteuer_hebesatz'] < 0:
        raise ValueError('Ungültiger Hebesatz')
    for feld in ('zusammenveranlagung', 'kirchensteuer'):
        if feld in daten and type(daten[feld]) is not bool:
            raise ValueError('Wahrheitswert erwartet: ' + feld)
    for feld in ('familienstand', 'bundesland'):
        if feld in daten and not isinstance(daten[feld], str):
            raise ValueError('Text erwartet: ' + feld)
    if daten.get('zusammenveranlagung') and daten.get('familienstand') not in ('verheiratet', 'eingetragene_partnerschaft'):
        raise ValueError('Zusammenveranlagung braucht einen passenden Familienstand.')
    if daten.get('kirchensteuer') and not daten.get('bundesland'):
        raise ValueError('Für Kirchensteuer fehlt das Bundesland.')
    for feld in ('fixkosten_firma', 'fixkosten_privat'):
        if feld not in daten:
            continue
        if not isinstance(daten[feld], list):
            raise ValueError('Kostenliste erwartet: ' + feld)
        for kosten in daten[feld]:
            if (not isinstance(kosten, dict)
                    or not isinstance(kosten.get('name'), str) or not kosten['name'].strip()
                    or not zahl(kosten.get('betrag')) or kosten['betrag'] < 0
                    or kosten.get('turnus') not in ('monatlich', 'vierteljährlich', 'jährlich', 'einmalig')
                    or type(kosten.get('vorsteuer')) is not bool):
                raise ValueError('Ungültiger Kostenposten: ' + feld)
    return daten


def atomar_schreiben(ziel, inhalt):
    temporär = None
    try:
        with tempfile.NamedTemporaryFile(dir=ziel.parent, prefix='.' + ziel.name + '.', delete=False) as datei:
            temporär = Path(datei.name)
            datei.write(inhalt)
            datei.flush()
            os.fsync(datei.fileno())
        os.replace(temporär, ziel)
    finally:
        if temporär is not None and temporär.exists():
            temporär.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eingabe', type=Path, help='JSON-Datei; ohne Angabe wird stdin gelesen')
    parser.add_argument('--prüfen', action='store_true', help='Nur prüfen, keine Datei schreiben')
    args = parser.parse_args(argv)
    try:
        text = args.eingabe.expanduser().read_text(encoding='utf-8') if args.eingabe else sys.stdin.read()
        daten = prüfen(json.loads(text))
        if args.prüfen:
            print('Eingabe gültig. Keine Datei geschrieben.')
            return 0
        inhalt = (json.dumps(daten, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
        ziel = daten_pfad('rechner', 'import.json')
        ziel.parent.mkdir(parents=True, exist_ok=True)
        if ziel.exists():
            atomar_schreiben(ziel.with_name('import.json.bak'), ziel.read_bytes())
        atomar_schreiben(ziel, inhalt)
        print(ziel)
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
