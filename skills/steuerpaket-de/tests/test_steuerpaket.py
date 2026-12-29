import json
"""Erfundene Belege; Sollwerte unabhängig auf Papier hergeleitet, keine Produktivdaten."""
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest
import yaml

MODUL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODUL / 'scripts'))
import belegexport
import klassifikation
import steuerpaket


# Alle Beträge und Partner sind für diese Tests erfunden.
DATEN = """Beleg-ID;Belegart;Belegtyp;Geschäftspartner-Name;Rechnungs-Nr.;Rechnungsdatum;Rechnungsbetrag;WKZ;Herkunft;Buchungstext;Steuer in %
A1;R;Rechnungsausgang;Musterkunde Eins;A-1;10.11.2026;1.190,59;EUR;rechnung;Ware;19
A2;R;Rechnungsausgang;Musterkunde Zwei;A-2;11.11.2026;214,54;EUR;rechnung;Buch;7
A3;G;Rechnungsausgang;Musterkunde Eins;G-1;12.11.2026;119,00;EUR;gutschrift;Retoure;19
A4;R;Rechnungsausgang;Musterkunde EU;A-4;13.11.2026;300,00;EUR;rechnung;EU-Lieferung;0
A5;R;Rechnungsausgang;Musterkunde Beratung;A-5;14.11.2026;150,00;EUR;rechnung;EU-Dienstleistung;0
A6;R;Rechnungsausgang;Musterkunde Privat EU;A-6;15.11.2026;120,00;EUR;rechnung;OSS;20
E1;R;Rechnungseingang;Musterlieferant Büro;E-1;10.11.2026;119,00;EUR;rechnung;Büromaterial;19
E2;R;Rechnungseingang;Musterlieferant Bücher;E-2;11.11.2026;107,00;EUR;rechnung;Buch;7
E3;R;Rechnungseingang;Musterlieferant EU;E-3;12.11.2026;100,00;EUR;rechnung;EU-Abo;0
E4;R;Rechnungseingang;Musterlieferant Drittland;E-4;13.11.2026;50,00;EUR;rechnung;Drittland-Abo;0
E5;R;Rechnungseingang;Musterversicherung;E-5;14.11.2026;60,00;EUR;rechnung;Versicherungsbeitrag;0
E6;R;Rechnungseingang;Musterbank;E-6;15.11.2026;10,00;EUR;rechnung;Bankgebühr;0
E7;R;Rechnungseingang;Musterladen;E-7;16.11.2026;119,00;EUR;rechnung;privater Einkauf;19
E8;G;Rechnungseingang;Musterlieferant Büro;EG-8;17.11.2026;23,80;EUR;gutschrift;Retoure;19
E9;R;Rechnungseingang;Musterpost;E-9;18.11.2026;5,00;EUR;rechnung;Porto;0
E10;R;Rechnungseingang;Musterbetrieb Klein;E-10;19.11.2026;80,00;EUR;rechnung;Kleinunternehmer;0
"""


def regel(muster, satz, **zusatz):
    return {'feld': 'text', 'muster': muster, 'satz': satz,
            'begründung': 'Erfundener Beleg in der Testaufgabe geprüft',
            'fundstelle': '§ 15 UStG; Einzelregel laut Testfall', **zusatz}


@pytest.fixture
def fall(tmp_path, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    p = steuerpaket.profilwerkzeug.lade_musterfirma()
    m = p['module']['steuerpaket-de']
    m['belegexport'] = 'export.txt'
    (tmp_path / 'export.txt').write_text(DATEN, encoding='utf-8-sig')
    m['vorsteuer_ausnahmen'] = [
        regel(r'\bBuch\b', '7'),
        regel(r'\bEU-Abo\b', 'reverse-charge', rc_fall='eu-dienstleistung', rc_satz='19'),
        regel(r'\bDrittland-Abo\b', 'reverse-charge', rc_fall='drittland-dienstleistung', rc_satz='19'),
        regel(r'\b(Versicherungsbeitrag|Bankgebühr|Porto|Kleinunternehmer)\b', '0'),
        regel(r'\bprivater Einkauf\b', 'privat'),
    ]
    belege = belegexport.lese(tmp_path / 'export.txt')
    for b in belege:
        a = {'steuerdatum': b.datum.isoformat(), 'begründung': 'Leistung und Rechnung im November geprüft',
             'zahlungen': [{'datum': '2026-11-25', 'betrag': str(b.brutto)}]}
        if b.typ == 'Rechnungsausgang':
            a.update(ausgangsart={'A4': 'eu-lieferung', 'A5': 'eu-dienstleistung', 'A6': 'oss'}.get(b.id, 'inland'),
                     ausgangssatz=str(b.steuersatz))
        m['belegangaben'][b.id] = a
    return p, tmp_path, belege


def kennzahlen(excel):
    wb = openpyxl.load_workbook(excel, data_only=True)
    werte = {r[0]: Decimal(str(r[1])) for r in wb['UStVA-Kennzahlen'].iter_rows(min_row=2, values_only=True)}
    wb.close()
    return werte


def test_excel_musterfirma_alle_kennzahlen_von_hand(fall):
    p, tmp, _ = fall
    excel, protokoll = steuerpaket.erzeuge(p, '2026-11')
    # Kz81: 1190,59 - 190,09 = 1000,50 netto; Gutschrift 119/1,19 = 100.
    #       1000,50 - 100 = 900,50; Centanteil der SUMME weg => 900.
    # Kz86: 214,54 - 14,04 = 200,50 netto => 200 volle Euro.
    # Kz41: EU-Warenlieferung 300 ohne USt => 300.
    # Kz21: EU-B2B-Beratung 150 ohne USt => 150; OSS gehört nicht hierher.
    # Kz45: OSS 120 / 1,20 = 100 netto; ausländische USt 20 nicht in Kz83.
    # Kz48: kein eigener Kleinunternehmerstatus, also 0.
    # Kz46/47: EU-Abo 100 netto und 100 * 19/100 = 19 RC-Steuer.
    # Kz84/85: Drittland-Abo 50 netto und 50 * 19/100 = 9,50 RC-Steuer.
    # Kz66: Büro 119*19/119 = 19; Buch 107*7/107 = 7;
    #       Gutschrift -(23,80*19/119) = -3,80; Summe 22,20.
    #       Versicherung, Bank, Porto, Kleinlieferant und privat tragen je 0 bei.
    # Kz67: 19 + 9,50 aus beiden RC-Belegen = 28,50.
    # Kz83: 900*19% + 200*7% + 19 + 9,50 - 22,20 - 28,50 = 162,80.
    erwartet = {'81': '900', '86': '200', '41': '300', '21': '150', '45': '100', '48': '0',
                '46': '100', '47': '19', '84': '50', '85': '9.50', '66': '22.20',
                '67': '28.50', '83': '162.80'}
    assert kennzahlen(excel) == {k: Decimal(v) for k, v in erwartet.items()}
    übergabe = json.loads((excel.parent / 'kennzahlen.json').read_text(encoding='utf-8'))
    assert übergabe == {'zeitraum': '2026-11', 'kennzahlen': {k: f'{Decimal(v):.2f}' for k, v in erwartet.items()}}
    wb = openpyxl.load_workbook(excel, data_only=True)
    assert wb.sheetnames == ['Übersicht', 'Ausgang', 'Eingang-Vorsteuer', 'UStVA-Kennzahlen', 'EÜR', 'Hinweise']
    assert wb['Ausgang'].max_row == 7
    assert wb['Eingang-Vorsteuer'].max_row == 11
    assert all(r[14] and r[15] and r[16] for r in wb['Eingang-Vorsteuer'].iter_rows(min_row=2, values_only=True))
    # EÜR-Bruttozuflüsse: 1190,59 + 214,54 - 119 + 300 + 150 + 120 = 1856,13.
    # Abflüsse: 119 + 107 + 100 + 50 + 60 + 10 - 23,80 + 5 + 80 = 507,20.
    # Privatbeleg ausgeschlossen. Zahlungssaldo: 1856,13 - 507,20 = 1348,93.
    assert [Decimal(str(wb['EÜR'].cell(r, 2).value)) for r in (2, 3, 4)] == [
        Decimal('1856.13'), Decimal('507.20'), Decimal('1348.93')]
    wb.close()
    text = protokoll.read_text()
    assert text.count('| E') >= 10
    assert 'PRÜFEN' in text and '§ 13b' in text
    assert excel.parent == tmp / 'steuerpaket' / '2026-11'


def test_ist_versteuerung_teilzahlung_und_alte_rechnung(fall):
    p, tmp, _ = fall
    p['steuer']['versteuerung'] = 'ist'
    a = p['module']['steuerpaket-de']['belegangaben']
    a['A1']['steuerdatum'] = '2026-10-10'
    a['A1']['zahlungen'] = [{'datum': '2026-11-25', 'betrag': '595.00'},
                             {'datum': '2026-12-25', 'betrag': '595.59'}]
    a['A2']['zahlungen'] = []
    # November: 595/1,19 = 500 netto, minus 100 Gutschrift => Kz81 400.
    # Kz86 ohne Zahlung = 0. Unveränderte RC-Salden heben sich auf.
    # Kz83 = 400*19% - 22,20 = 53,80.
    excel, _ = steuerpaket.erzeuge(p, '2026-11')
    kz = kennzahlen(excel)
    assert (kz['81'], kz['86'], kz['83']) == (Decimal(400), Decimal(0), Decimal('53.80'))
    assert kz['41'] == 300 and kz['21'] == 150  # § 18b unabhängig von Ist-Versteuerung.
    assert kz['66'] == Decimal('22.20')  # Eingangsseite nicht nach Zahlung verschieben.


@pytest.mark.parametrize('versteuerung,steuerdatum,zahlungsdatum', [
    ('ist', '2026-10-10', '2026-11-25'),
    ('soll', '2026-11-01', '2026-12-25'),
])
def test_unvollständiger_export_stoppt_vor_dem_schreiben(fall, versteuerung, steuerdatum, zahlungsdatum):
    p, tmp, _ = fall
    p['steuer']['versteuerung'] = versteuerung
    a = p['module']['steuerpaket-de']['belegangaben']['A1']
    a['steuerdatum'] = steuerdatum
    a['zahlungen'][0]['datum'] = zahlungsdatum
    export = '\n'.join(zeile for zeile in DATEN.splitlines() if not zeile.startswith('A1;'))
    (tmp / 'export.txt').write_text(export, encoding='utf-8-sig')
    with pytest.raises(ValueError, match='Export unvollständig: A1'):
        steuerpaket.erzeuge(p, '2026-11', tmp / 'kein-ergebnis')
    assert not (tmp / 'kein-ergebnis').exists()


def test_quartal_über_monatsgrenzen(fall):
    p, tmp, _ = fall
    p['steuer']['ustva_turnus'] = 'vierteljährlich'
    p['module']['steuerpaket-de']['turnus'] = 'vierteljährlich'
    a = p['module']['steuerpaket-de']['belegangaben']
    a['A1']['steuerdatum'] = '2026-10-10'
    a['A2']['steuerdatum'] = '2026-12-31'
    a['E1']['steuerdatum'] = '2027-01-01'
    # Ausgang weiterhin Kz81 900/Kz86 200; Kz66 nur 7 - 3,80 = 3,20.
    # Kz83 = 171 + 14 - 3,20 = 181,80; RC hebt sich unverändert auf.
    excel, _ = steuerpaket.erzeuge(p, '2026-Q4')
    kz = kennzahlen(excel)
    assert kz['81'] == 900 and kz['86'] == 200
    assert kz['66'] == Decimal('3.20') and kz['83'] == Decimal('181.80')


def test_kleinunternehmer_rc_schuld_ohne_vorsteuer(fall):
    p, tmp, belege = fall
    p['steuer']['kleinunternehmer'] = True
    p['steuer']['ustva_turnus'] = 'keine'
    p['steuer']['dauerfristverlängerung'] = False
    p['verkauf']['oss'] = False
    # Nur Eingänge: Umsatzsteuer des Lieferanten bleibt Aufwand, nie eigene Vorsteuer.
    belege = [b for b in belege if b.typ == 'Rechnungseingang']
    a = p['module']['steuerpaket-de']['belegangaben']
    p['module']['steuerpaket-de']['belegangaben'] = {b.id: a[b.id] for b in belege}
    result = steuerpaket.berechne(p, belege, '2026-11')
    kz = result[0]
    # Kz66 und 67 = 0; Kz47 19 + Kz85 9,50 bleiben geschuldet => Kz83 28,50.
    assert kz['66'] == 0 and kz['67'] == 0 and kz['83'] == Decimal('28.50')
    assert kz['47'] == 19 and kz['85'] == Decimal('9.50')


def test_kleinunternehmer_ausgang_steuerfrei(fall):
    p, tmp, belege = fall
    p['steuer']['kleinunternehmer'] = True
    p['steuer']['ustva_turnus'] = 'keine'
    p['steuer']['dauerfristverlängerung'] = False
    p['verkauf']['oss'] = False
    from dataclasses import replace
    b = replace(belege[0], steuersatz=Decimal(0))
    p['module']['steuerpaket-de']['belegangaben']['A1']['ausgangssatz'] = '0'
    p['module']['steuerpaket-de']['belegangaben'] = {'A1': p['module']['steuerpaket-de']['belegangaben']['A1']}
    kz = steuerpaket.berechne(p, [b], '2026-11')[0]
    # 1190,59 vollständig steuerfreier Umsatz => Kz48 1190; Kz81/Kz83 0.
    assert kz['48'] == 1190 and kz['81'] == 0 and kz['83'] == 0


def test_rundung_erst_nach_summe_und_negative_gutschrift(fall):
    from dataclasses import replace
    p, _, belege = fall
    zwei = [replace(b, brutto=Decimal('1.18'), steuersatz=Decimal(19)) for b in belege[:2]]
    a = p['module']['steuerpaket-de']['belegangaben']
    p['module']['steuerpaket-de']['belegangaben'] = {b.id: a[b.id] for b in zwei}
    for b in zwei:
        p['module']['steuerpaket-de']['belegangaben'][b.id].update(ausgangssatz='19', zahlungen=[])
    # Je 1,18 - 0,19 = 0,99; 1,98 insgesamt => 1 Euro, nicht 0+0.
    kz = steuerpaket.berechne(p, zwei, '2026-11')[0]
    assert kz['81'] == 1 and kz['83'] == Decimal('0.19')
    assert belegexport.cent(Decimal('0.005')) == Decimal('0.01')
    assert belegexport.cent(Decimal('-0.005')) == Decimal('-0.01')
    g = replace(zwei[0], brutto=Decimal('-1.18'), art='G')
    p['module']['steuerpaket-de']['belegangaben'] = {g.id: a[g.id]}
    # -0,99 netto => Centanteil weggelassen = 0, mit ausdrücklichem Prüfhinweis.
    assert steuerpaket.berechne(p, [g], '2026-11')[0]['81'] == 0


@pytest.mark.parametrize('änderung,erwartet', [
    (lambda m: m['belegangaben']['A1'].update(zahlungen='unbekannt'), 'Ungültiges Profil'),
    (lambda m: m['belegangaben']['A1'].update(steuerdatum='2026-02-30'), 'Ungültiges Profil'),
    (lambda m: m['vorsteuer_ausnahmen'][0].update(muster='['), 'Regelmuster'),
    (lambda m: m['belegangaben']['A1']['zahlungen'][0].update(betrag='-1.00'), 'Zahlungszeichen'),
    (lambda m: m['belegangaben']['A1']['zahlungen'][0].update(betrag='9999.00'), 'übersteigen'),
    (lambda m: m['belegangaben']['A1'].update(ausgangssatz='7'), 'widerspricht'),
    (lambda m: m.update(belegexport='../export.txt'), 'innerhalb'),
    (lambda m: m.update(turnus='vierteljährlich'), 'Turnus'),
])
def test_fehler_vor_jedem_schreiben(fall, änderung, erwartet):
    p, tmp, _ = fall
    änderung(p['module']['steuerpaket-de'])
    with pytest.raises(ValueError, match=erwartet):
        steuerpaket.erzeuge(p, '2026-11', tmp / 'kein-ergebnis')
    assert not (tmp / 'kein-ergebnis').exists()


@pytest.mark.parametrize('alt,neu,erwartet', [
    ('Rechnungsbetrag;', 'Betrag;', 'fehlende Spalten.*Rechnungsbetrag'),
    ('119,00;EUR', '119,00;USD', 'Fremdwährung'),
    ('1.190,59', 'NaN', 'Zahlenwert'),
    ('1.190,59', '1190.59', 'Zahlenwert'),
    ('10.11.2026', '31.11.2026', 'Datum'),
    ('E10;R;', 'E1;R;', 'Doppelter Beleg'),
    ('E1;R;', 'E1;X;', 'Belegart'),
    ('Rechnungseingang', 'Sonstige', 'Belegtyp'),
])
def test_exportfehler_klar(tmp_path, alt, neu, erwartet):
    datei = tmp_path / 'export.txt'
    datei.write_text(DATEN.replace(alt, neu), encoding='utf-8-sig')
    with pytest.raises(ValueError, match=erwartet):
        belegexport.lese(datei)


def test_gutschrift_nicht_doppelt_negieren(tmp_path):
    datei = tmp_path / 'export.txt'
    datei.write_text(DATEN.replace('23,80;', '-23,80;'), encoding='utf-8')
    assert next(b for b in belegexport.lese(datei) if b.id == 'E8').brutto == Decimal('-23.80')


def test_erste_regel_partner_und_wortgrenzen(fall):
    p, _, belege = fall
    b = next(b for b in belege if b.id == 'E5')
    regeln = [dict(regel('^Musterversicherung$', '0'), feld='partner'), regel('.*', '19')]
    assert klassifikation.klassifiziere(b, regeln).satz == 0
    # Keine versehentliche Versicherungseinordnung durch Teilwort, expliziter Widerspruch stoppt.
    with pytest.raises(ValueError, match='widerspricht'):
        klassifikation.klassifiziere(b, [regel(r'\bVersicherung\b', '0')])


def test_formula_text_bleibt_text_und_paket_wird_nicht_überschrieben(fall):
    p, tmp, _ = fall
    p['firma']['name'] = '=1+2'
    excel, _ = steuerpaket.erzeuge(p, '2026-11')
    vorher = excel.read_bytes()
    wb = openpyxl.load_workbook(excel, data_only=False)
    assert wb['Übersicht']['B2'].data_type == 's'
    assert wb['Übersicht']['B2'].value == '=1+2'
    wb.close()
    with pytest.raises(ValueError, match='Zieldatei vorhanden'):
        steuerpaket.erzeuge(p, '2026-11')
    assert excel.read_bytes() == vorher


def test_cli_erzeugt_excel_im_tmp_path(fall):
    p, tmp, _ = fall
    profil = tmp / 'profil.yaml'
    profil.write_text(yaml.safe_dump(p, allow_unicode=True), encoding='utf-8')
    ergebnis = subprocess.run([sys.executable, str(MODUL / 'scripts/steuerpaket.py'),
                              '--zeitraum', '2026-11', '--profil', str(profil), '--ziel', str(tmp / 'cli')],
                             capture_output=True, text=True)
    assert ergebnis.returncode == 0, ergebnis.stderr
    assert kennzahlen(tmp / 'cli/Steuerpaket_2026-11.xlsx')['83'] == Decimal('162.80')


def test_fehlender_export_kein_ergebnis(fall):
    p, tmp, _ = fall
    p['module']['steuerpaket-de']['belegexport'] = 'fehlt.txt'
    with pytest.raises(FileNotFoundError):
        steuerpaket.erzeuge(p, '2026-11', tmp / 'ziel')
    assert not (tmp / 'ziel').exists()


def test_symlink_aus_datenwurzel_wird_abgewiesen(fall, tmp_path_factory):
    p, tmp, _ = fall
    fremd = tmp_path_factory.mktemp('fremd') / 'export.txt'
    fremd.write_text(DATEN, encoding='utf-8')
    (tmp / 'link.txt').symlink_to(fremd)
    p['module']['steuerpaket-de']['belegexport'] = 'link.txt'
    with pytest.raises(ValueError, match='innerhalb'):
        steuerpaket.erzeuge(p, '2026-11')


def test_rc_braucht_fall_und_satz(fall):
    p, _, _ = fall
    p['module']['steuerpaket-de']['vorsteuer_ausnahmen'][1].pop('rc_fall')
    assert steuerpaket.profilwerkzeug.prüfe(p)[0]


@pytest.mark.parametrize('art,betrag,währung,fehler', [
    ('R', '119,00', '', None),
    ('', '-119,00', '', None),
    ('', '119,00', '', 'Belegart'),
    ('', '0,00', '', 'Belegart'),
    ('R', '119,00', 'USD', 'Fremdwährung'),
])
def test_datev_leere_währung_und_belegart(tmp_path, art, betrag, währung, fehler):
    datei = tmp_path / 'export.txt'
    datei.write_text(DATEN.splitlines()[0] + '\n' +
                    f'T1;{art};Rechnungsausgang;Musterkunde;T-1;10.11.2026;{betrag};{währung};;;19\n',
                    encoding='utf-8')
    if fehler:
        with pytest.raises(ValueError, match=fehler):
            belegexport.lese(datei)
    else:
        b, = belegexport.lese(datei)
        assert b.art == ('G' if betrag.startswith('-') else 'R')
        assert b.brutto == Decimal('-119.00' if betrag.startswith('-') else '119.00')


@pytest.mark.parametrize('fallart', ['ohne', 'leer', 'teilweise', 'übersteuert', 'ist', 'satz-fehlt'])
def test_belegangaben_als_optionale_übersteuerung(fall, fallart):
    p, tmp, _ = fall
    m = p['module']['steuerpaket-de']
    m.pop('belegangaben')
    export = '\n'.join(z for z in DATEN.splitlines()
                       if z.split(';')[0] in ('Beleg-ID', 'A1', 'A2', 'A3', 'E1'))
    if fallart == 'leer':
        m['belegangaben'] = {}
    if fallart == 'teilweise':
        m['belegangaben'] = {'A1': {'zahlungen': []}}
    if fallart == 'übersteuert':
        m['belegangaben'] = {'A1': {'steuerdatum': '2026-10-10',
                                   'begründung': 'Leistung im Oktober geprüft'}}
    if fallart == 'ist':
        p['steuer']['versteuerung'] = 'ist'
    if fallart == 'satz-fehlt':
        export = export.replace('Ware;19', 'Ware;')
    (tmp / 'export.txt').write_text(export, encoding='utf-8')
    ziel = tmp / 'ergebnis'
    if fallart in ('ist', 'satz-fehlt'):
        with pytest.raises(ValueError, match='Zahlungen unbekannt' if fallart == 'ist' else 'Steuer in %'):
            steuerpaket.erzeuge(p, '2026-11', ziel)
        assert not ziel.exists()
        return
    excel, _ = steuerpaket.erzeuge(p, '2026-11', ziel)
    kz = kennzahlen(excel)
    # Standard: 1000,50 - 100 = 900,50 => Kz81 900; Kz86 200; Kz66 19.
    # Kz83: 900*19% + 200*7% - 19 = 166. Oktober-Übersteuerung:
    # A1 entfällt, Kz81 -100; Kz83 -100*19% + 200*7% - 19 = -24.
    assert (kz['81'], kz['86'], kz['66'], kz['83']) == (
        Decimal(-100 if fallart == 'übersteuert' else 900), Decimal(200), Decimal(19),
        Decimal(-24 if fallart == 'übersteuert' else 166))
    wb = openpyxl.load_workbook(excel, data_only=True)
    nachweis = wb['Ausgang']['Q2'].value
    assert ('Leistung im Oktober geprüft' if fallart == 'übersteuert' else 'Rechnungsdatum') in nachweis
    assert wb['Ausgang']['J2'].value == ('2026-10-10' if fallart == 'übersteuert' else '2026-11-10')
    assert wb['Ausgang']['K2'].value == (0 if fallart == 'teilweise' else None)
    assert wb['Eingang-Vorsteuer']['K2'].value is None
    assert any('PRÜFEN' in str(r[0]) and 'Zahlungen unbekannt' in str(r[0])
               for r in wb['EÜR'].iter_rows(values_only=True))
    wb.close()
