#!/usr/bin/env python3
"""Profilbezogene Modulauswahl und ausschließlich lesende Einrichtungsprüfung."""
import argparse
import importlib.util
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / 'skills'
_spec = importlib.util.spec_from_file_location('einrichtung_profil', ROOT / 'scripts' / 'profil.py')
profilwerkzeug = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(profilwerkzeug)

# Auch noch nicht eingebaute Module sind bekannt. Keine erfundenen Schemas als Ersatz.
MODULE = {
    'belegeingang': ('Sammelt und sortiert Belege.',
                    'Private Ablage und Gmail-Label gemäß SKILL.md einrichten; DATEV-Upload nur bei DATEV.'),
    'steuerpaket-de': ('Bereitet das deutsche Steuerpaket als Arbeitsunterlage vor.',
                      'Turnus und belegten Export im unterstützten DATEV-Format bereitstellen; andere Formate zuerst prüfen.'),
    'steuerpaket-at': ('Bereitet österreichische Steuerunterlagen vor.',
                      'Österreichischen Registrierungsumfang und Eingaben anhand des SKILL.md klären.'),
    'datev-schnittstelle': ('Dokumentiert die Schnittstelle der eigenen DATEV-Sitzung.',
                           'Eigenen DATEV-Zugang prüfen; ab Stufe 2 eine erlaubte lesende Sitzung prüfen.'),
    'datev-belegdaten-nachtrag': ('Plant das Ergänzen fehlender DATEV-Belegdaten.',
                                'Frischen Belegexport und lesbare Originale bereitstellen.'),
    'datev-zuordnung': ('Gleicht Bankumsätze mit DATEV-Belegen ab.',
                       'Nach dem Belegdaten-Nachtrag frische Exporte und belegte Sonderfälle prüfen.'),
    'monatsabschluss': ('Prüft die Vollständigkeit des DATEV-Monatsabschlusses.',
                       'Alle Kontoauszüge und einen unabhängigen Vollständigkeitsnachweis bereitstellen.'),
    'ustva': ('Bereitet Umsatzsteuer-Voranmeldungen vor.',
              'Turnus, Zeitraum und geprüfte Kennzahlen nach SKILL.md klären; Nutzer gibt selbst ab.'),
    'elster-nachricht': ('Bereitet Nachrichten an das deutsche Finanzamt vor.',
                        'Eigenen ELSTER-Zugang und konkreten Anlass klären; Nutzer sendet selbst.'),
    'oss': ('Unterstützt die Vorbereitung von OSS-Meldungen.',
            'OSS-Registrierung, Meldezeitraum und Zuständigkeit nach SKILL.md prüfen.'),
    'zm': ('Unterstützt die Prüfung und Vorbereitung der Zusammenfassenden Meldung.',
           'EU-Geschäftskunden nach Land und Umsatzart prüfen; Meldepflicht und zuständiges Land klären.'),
    'fahrtenbuch': ('Bereitet Fahrzeugaufzeichnungen zur Prüfung auf.',
                    'Fahrzeugkennung klären; der vorhandene Rechner unterstützt nur DE, Driversnote und einen Pkw.'),
    'steuergestaltung': ('Erstellt begründete Empfehlungen zur legalen Steuergestaltung.',
                        'Empfehlungsmodus und Risikoneigung bestätigen; Steuerjahr und Originalnachweise bereitstellen.'),
    'vermoegensschutz': ('Erstellt Empfehlungen zum vorbeugenden Vermögensschutz.',
                        'Empfehlungsmodus bestätigen und Verträge sowie konkrete Risiken bereitstellen.'),
    'rechner': ('Grafische Rechner im Browser: Jahresende, Einzelunternehmen oder GmbH, Fixkosten und Break-Even.',
                'Vorbelegung schreiben und die App mit start.py öffnen.'),
}


def module_für(profil):
    """Liefert {Modulname: Begründung}; verändert das Profil nicht, benötigt keine Dateien.

    Eingeschaltet bedeutet fachlich ausgewählt, nicht installiert oder zur Ausführung
    freigegeben. Unvollständige Angaben liefern nur bereits begründbare Kandidaten.
    Die CLI prüft vor der Auswahl das vollständige Profil.
    """
    firma = profil.get('firma', {})
    steuer = profil.get('steuer', {})
    verkauf = profil.get('verkauf', {})
    systeme = profil.get('systeme', {})
    empfehlungen = profil.get('empfehlungen', {})
    stufe = profil.get('werkzeuge', {}).get('stufe')
    gewählt = {}
    if stufe in (1, 2, 3):
        gewählt['belegeingang'] = 'Belegeingang ab Stufe 1; ' + (
            'von Hand.' if stufe == 1 else 'Automatik ab Stufe 2 nach gesonderter Einrichtung möglich.')
    if firma.get('sitzland') == 'DE':
        if systeme.get('buchhaltung') == 'datev_unternehmen_online':
            gewählt['steuerpaket-de'] = 'Sitz in Deutschland und DATEV Unternehmen online; Exportvoraussetzungen separat prüfen.'
        gewählt['elster-nachricht'] = 'Sitz in Deutschland; für Nachrichten bei konkretem Anlass.'
        if steuer.get('ustva_turnus') in ('monatlich', 'vierteljährlich'):
            gewählt['ustva'] = 'Deutscher Sitz und eingetragener Voranmeldeturnus.'
    if firma.get('sitzland') == 'AT' or 'AT' in verkauf.get('auslandsregistrierungen', []):
        gewählt['steuerpaket-at'] = 'Sitz oder eigene steuerliche Registrierung in Österreich.'
    if firma.get('sitzland') == 'DE' and verkauf.get('oss') is True:
        gewählt['oss'] = 'OSS-Teilnahme ist ausdrücklich im Profil eingetragen.'
    eu_ausland = set(verkauf.get('verkaufsländer', [])) & profilwerkzeug.EU - {firma.get('sitzland')}
    if firma.get('sitzland') == 'DE' and 'b2b' in verkauf.get('kunden', []) and eu_ausland:
        gewählt['zm'] = ('Geschäftskunden und EU-Auslandsverkauf im Profil; konkrete EU-B2B-Umsätze '
                         'und Meldepflicht noch prüfen (Länder und Kundentypen sind nicht verknüpft).')
    if systeme.get('buchhaltung') == 'datev_unternehmen_online':
        for name in ('datev-schnittstelle', 'datev-belegdaten-nachtrag', 'datev-zuordnung', 'monatsabschluss'):
            gewählt[name] = 'DATEV Unternehmen online als Buchhaltung; ' + (
                'von Hand, Automatik erst ab Stufe 2.' if stufe == 1
                else 'Automatik frühestens ab Stufe 2 und nach Freigabe.')
    if systeme.get('fahrzeug') in ('privatfahrzeug_betrieblich_genutzt', 'firmenwagen_betriebsvermögen'):
        gewählt['fahrtenbuch'] = 'Betrieblich genutztes Fahrzeug vorhanden; Export- und Ländergrenzen prüfen.'
    for feld, name in (('steuergestaltung', 'steuergestaltung'), ('vermögensschutz', 'vermoegensschutz')):
        modus = empfehlungen.get(feld, 'auf_nachfrage' if feld == 'vermögensschutz' else 'aus')
        if modus in ('auf_nachfrage', 'proaktiv'):
            gewählt[name] = ('Empfehlungen nur auf ausdrückliche Nachfrage.' if modus == 'auf_nachfrage'
                             else 'Passende Empfehlungen proaktiv erlaubt; keine Umsetzungsvollmacht.')
    if firma.get('sitzland') == 'DE':
        gewählt['rechner'] = 'Tarifstand Deutschland; Schätzrechner ohne Server, Daten nur im Browser.'
    return gewählt


def fehlende_abschnitte(profil, skills=SKILLS):
    """Ausgewählte Module mit vorhandenem Schema, deren Schlüssel unter module fehlt.

    Ein vorhandener ungültiger Abschnitt (etwa null) ist Aufgabe der Profilprüfung.
    Bloße Altabschnitte schalten kein fachlich unpassendes Modul ein.
    """
    abschnitte = profil.get('module', {})
    if not isinstance(abschnitte, dict):
        abschnitte = {}
    return [name for name in module_für(profil)
            if (Path(skills) / name / 'profil.schema.json').is_file() and name not in abschnitte
            and (name != 'fahrtenbuch' or fahrtenbuch_unterstützt(profil))]


def fahrtenbuch_unterstützt(profil):
    """Das Fachmodul rechnet nur deutsche Pkw aus einem Driversnote-Export."""
    return profil['firma']['sitzland'] == 'DE' and profil['systeme']['fahrtenbuch'] == 'driversnote'


def vorlage(modul, skills=SKILLS):
    """Liefert unveränderten YAML-Text mit Musterhinweis; schreibt und ergänzt nichts."""
    if modul not in MODULE:
        raise ValueError('Unbekanntes Modul; keine Vorlage verfügbar.')
    basis = Path(skills).resolve()
    datei = (basis / modul / 'beispiel.yaml').resolve()
    if not datei.is_relative_to(basis):
        raise ValueError('Vorlage liegt außerhalb des Modulbestands.')
    return '# Musterwerte, keine Angaben des Nutzers; vor Übernahme gemeinsam anpassen.\n' + datei.read_text(encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, help='Firmenprofil, sonst STEUER_SKILLS_PROFIL')
    args = parser.parse_args(argv)
    pfad = args.profil.expanduser() if args.profil else profilwerkzeug.profil_pfad()
    try:
        profil = profilwerkzeug.lade(pfad)
        fehler, warnungen = profilwerkzeug.prüfe(profil)
    except (OSError, UnicodeError, yaml.YAMLError, ValueError, RecursionError):
        # YAML-Parserfehler können private Originalzeilen enthalten: nicht ausgeben.
        print('FEHLER: Profil oder Moduldateien fehlen, sind nicht lesbar oder ungültig.', file=sys.stderr)
        return 1
    for meldung in fehler:
        print(f'FEHLER: {meldung}')
    for meldung in warnungen:
        print(f'WARNUNG: {meldung} Mit dem Nutzer klären.')
    if fehler:
        print('Module und nächste Schritte: zuerst Profilfehler beheben.')
        return 1
    if profil['firma']['sitzland'] == 'AT':
        print('OFFEN: OSS/ZM in AT über FinanzOnline nicht abgedeckt.')
    if profil['firma']['sitzland'] == 'DE' and profil['systeme']['buchhaltung'] != 'datev_unternehmen_online':
        print('OFFEN: steuerpaket-de: Format offen; ohne DATEV Unternehmen online nicht eingeschaltet. '
              'Exportformat zuerst klären.')
    if 'fahrtenbuch' in module_für(profil) and not fahrtenbuch_unterstützt(profil):
        print('OFFEN: fahrtenbuch rechnet nur deutsche Pkw aus Driversnote; Aufzeichnung und Fahrzeugart '
              'zuerst mit dem Nutzer klären, keinen Pkw eintragen, wenn es keiner ist.')
    print('Passende Module für dieses Profil (Empfehlung, nichts wird eingeschaltet oder ausgeführt):')
    for name, grund in module_für(profil).items():
        beschreibung, schritt = MODULE[name]
        print(f'- {name}: {beschreibung} Grund: {grund}')
        print(f'  Nächster Schritt: {schritt} Siehe skills/{name}/SKILL.md')
        if not (SKILLS / name / 'SKILL.md').is_file():
            print('  OFFEN: Modulpaket fehlt; erst bereitstellen, keine Ersatzvorlage erfinden.')
    if profil['werkzeuge']['stufe'] == 1:
        print('Stufe 1: alle Schritte von Hand; keine Automatik einschalten.')
    else:
        print('Stufe 2/3: Automatik nur nach modulspezifischer Einrichtung und geprüftem Probelauf.')
    fehlt = fehlende_abschnitte(profil)
    print('Fehlende Abschnitte: ' + (', '.join(f'module.{name}' for name in fehlt) or 'keine'))
    for name in fehlt:
        print(f'  module.{name}: skills/{name}/beispiel.yaml mit dem Nutzer anpassen.')
    print('Profilprüfung: gültig. Dies bestätigt weder betriebsbereite Dienste noch geklärte Warnungen.')
    return 1 if fehlt else 0


if __name__ == '__main__':
    sys.exit(main())
