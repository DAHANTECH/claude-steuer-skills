#!/usr/bin/env python3
"""Firmenprofil laden und prüfen.

Aufruf: python3 scripts/profil.py [PROFIL.yaml | --musterfirma]
Exit 0: gültig (Warnungen möglich). Exit 1: Fehler.

Das Schema (profil/profil.schema.json) prüft Form und erlaubte Werte. Hier stehen zusätzlich die
Regeln, die Felder miteinander verbinden. Fehler machen das Profil unbrauchbar, Warnungen soll
Claude mit dem Nutzer klären.

Module (siehe docs/MODULE.md) erweitern das Profil ohne gemeinsame Dateien:
  skills/<modul>/profil.schema.json  Schema des Abschnitts module.<modul>
  skills/<modul>/beispiel.yaml       Abschnitt module.<modul> der Musterfirma
  skills/<modul>/profil_regeln.py    optional: regeln(profil) -> (fehler, warnungen)
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / 'profil' / 'profil.schema.json'
# Nutzerdaten liegen außerhalb des Pakets, damit Updates und Plugin-Installationen sie nie berühren.
ARBEITSORDNER = Path('~/Steuer-Skills')
STANDARD = ARBEITSORDNER / 'profil.yaml'
MUSTERFIRMA = ROOT / 'profil' / 'musterfirma.yaml'
SKILLS = ROOT / 'skills'

KAPITALGESELLSCHAFTEN = {'gmbh', 'ug', 'gmbh_co_kg', 'at_gmbh'}
EU = {'AT', 'BE', 'BG', 'CY', 'CZ', 'DE', 'DK', 'EE', 'ES', 'FI', 'FR', 'GR', 'HR', 'HU', 'IE', 'IT',
      'LT', 'LU', 'LV', 'MT', 'NL', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK'}


def profil_pfad():
    """Profil des Nutzers: STEUER_SKILLS_PROFIL, sonst ~/Steuer-Skills/profil.yaml."""
    return Path(os.environ.get('STEUER_SKILLS_PROFIL') or STANDARD).expanduser()


def daten_pfad(*teile):
    """Arbeitsordner für Belege, Exporte und Zustände: STEUER_SKILLS_DATEN, sonst ~/Steuer-Skills/daten."""
    return Path(os.environ.get('STEUER_SKILLS_DATEN') or ARBEITSORDNER / 'daten').expanduser().joinpath(*teile)


def lade(pfad):
    with open(pfad, encoding='utf-8') as f:
        return yaml.safe_load(f)


def module(skills=SKILLS):
    """Ordnernamen aller Module, die einen Profilabschnitt haben."""
    return sorted(p.parent.name for p in Path(skills).glob('*/profil.schema.json'))


def schema_gesamt(skills=SKILLS):
    schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
    schema['properties']['module'].update({
        'additionalProperties': False,
        'properties': {m: json.loads((Path(skills) / m / 'profil.schema.json').read_text(encoding='utf-8'))
                       for m in module(skills)},
    })
    return schema


def lade_musterfirma(skills=SKILLS):
    """Musterfirma samt den Beispielabschnitten aller Module."""
    profil = lade(MUSTERFIRMA)
    for m in module(skills):
        beispiel = Path(skills) / m / 'beispiel.yaml'
        if beispiel.exists():
            profil.setdefault('module', {})[m] = lade(beispiel)
    return profil


def modulregeln(profil, skills=SKILLS):
    fehler, warnungen = [], []
    for datei in sorted(Path(skills).glob('*/profil_regeln.py')):
        spec = importlib.util.spec_from_file_location(f'profil_regeln_{datei.parent.name}', datei)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        f, w = mod.regeln(profil)
        fehler += [f'module/{datei.parent.name}: {x}' for x in f]
        warnungen += [f'{datei.parent.name}: {x}' for x in w]
    return fehler, warnungen


def prüfe(profil, skills=SKILLS):
    """Gibt (fehler, warnungen) als Listen von Texten zurück."""
    schema = schema_gesamt(skills)
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    fehler = [f"{'/'.join(map(str, e.absolute_path)) or '(wurzel)'}: {e.message}"
              for e in sorted(validator.iter_errors(profil), key=lambda e: list(map(str, e.absolute_path)))]
    if fehler:
        return fehler, []

    warnungen = []
    p, fi, st, v, sy = (profil['person'], profil['firma'], profil['steuer'], profil['verkauf'],
                        profil['systeme'])

    if p.get('zusammenveranlagung') and p['familienstand'] not in ('verheiratet', 'eingetragene_partnerschaft'):
        fehler.append('person/zusammenveranlagung: nur bei Ehe oder eingetragener Partnerschaft möglich')
    if fi['rechtsform'] in KAPITALGESELLSCHAFTEN and st['gewinnermittlung'] != 'bilanz':
        fehler.append('steuer/gewinnermittlung: Kapitalgesellschaften bilanzieren (§ 238 HGB, § 140 AO)')
    if st.get('dauerfristverlängerung') and st['ustva_turnus'] == 'keine':
        fehler.append('steuer/dauerfristverlängerung: ohne Voranmeldungen nicht möglich')
    if fi['rechtsform'].startswith('at_') != (fi['sitzland'] == 'AT'):
        fehler.append('firma/rechtsform: passt nicht zum Sitzland')
    if sy['datev_zugang'] == 'über_steuerberater' and not sy['steuerberater']:
        fehler.append('systeme/datev_zugang: über Steuerberater angegeben, aber steuerberater: false')

    if st['kleinunternehmer'] and st['ustva_turnus'] != 'keine':
        warnungen.append('Kleinunternehmer geben in der Regel keine Voranmeldungen ab; ustva_turnus prüfen')
    if st['kleinunternehmer'] and v.get('oss'):
        warnungen.append('OSS zusammen mit Kleinunternehmerregelung: Lieferort und Schwellen prüfen')
    if v.get('oss') and 'b2c' not in v['kunden']:
        warnungen.append('OSS betrifft nur Verkäufe an Verbraucher (b2c); ohne b2c vermutlich unnötig')
    ausland_eu = set(v['verkaufsländer']) & EU - {fi['sitzland']}
    if 'b2c' in v['kunden'] and ausland_eu and not v.get('oss') and not st['kleinunternehmer']:
        warnungen.append(f"Verkauf an Verbraucher in {', '.join(sorted(ausland_eu))} ohne OSS: "
                         'EU-weite Schwelle von 10.000 EUR im Blick behalten (§ 3c Abs. 4 UStG)')
    if 'b2b' in v['kunden'] and ausland_eu and not fi.get('ust_idnr') and not st['kleinunternehmer']:
        warnungen.append('EU-Geschäftskunden ohne eigene USt-IdNr: für steuerfreie Lieferungen nötig')
    if sy['buchhaltung'] == 'datev_unternehmen_online' and sy['datev_zugang'] == 'keiner':
        fehler.append('systeme/datev_zugang: DATEV als Buchhaltung, aber kein Zugang angegeben')
    if sy['fahrzeug'] == 'firmenwagen_betriebsvermögen' and sy['fahrtenbuch'] == 'keins':
        warnungen.append('Firmenwagen ohne Fahrtenbuch: Privatnutzung nach 1-%-Regel')
    if sy['fahrzeug'] == 'privatfahrzeug_betrieblich_genutzt' and sy['fahrtenbuch'] == 'keins':
        warnungen.append('Privatfahrzeug ohne Aufzeichnung: betriebliche Fahrten lassen sich nicht belegen')
    if profil['werkzeuge']['stufe'] == 1 and sy['buchhaltung'] == 'datev_unternehmen_online':
        warnungen.append('DATEV-Automatik braucht Stufe 2 (Claude Code und Playwright)')
    mf, mw = modulregeln(profil, skills)
    return fehler + mf, warnungen + mw


def main(argv):
    if len(argv) > 1 and argv[1] == '--musterfirma':
        profil, pfad = lade_musterfirma(), MUSTERFIRMA
    else:
        pfad = Path(argv[1]) if len(argv) > 1 else profil_pfad()
        if not pfad.exists():
            print(f'{pfad}: nicht gefunden. Erst das Einrichtungsgespräch führen.', file=sys.stderr)
            return 1
        profil = lade(pfad)
    fehler, warnungen = prüfe(profil)
    for f in fehler:
        print(f'FEHLER  {f}')
    for w in warnungen:
        print(f'WARNUNG {w}')
    print(f'{pfad.name}: {len(fehler)} Fehler, {len(warnungen)} Warnungen', file=sys.stderr)
    return 1 if fehler else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
