#!/usr/bin/env python3
"""Lokale UStVA-Importdatei, niemals Übermittlung. Fundstellen: ../SKILL.md."""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug

# Bewusst nur die belegten Standardfälle, keine fortgeschriebenen Sonderkennzahlen.
REIHENFOLGE = '10 21 39 41 43 45 46 47 48 62 66 67 81 83 84 85 86'.split()
BASEN = set('21 41 43 45 46 48 81 84 86'.split())
CENT = Decimal('0.01')


def betrag(wert):
    if not isinstance(wert, str) or not re.fullmatch(r'-?[0-9]{1,12}\.[0-9]{2}', wert):
        raise ValueError('Betrag muss Text mit Dezimalpunkt und zwei Nachkommastellen sein')
    return Decimal(wert)


def periode(wert):
    treffer = re.fullmatch(r'([0-9]{4})-(0[1-9]|1[0-2]|Q[1-4])', wert or '')
    if not treffer or int(treffer[1]) < 2026:
        raise ValueError('Unterstützt: JJJJ-MM oder JJJJ-Q1 bis Q4, Jahre ab 2026')
    jahr, teil = treffer.groups()
    return jahr, str(40 + int(teil[1])) if teil.startswith('Q') else teil


def stammdaten(p):
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Profil ungültig: ' + '; '.join(fehler))
    firma = p['firma']
    if firma['sitzland'] != 'DE':
        raise ValueError('Dieses UStVA-Modul unterstützt Firmen mit Sitz DE')
    for feld in ('name', 'finanzamt', 'steuernummer'):
        if not isinstance(firma.get(feld), str) or not firma[feld].strip():
            raise ValueError(f'firma.{feld} fehlt')
    anschrift = firma['anschrift']
    if not anschrift['ort'].strip() or not re.fullmatch(r'[0-9]{5}', anschrift['plz']):
        raise ValueError('Vollständige deutsche Unternehmeranschrift erforderlich')
    adresse = re.fullmatch(r'(.+?)\s+([0-9]+)([a-zA-Z]?)', anschrift['straße'].strip())
    if not adresse:
        raise ValueError('Straße mit eindeutiger Hausnummer erforderlich; Sonderanschrift prüfen')
    land = p.get('module', {}).get('ustva', {}).get('bundesland')
    return firma, adresse.groups(), elster_steuernummer(firma['steuernummer'], land)


# Landesschema -> 13-stelliges ELSTER-Format (Bundesschema zur elektronischen Übermittlung).
# Quelle: Wikipedia „Steuernummer“, Tabelle der Länderschemata, abgerufen 29.12.2026; vor Abgabe prüfen.
ZWEISTELLIG = {'Baden-Württemberg': '28', 'Berlin': '11', 'Bremen': '24', 'Hamburg': '22',
               'Niedersachsen': '23', 'Rheinland-Pfalz': '27', 'Saarland': '10', 'Schleswig-Holstein': '21'}
DREISTELLIG = {'Bayern': '9', 'Brandenburg': '3', 'Mecklenburg-Vorpommern': '4', 'Sachsen': '3',
               'Sachsen-Anhalt': '3', 'Thüringen': '4'}


def elster_steuernummer(nummer, land):
    nummer = str(nummer).strip().replace(' ', '/')
    if re.fullmatch(r'[0-9]{4}0[0-9]{8}', nummer):
        return nummer
    teile = nummer.split('/')
    if land in ZWEISTELLIG and re.fullmatch(r'[0-9]{2}/[0-9]{3}/[0-9]{5}', nummer):
        return ZWEISTELLIG[land] + teile[0] + '0' + teile[1] + teile[2]
    if land == 'Hessen' and re.fullmatch(r'0[0-9]{2}/[0-9]{3}/[0-9]{5}', nummer):
        return '26' + teile[0][1:] + '0' + teile[1] + teile[2]
    if land in DREISTELLIG and re.fullmatch(r'[0-9]{3}/[0-9]{3}/[0-9]{5}', nummer):
        return DREISTELLIG[land] + teile[0] + '0' + teile[1] + teile[2]
    if land == 'Nordrhein-Westfalen' and re.fullmatch(r'[0-9]{3}/[0-9]{4}/[0-9]{4}', nummer):
        return '5' + teile[0] + '0' + teile[1] + teile[2]
    raise ValueError('Steuernummer passt nicht zum Landesschema von module.ustva.bundesland; '
                     'alternativ die 13-stellige ELSTER-Form in firma.steuernummer eintragen')


def prüfe_kennzahlen(daten, p):
    jahr, teil = periode(daten.get('zeitraum'))
    turnus = 'vierteljährlich' if int(teil) > 40 else 'monatlich'
    if p['steuer']['ustva_turnus'] != turnus:
        raise ValueError('Zeitraum passt nicht zu steuer.ustva_turnus')
    k = daten.get('kennzahlen')
    if not isinstance(k, dict) or not {'81', '66', '83'} <= k.keys():
        raise ValueError('kennzahlen mit Kz 81, 66 und 83 erforderlich, auch bei Nullmeldung')
    if set(k) - set(REIHENFOLGE):
        raise ValueError('Nicht unterstützte Kennzahlen; Sonderfall vor Export prüfen')
    werte = {nr: betrag(wert) for nr, wert in k.items()}
    for nr in BASEN & werte.keys():
        if werte[nr] != werte[nr].to_integral_value():
            raise ValueError(f'Kz {nr}: volle Euro mit .00 erwartet; zuerst je Kennzahl summieren')
    grund = daten.get('berichtigungsgrund')
    if '10' in werte and (werte['10'] != 1 or not isinstance(grund, str) or not grund.strip()):
        raise ValueError('Berichtigung verlangt Kz 10 = 1.00 und berichtigungsgrund')
    if werte.get('39', 0) and (not p['steuer'].get('dauerfristverlängerung')
                              or daten.get('letzter_zeitraum_dauerfrist') is not True):
        raise ValueError('Kz 39: Dauerfristverlängerung und letzter Zeitraum ausdrücklich bestätigen')
    if werte.get('39', 0) < 0:
        raise ValueError('Kz 39 darf nicht negativ sein')
    hinweise = []
    if int(jahr) > 2026:
        hinweise.append('Kennzahlen und Schema des Jahres prüfen')
    for basis, steuer in (('46', '47'), ('84', '85')):
        if (basis in werte) != (steuer in werte):
            raise ValueError(f'Kz {basis}/{steuer} müssen paarweise vorliegen')
        if basis in werte:
            b, s = werte[basis], werte[steuer]
            if b < 0 or s < 0:
                raise ValueError(f'Kz {basis}/{steuer}: negative RC-Korrekturen nicht unterstützt')
            # Belegweise gerundete Steuer kann vom Bereich der Summenrechnung abweichen.
            if not b * Decimal('.19') <= s <= (b + Decimal('.99')) * Decimal('.19') + Decimal('.005'):
                hinweise.append(f'Kz {basis}/{steuer}: außerhalb der 19-%-Summenrechnung; '
                                'Belegrundungen und Steuersätze vor Abgabe prüfen')
    rc = werte.get('47', 0) + werte.get('85', 0)
    if not 0 <= werte.get('67', 0) <= rc:
        raise ValueError('Kz 67 übersteigt §-13b-Steuer oder ist negativ')
    soll = (werte['81'] * Decimal('.19') + werte.get('86', 0) * Decimal('.07')
            + rc - werte['66'] - werte.get('67', 0) - werte.get('62', 0) - werte.get('39', 0))
    if werte['83'] != soll:
        raise ValueError(f'Kz 83 stimmt nicht mit Gegenrechnung überein (Soll {soll:.2f})')
    if p['steuer']['kleinunternehmer']:
        raise ValueError('Kleinunternehmer-Sonderanmeldung benötigt gesonderte Prüfung')
    return jahr, teil, werte, hinweise


def erzeuge(daten, p, erstellungsdatum=None):
    if not isinstance(daten, dict):
        raise ValueError("Eingabe muss ein JSON-Objekt sein")
    firma, (straße, nummer, zusatz), steuernummer = stammdaten(p)
    jahr, teil, werte, hinweise = prüfe_kennzahlen(daten, p)
    datum = date.fromisoformat(erstellungsdatum) if erstellungsdatum else date.today()
    wurzel = ET.Element('Anmeldungssteuern', {
        'xmlns': f'http://finkonsens.de/elster/elsteranmeldung/ustva/v{jahr}', 'version': jahr})

    def feld(eltern, name, wert):
        ET.SubElement(eltern, name).text = str(wert)

    feld(wurzel, 'Erstellungsdatum', datum.strftime('%Y%m%d'))
    lieferant = ET.SubElement(wurzel, 'DatenLieferant')
    for name, wert in [('Name', firma['name']), ('Strasse', firma['anschrift']['straße']),
                       ('PLZ', firma['anschrift']['plz']), ('Ort', firma['anschrift']['ort'])]:
        feld(lieferant, name, wert)
    fall = ET.SubElement(wurzel, 'Steuerfall')
    unternehmer = ET.SubElement(fall, 'Unternehmer')
    feld(unternehmer, 'Bezeichnung', firma['name'])
    if firma['rechtsform'] in ('einzelunternehmen', 'freiberufler'):
        feld(unternehmer, 'Name', p['person']['nachname'])
        feld(unternehmer, 'Vorname', p['person']['vorname'])
    feld(unternehmer, 'Str', straße)
    # Kein ungeprüftes Zusatz-Element erfinden: komplexe Hausnummern sind gesperrt.
    if zusatz:
        raise ValueError('Hausnummernzusatz: XML-Feld anhand aktueller ELSTER-Vorgabe prüfen')
    feld(unternehmer, 'Hausnummer', nummer)
    feld(unternehmer, 'PLZ', firma['anschrift']['plz'])
    feld(unternehmer, 'Ort', firma['anschrift']['ort'])
    anmeldung = ET.SubElement(fall, 'Umsatzsteuervoranmeldung')
    for name, wert in [('Jahr', jahr), ('Zeitraum', teil), ('Steuernummer', steuernummer)]:
        feld(anmeldung, name, wert)
    for nr in REIHENFOLGE:
        if nr in werte:
            feld(anmeldung, f'Kz{nr}', str(int(werte[nr])) if nr in BASEN | {'10'} else f'{werte[nr]:.2f}')
    ET.indent(wurzel, space='  ')
    xml = ('<?xml version="1.0" encoding="ISO-8859-15" standalone="no"?>\n'
           + ET.tostring(wurzel, encoding='unicode') + '\n').encode('iso-8859-15')
    # Unzulässige XML-Steuerzeichen dürfen nicht erst beim Portal auffallen.
    ET.fromstring(xml)
    bericht = {'status': 'ENTWURF, NICHT ÜBERMITTELT', 'zeitraum': daten['zeitraum'],
               'finanzamt': firma['finanzamt'], 'kennzahlen': daten['kennzahlen'],
               'rechenprüfung': 'bestanden', 'belegprüfung': 'UNGEPRÜFT',
               'prüfhinweise': hinweise,
               'offen': ['Monatsabschluss und Bankabgleich', 'Periodenzuordnung und Teilsendungen',
                         'Vorsteuerberechtigung, Vorschüsse und Rechnungszugang',
                         'Reverse Charge, Fremdwährung und ausländische Steuer',
                         'Versandherkunft, OSS/AT/ZM-Abgrenzung und Nachweise',
                         'Zweitberechnung aus unabhängigen Belegen',
                         'Bisherige Abgaben und alle Portalwerte gegenlesen'],
               'hinweis': 'Finanzamt ist im XML durch die Steuernummer bestimmt, Name nur im Bericht.'}
    return xml, bericht


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--zeitraum', required=True)
    parser.add_argument('--eingabe', type=Path, help='Kennzahlen-JSON, sonst Vorgabepfad im Steuerpaket')
    parser.add_argument('--erstellungsdatum', help='JJJJ-MM-TT, sonst heutiges Datum')
    parser.add_argument('--ausführen', action='store_true', help='Keine zusätzliche Wirkung; kein Portalzugriff')
    args = parser.parse_args(argv)
    try:
        periode(args.zeitraum)
        eingabe = args.eingabe or profilwerkzeug.daten_pfad('steuerpaket', args.zeitraum, 'kennzahlen.json')
        daten = json.loads(eingabe.read_text(encoding='utf-8'))
        if not isinstance(daten, dict) or daten.get('zeitraum') != args.zeitraum:
            raise ValueError('Zeitraum in Datei und Aufruf verschieden')
        xml, bericht = erzeuge(daten, profilwerkzeug.lade(args.profil), args.erstellungsdatum)
        text = json.dumps(bericht, ensure_ascii=False, indent=2) + '\n'
        ordner = profilwerkzeug.daten_pfad('ustva', args.zeitraum)
        # Exklusives Anlegen schützt auch bei gleichzeitig gestarteten Fassungen.
        fassung = 1
        while True:
            ziel = ordner / f'fassung-{fassung}'
            try:
                ziel.mkdir(parents=True, exist_ok=False)
                break
            except FileExistsError:
                fassung += 1
        (ziel / 'voranmeldung.xml').write_bytes(xml)
        (ziel / 'pruefbericht.json').write_text(text, encoding='utf-8')
        print(f'XML und Prüfbericht erstellt: {ziel}. Belegprüfung offen; Absenden nur durch den Nutzer.')
        return 0
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
