#!/usr/bin/env python3
"""Lokale Vorbereitung eines deutschen Steuerpakets, ohne Abgabe oder Netzwerk."""
import argparse
import calendar
import io
import json
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_DOWN
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# Gemeinsames Profilwerkzeug; keine Kopie von Firmendaten oder Pfadlogik.
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
import profil as profilwerkzeug
from belegexport import cent, lese
from klassifikation import Einordnung, NULL, klassifiziere

STAND = '2026-12-29'
ELSTER = 'https://www.elster.de/elsterweb/helpGlobal?themaGlobal=help_ustva_2026'
FUNDSTELLEN = {
    '81': '§ 12 Abs. 1 UStG; USt 1 A 2026 Zeile 13',
    '86': '§ 12 Abs. 2 UStG; USt 1 A 2026 Zeile 14',
    '41': '§ 4 Nr. 1b, § 6a, § 18b UStG; USt 1 A 2026 Zeile 19',
    '21': '§ 3a Abs. 2, § 18b Satz 1 Nr. 2 UStG; USt 1 A 2026 Zeile 35',
    '45': '§ 3c, § 3a Abs. 5, § 18j UStG; USt 1 A 2026 Zeile 36',
    '48': '§ 19 Abs. 1 UStG; USt 1 A 2026 Zeile 23',
    '46': '§ 13b Abs. 1 UStG; USt 1 A 2026 Zeile 30',
    '47': '§ 13b Abs. 1 und 5 UStG; USt 1 A 2026 Zeile 30',
    '84': '§ 13b Abs. 2 Nr. 1 UStG; USt 1 A 2026 Zeile 32',
    '85': '§ 13b Abs. 2 Nr. 1 und Abs. 5 UStG; USt 1 A 2026 Zeile 32',
    '66': '§ 15 Abs. 1 Satz 1 Nr. 1 UStG; USt 1 A 2026 Zeile 38',
    '67': '§ 15 Abs. 1 Satz 1 Nr. 4 UStG; USt 1 A 2026 Zeile 41',
    '83': '§ 18 Abs. 1 UStG; USt 1 A 2026 Zeile 50; ohne Kz 39 und Sonderfälle',
}
BASEN = {'81', '86', '41', '21', '45', '48', '46', '84'}


def zeitraum_grenzen(zeitraum):
    treffer = re.fullmatch(r'(\d{4})-(?:(0[1-9]|1[0-2])|Q([1-4]))', zeitraum)
    if not treffer:
        raise ValueError('Zeitraum muss JJJJ-MM oder JJJJ-Q1 bis JJJJ-Q4 sein')
    jahr = int(treffer[1])
    if jahr != 2026:
        raise ValueError('Formularstand nur für 2026 geprüft; anderes Jahr erst fachlich aktualisieren')
    monat = int(treffer[2]) if treffer[2] else (int(treffer[3]) - 1) * 3 + 1
    ende = monat if treffer[2] else monat + 2
    return date(jahr, monat, 1), date(jahr, ende, calendar.monthrange(jahr, ende)[1])


def ausgang(beleg, angaben, kleinunternehmer):
    if 'ausgangsart' not in angaben or 'ausgangssatz' not in angaben:
        raise ValueError(f'{beleg.id}: ausgangsart und ausgangssatz fehlen')
    art, satz = angaben['ausgangsart'], Decimal(angaben['ausgangssatz'])
    if kleinunternehmer and art != 'inland':
        raise ValueError(f'{beleg.id}: grenzüberschreitender Kleinunternehmerfall nicht unterstützt')
    if art == 'inland' and satz not in ((NULL,) if kleinunternehmer else (Decimal(7), Decimal(19))):
        raise ValueError(f'{beleg.id}: Inlandssatz muss zum Kleinunternehmerstatus passen')
    if art in ('eu-lieferung', 'eu-dienstleistung') and satz != 0:
        raise ValueError(f'{beleg.id}: EU-B2B muss ohne deutsche Steuer geprüft sein')
    if beleg.steuersatz is not None and beleg.steuersatz != satz:
        raise ValueError(f'{beleg.id}: ausgangssatz widerspricht Steuer in %')
    steuer = cent(beleg.brutto * satz / (100 + satz))
    kz = ('48' if kleinunternehmer else ('81' if satz == 19 else '86')) if art == 'inland' else {
        'eu-lieferung': '41', 'eu-dienstleistung': '21', 'oss': '45'}[art]
    return Einordnung(kz, satz, beleg.brutto - steuer, steuer, NULL,
                      angaben['begründung'], FUNDSTELLEN[kz])


def berechne(p, belege, zeitraum):
    start, ende = zeitraum_grenzen(zeitraum)
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Ungültiges Profil: ' + '; '.join(fehler))
    if p['firma']['sitzland'] != 'DE':
        raise ValueError('steuerpaket-de unterstützt nur Sitzland DE')
    modul = p.get('module', {}).get('steuerpaket-de')
    if modul is None:
        raise ValueError('Profilabschnitt module.steuerpaket-de fehlt')
    turnus = 'vierteljährlich' if 'Q' in zeitraum else 'monatlich'
    if modul['turnus'] != turnus:
        raise ValueError('Zeitraum passt nicht zum Turnus des Moduls')
    if p['steuer']['ustva_turnus'] not in (turnus, 'keine'):
        raise ValueError('Modulturnus widerspricht steuer.ustva_turnus')
    for regel in modul['vorsteuer_ausnahmen']:
        try:
            re.compile(regel['muster'])
        except re.error as fehler:
            raise ValueError(f'Ungültiges Regelmuster: {fehler}') from fehler
    export_ids = {b.id for b in belege}
    belegangaben = modul.get('belegangaben', {})
    for beleg_id in sorted(belegangaben.keys() - export_ids):
        a = belegangaben[beleg_id]
        if (('steuerdatum' in a and start <= date.fromisoformat(a['steuerdatum']) <= ende)
                or any(start <= date.fromisoformat(z['datum']) <= ende for z in a.get('zahlungen', []))):
            raise ValueError('Export unvollständig: ' + beleg_id)
    kz = {k: NULL for k in FUNDSTELLEN}
    zeilen = []
    einnahmen, ausgaben = NULL, NULL
    klein = p['steuer']['kleinunternehmer']
    hinweise = [
        'PRÜFEN: Entwurf, keine Abgabe. Vollständigkeit des Exports und Rechnungsinhalte bestätigen.',
        'PRÜFEN: 19-%-Negativliste ist eine Rechenannahme, kein Nachweis des Vorsteuerabzugs.',
        'PRÜFEN: EÜR zeigt nur belegbezogene Zahlungsströme inklusive Umsatzsteuer, keinen endgültigen Gewinn. '
        'AfA, Anlagen, Einlagen, Entnahmen, Steuerzahlungen/-erstattungen und § 11 EStG (Zehntagesregel) ergänzen.',
        'PRÜFEN: Kz 83 gilt für die unterstützten Fälle vor Anrechnung einer Sondervorauszahlung (Kz 39); '
        'weitere Steuerbeträge und Berichtigungen sind nicht erfasst.',
        'Bemessungsgrundlagen: Centanteile erst nach Summierung je Kennzahl weglassen '
        '(bei negativen Werten zum Nullpunkt); volle Euro laut ELSTER 2026, Allgemein. '
        'PRÜFEN: Richtung bei negativen Summen ist dort nicht ausdrücklich erläutert.',
    ]
    if p['steuer']['gewinnermittlung'] == 'bilanz':
        hinweise.append('Bilanzprofil: EÜR-Blatt ist nur eine Zahlungsübersicht und keine Gewinnermittlung.')
    for b in belege:
        übersteuerung = belegangaben.get(b.id, {})
        nachweis = ('Profil: steuerdatum; ' + übersteuerung.get('begründung', 'PRÜFEN: Nachweis fehlt')
                    if 'steuerdatum' in übersteuerung else
                    'PRÜFEN: Steuerdatum aus DATEV-Rechnungsdatum; steuerlichen Zeitpunkt bestätigen.')
        a = {'steuerdatum': b.datum.isoformat(), 'begründung': nachweis,
             'ausgangsart': 'inland', **übersteuerung}
        if b.typ == 'Rechnungsausgang' and 'ausgangssatz' not in a:
            if b.steuersatz is None:
                raise ValueError(f'{b.id}: Steuer in % fehlt; ausgangssatz erforderlich')
            a['ausgangssatz'] = str(b.steuersatz)
        if 'zahlungen' not in a:
            if p['steuer']['versteuerung'] == 'ist':
                raise ValueError(f'{b.id}: Zahlungen unbekannt; bei Ist-Versteuerung erforderlich')
            hinweise.append(f'PRÜFEN: {b.id}: Zahlungen unbekannt; in EÜR-Summen nicht enthalten.')
        steuerdatum = date.fromisoformat(a['steuerdatum'])
        zahlungen = [(date.fromisoformat(z['datum']), Decimal(z['betrag'])) for z in a.get('zahlungen', [])]
        if any(betrag == 0 or (betrag > 0) != (b.brutto > 0) for _, betrag in zahlungen):
            raise ValueError(f'{b.id}: Zahlungszeichen passt nicht zum Rechnungsbetrag')
        if abs(sum((v for _, v in zahlungen), NULL)) > abs(b.brutto):
            raise ValueError(f'{b.id}: Zahlungen übersteigen den Rechnungsbetrag')
        bezahlt = sum((v for d, v in zahlungen if start <= d <= ende), NULL) if 'zahlungen' in a else None
        steuerperiode = start <= steuerdatum <= ende
        ist_ausgang = b.typ == 'Rechnungsausgang'
        e = ausgang(b, a, klein) if ist_ausgang else klassifiziere(b, modul['vorsteuer_ausnahmen'], klein)
        if ist_ausgang and a['ausgangsart'] == 'oss' and not p['verkauf'].get('oss'):
            raise ValueError(f'{b.id}: OSS-Verkauf ohne OSS im Profil')
        basis, steuer, vorsteuer = NULL, NULL, NULL
        if ist_ausgang:
            if p['steuer']['versteuerung'] == 'ist' and e.art in ('81', '86'):
                # Je Zahlung Centgenauigkeit, unabhängig vom Rechnungsmonat.
                basis = sum((v - cent(v * e.satz / (100 + e.satz))
                             for d, v in zahlungen if start <= d <= ende), NULL)
            elif steuerperiode:
                basis = e.netto
            kz[e.art] += basis
            einnahmen += bezahlt or NULL
        else:
            if steuerperiode:
                vorsteuer = e.vorsteuer
                if e.art.startswith('rc-'):
                    basis, steuer = e.netto, e.steuer
                    k_basis, k_steuer = ('46', '47') if e.art == 'rc-eu' else ('84', '85')
                    kz[k_basis] += basis
                    kz[k_steuer] += steuer
                    kz['67'] += vorsteuer
                else:
                    kz['66'] += vorsteuer
            if e.art != 'privat':
                ausgaben += bezahlt or NULL
        # Auch ausgeschlossene und periodenfremde Zeilen bleiben im Prüfprotokoll sichtbar.
        zeilen.append((b, e, steuerdatum, bezahlt, basis, steuer, vorsteuer, nachweis))
    rohwerte = kz.copy()
    for k in BASEN:
        kz[k] = kz[k].quantize(Decimal('1'), rounding=ROUND_DOWN)
    kz['83'] = cent(kz['81'] * Decimal('0.19') + kz['86'] * Decimal('0.07')
                    + kz['47'] + kz['85'] - kz['66'] - kz['67'])
    return kz, rohwerte, zeilen, einnahmen, ausgaben, hinweise


def blatt(wb, name, kopf, zeilen):
    ws = wb.create_sheet(name)
    ws.append(kopf)
    for zeile in zeilen:
        ws.append(list(zeile))
    for reihe in ws:
        for zelle in reihe:
            # CSV und Profil sind Daten: auch '=...' bleibt Text, niemals Excel-Formel.
            if isinstance(zelle.value, str):
                zelle.data_type = 's'
            if isinstance(zelle.value, Decimal):
                zelle.number_format = '#,##0.00;[Red]-#,##0.00'
    for zelle in ws[1]:
        zelle.font = Font(bold=True, color='FFFFFF')
        zelle.fill = PatternFill('solid', fgColor='254E70')
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    for spalte in ws.columns:
        breite = min(75, max(14, max(len(str(c.value or '')) for c in spalte) + 2))
        ws.column_dimensions[get_column_letter(spalte[0].column)].width = breite
    return ws


def markdown(wert):
    return str(wert).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')


def erzeuge(p, zeitraum, ziel=None):
    # Vollständige Prüfung, bevor der erste Ausgabeordner angelegt wird.
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Ungültiges Profil: ' + '; '.join(fehler))
    modul = p.get('module', {}).get('steuerpaket-de')
    if modul is None:
        raise ValueError('Profilabschnitt module.steuerpaket-de fehlt')
    relativ = Path(modul['belegexport'])
    wurzel = profilwerkzeug.daten_pfad().resolve()
    quelle = (wurzel / relativ).resolve()
    if relativ.is_absolute() or '..' in relativ.parts or not quelle.is_relative_to(wurzel):
        raise ValueError('belegexport muss innerhalb von daten_pfad() liegen')
    belege = lese(quelle)
    kz, rohwerte, zeilen, einnahmen, ausgaben, hinweise = berechne(p, belege, zeitraum)
    ziel = Path(ziel) if ziel is not None else profilwerkzeug.daten_pfad('steuerpaket', zeitraum)
    excel = ziel / f'Steuerpaket_{zeitraum}.xlsx'
    protokoll = ziel / f'Prüfprotokoll_{zeitraum}.md'
    # Schmale Übergabe an das Modul ustva (Format in skills/ustva/SKILL.md).
    übergabe = ziel / 'kennzahlen.json'
    if excel.exists() or protokoll.exists() or übergabe.exists():
        raise ValueError('Zieldatei vorhanden; vorhandenes Paket schützen, anderes --ziel wählen')
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    blatt(wb, 'Übersicht', ['Angabe', 'Wert'], [
        ('Firma', p['firma']['name']), ('Zeitraum', zeitraum), ('Rechtsstand', STAND),
        ('Versteuerung', p['steuer']['versteuerung']), ('Status', 'PRÜFEN, nur Vorbereitung'),
        ('Kz 83 vor Sondervorauszahlung', kz['83']), ('Exportzeilen', len(belege)),
        ('Quelle', modul['belegexport']), ('Formularhilfe', ELSTER),
    ])
    kopf = ['Beleg-ID', 'Partner', 'Rechnungsnummer', 'Rechnungsdatum', 'Brutto EUR',
            'Einordnung', 'Satz %', 'Netto EUR', 'Rechnungssteuer/RC EUR',
            'Steuerdatum', 'Zahlung im Zeitraum EUR', 'Bemessungsgrundlage im Zeitraum EUR',
            'RC-Steuer im Zeitraum EUR', 'Vorsteuer im Zeitraum EUR',
            'Begründung', 'Fundstelle', 'Zeitpunktnachweis']
    for typ, name in [('Rechnungsausgang', 'Ausgang'), ('Rechnungseingang', 'Eingang-Vorsteuer')]:
        blatt(wb, name, kopf, [
            (b.id, b.partner, b.nummer, b.datum.isoformat(), b.brutto, e.art, e.satz,
             e.netto, e.steuer, d.isoformat(), bezahlt, basis, steuer, vst, e.grund,
             e.fundstelle, grund)
            for b, e, d, bezahlt, basis, steuer, vst, grund in zeilen if b.typ == typ
        ])
    blatt(wb, 'UStVA-Kennzahlen', ['Kennzahl', 'Betrag EUR', 'Vor Eurokürzung EUR', 'Fundstelle', 'Stand'], [
        (k, wert, rohwerte[k] if k in BASEN else wert, FUNDSTELLEN[k], STAND) for k, wert in kz.items()
    ])
    blatt(wb, 'EÜR', ['Zahlungsübersicht, unvollständig', 'EUR', 'Fundstelle'], [
        ('Betriebliche Einnahmen inklusive vereinnahmter Umsatzsteuer', einnahmen, '§ 4 Abs. 3, § 11 EStG'),
        ('Betriebliche Ausgaben inklusive bezahlter Umsatzsteuer', ausgaben, '§ 4 Abs. 3, § 11 EStG'),
        ('Belegbezogener Zahlungssaldo, kein endgültiger Gewinn', einnahmen - ausgaben, '§ 4 Abs. 3 EStG'),
    ] + [(h, None, '') for h in hinweise if 'Zahlungen unbekannt' in h])
    blatt(wb, 'Hinweise', ['Prüfhinweis'], [(h,) for h in hinweise])
    md = [f'# Prüfprotokoll {zeitraum}', '', f'Rechtsstand: {STAND}. Nur Vorbereitung.', '',
          *[f'- {h}' for h in hinweise], '',
          '| Beleg-ID | Art | Brutto EUR | Vorsteuer Zeitraum EUR | Begründung | Zeitpunktnachweis |',
          '|---|---|---:|---:|---|---|']
    for b, e, d, bezahlt, basis, steuer, vst, grund in zeilen:
        md.append('| ' + ' | '.join(markdown(v) for v in
                  (b.id, e.art, b.brutto, vst, e.grund + '; ' + e.fundstelle, grund)) + ' |')
    md += ['', '## Kennzahlen', '', '| Kz | EUR | Fundstelle |', '|---|---:|---|']
    md += [f'| {k} | {wert} | {FUNDSTELLEN[k]} |' for k, wert in kz.items()]
    md += ['', f'Formular und Rundung: [ELSTER-Hilfe 2026]({ELSTER}).', '']
    inhalt = io.BytesIO()
    wb.save(inhalt)
    ziel.mkdir(parents=True, exist_ok=True)
    # Exklusive Neuanlage schützt auch vor versehentlichem Überschreiben beim Wiederholungslauf.
    with excel.open('xb') as datei:
        datei.write(inhalt.getvalue())
    with protokoll.open('x', encoding='utf-8') as datei:
        datei.write('\n'.join(md))
    with übergabe.open('x', encoding='utf-8') as datei:
        json.dump({'zeitraum': zeitraum, 'kennzahlen': {k: format(w, '.2f') for k, w in kz.items()}},
                  datei, ensure_ascii=False, indent=2)
    return excel, protokoll


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zeitraum', required=True)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--ziel', type=Path)
    args = parser.parse_args(argv)
    try:
        p = profilwerkzeug.lade(args.profil)
        excel, protokoll = erzeuge(p, args.zeitraum, args.ziel)
    except (ValueError, OSError) as fehler:
        print(f'ABBRUCH: {fehler}', file=sys.stderr)
        return 1
    print(f'Vorbereitung erstellt: {excel}\nPrüfprotokoll: {protokoll}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
