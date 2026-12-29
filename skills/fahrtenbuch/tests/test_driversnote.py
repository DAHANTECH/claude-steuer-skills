"""Ausschließlich erfundene Fahrten. Exceldateien entstehen nur in tmp_path."""
import copy
import importlib.util
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
import yaml
from openpyxl import Workbook
from openpyxl.utils.datetime import to_excel, CALENDAR_MAC_1904

SKILL = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fahrtenbuch_driversnote', SKILL / 'scripts/driversnote.py')
dn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dn)
KOPF = ['Datum', 'Von', 'Nach', 'Zweck', 'Strecke', 'Typ']


@pytest.fixture
def profil():
    return dn.profilwerkzeug.lade_musterfirma()


def excel(tmp_path, zeilen, epoche=None):
    buch = Workbook()
    if epoche:
        buch.epoch = epoche
    for zeile in zeilen:
        buch.active.append(zeile)
    pfad = tmp_path / 'erfundene_fahrten.xlsx'
    buch.save(pfad)
    buch.close()
    return pfad


def auswertung(tmp_path, profil, zeilen, von=date(2026, 1, 1), bis=date(2026, 12, 31), **kw):
    pfad = excel(tmp_path, zeilen)
    fahrten, summe = dn.lese_export(pfad, profil['module']['fahrtenbuch']['fahrzeugkennung'])
    return dn.auswerten(fahrten, summe, profil, von, bis, **kw)


def codes(ergebnis):
    return {h['code'] for h in ergebnis['hinweise']}


def test_monat_jahr_und_eigenbeleg_mit_handrechnung(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['02.01.2026', 'Werkstatt', 'Lager', 'Material abholen', '12,50', 'Betrieblich'],
        ['03.01.2026', 'Wohnung', 'Park', 'Ausflug', 7, 'Privat'],
        ['02.02.2026', 'Lager', 'Werkstatt', 'Bauteile liefern', '20,25', 'Geschäftlich'],
        ['Gesamt', '', '', '', '39,75', ''],
    ])
    # Januar: 12,50 × 0,30 = 3,75; Februar: 20,25 × 0,30 = 6,075 -> 6,08.
    # Jahr: 32,75 × 0,30 = 9,825 -> 9,83. Privat: 7 km ohne Abzug.
    assert ergebnis['monate']['2026-01']['betrag_betrieblich'] == '3.75'
    assert ergebnis['monate']['2026-02']['betrag_betrieblich'] == '6.08'
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] == '9.83'
    assert ergebnis['jahre']['2026']['gesamt_km'] == '39.75'
    assert ergebnis['jahre']['2026']['kilometer']['privat'] == '7'
    assert len(ergebnis['eigenbelege']) == 2
    assert ergebnis['eigenbelege'][0]['aussteller'] == profil['firma']['name']
    assert ergebnis['eigenbelege'][0]['belegdatum'] is None
    assert ergebnis['eigenbelege'][0]['fahrtenzeilen'] == [2]
    assert 'MONAT_LEER' in codes(ergebnis)
    assert ergebnis['status'] == 'ENTWURF'


def test_jahreswechsel_trennt_jahre(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['31.12.2025', 'Halle', 'Lager', 'Inventur', 10, 'betrieblich'],
        ['01.01.2026', 'Lager', 'Halle', 'Rücktransport', 20, 'betrieblich'],
    ], von=date(2025, 12, 1), bis=date(2026, 1, 31))
    assert ergebnis['jahre']['2025']['betrag_betrieblich'] == '3.00'
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] == '6.00'
    assert set(ergebnis['monate']) == {'2025-12', '2026-01'}


@pytest.mark.parametrize('epoche', [None, CALENDAR_MAC_1904])
def test_start_stopp_excelzahlen_und_leere_zellen(tmp_path, profil, epoche):
    start = datetime(2026, 3, 5, 10, 0)
    ende = datetime(2026, 3, 5, 11, 0)
    umwandeln = (lambda d: to_excel(d, epoche)) if epoche else to_excel
    pfad = excel(tmp_path, [
        ['Fahrtenbericht'],
        ['Start', 'Stopp', 'Von', 'Nach', 'Zweck', 'Aktivität', 'Notiz', 'Strecke'],
        [umwandeln(start), umwandeln(ende), 'Halle', 'Lager', 'Geschäftlich', 'Waren liefern', None, 45.125],
    ], epoche)
    fahrten, summe = dn.lese_export(pfad, 'Musterwagen')
    assert fahrten[0]['start'] == start
    assert fahrten[0]['ende'] == ende
    assert fahrten[0]['km'] == Decimal('45.125')
    ergebnis = dn.auswerten(fahrten, summe, profil, date(2026, 3, 1), date(2026, 3, 31))
    # 45,125 × 0,30 = 13,5375 -> 13,54 EUR, keine Vorabrundung der Kilometer.
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] == '13.54'


@pytest.mark.parametrize('art', ['', 'unbekannt', 'nicht privat', 'Arbeitsweg'])
def test_unbekannte_zuordnung_und_arbeitsweg_sperren(tmp_path, profil, art):
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['02.01.2026', 'A', 'B', 'Fahrt', 12, art],
    ])
    assert ergebnis['status'] == 'PRÜFEN'
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] is None
    assert ergebnis['eigenbelege'] == []


def test_arbeitsweg_im_zweck_hat_vorrang(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['02.01.2026', 'Wohnung', 'Werkstatt', 'Arbeitsweg', 12, 'betrieblich'],
    ])
    assert ergebnis['fahrten'][0]['art'] == 'arbeitsweg'
    assert ergebnis['eigenbelege'] == []


def test_doppelfahrt_bleibt_sichtbar_aber_ohne_betrag(tmp_path, profil):
    fahrt = ['02.01.2026', 'A', 'B', 'Lieferung', 18, 'betrieblich']
    ergebnis = auswertung(tmp_path, profil, [KOPF, fahrt, fahrt])
    assert 'DOPPELT' in codes(ergebnis)
    assert len(ergebnis['fahrten']) == 2
    assert ergebnis['jahre']['2026']['gesamt_km'] == '36'
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] is None


@pytest.mark.parametrize('km', [0, 1201])
def test_unplausible_strecke(tmp_path, profil, km):
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['02.01.2026', 'A', 'B', 'Lieferung', km, 'betrieblich'],
    ])
    assert 'STRECKE' in codes(ergebnis)
    assert ergebnis['status'] == 'PRÜFEN'


def test_geschwindigkeit_und_überlappung(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [
        ['Start', 'Stopp', 'Von', 'Nach', 'Zweck', 'Aktivität', 'Strecke'],
        [datetime(2026, 1, 2, 10), datetime(2026, 1, 2, 11), 'A', 'B', 'geschäftlich', 'Lieferung', 200],
        [datetime(2026, 1, 2, 10, 30), datetime(2026, 1, 2, 12), 'B', 'C', 'privat', '', 20],
    ])
    assert {'ZEIT', 'ÜBERLAPPUNG'} <= codes(ergebnis)


def test_nachtfahrt_mit_enddatum(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [
        ['Start', 'Stopp', 'Von', 'Nach', 'Zweck', 'Aktivität', 'Strecke'],
        [datetime(2026, 1, 2, 23), datetime(2026, 1, 3, 1), 'A', 'B', 'geschäftlich', 'Lieferung', 100],
    ])
    assert 'ZEIT' not in codes(ergebnis)
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] == '30.00'


def test_kilometerstand_lücke_und_falsche_berichtssumme(tmp_path, profil):
    ergebnis = auswertung(tmp_path, profil, [KOPF + ['Kilometerstand Start', 'Kilometerstand Ende'],
        ['02.01.2026', 'A', 'B', 'Lieferung', 18, 'betrieblich', 100, 118],
        ['03.01.2026', 'B', 'C', 'Lieferung', 20, 'betrieblich', 125, 145],
        ['Gesamt', '', '', '', 40],
    ])
    assert {'LÜCKE', 'SUMME'} <= codes(ergebnis)
    assert ergebnis['eigenbelege'] == []


def test_firmenwagen_verwendet_jahreskostensatz(tmp_path, profil):
    profil['systeme']['fahrzeug'] = dn.FIRMENWAGEN
    ergebnis = auswertung(tmp_path, profil, [KOPF,
        ['02.01.2026', 'A', 'B', 'Lieferung', 100, 'betrieblich'],
        ['03.01.2026', 'B', 'C', 'Ausflug', 50, 'privat'],
        ['02.02.2026', 'A', 'B', 'Lieferung', 200, 'betrieblich'],
        ['03.02.2026', 'B', 'C', 'Ausflug', 50, 'privat'],
    ], kosten={'2026': {'gesamtkosten': '240.00', 'km_start': '1000', 'km_ende': '1400'}}, vollständig=True)
    # 240 EUR / 400 km = 0,60 EUR/km; betrieblich 300 km = 180, privat 100 km = 60.
    # Januar 100 × 0,60 = 60, nicht 240 × Monatsquote (100/150).
    assert ergebnis['jahre']['2026']['betrag_betrieblich'] == '180.00'
    assert ergebnis['jahre']['2026']['privatnutzungswert'] == '60.00'
    assert ergebnis['monate']['2026-01']['betrag_betrieblich'] == '60.00'
    assert ergebnis['monate']['2026-02']['privatnutzungswert'] == '30.00'
    assert ergebnis['eigenbelege'] == []


@pytest.mark.parametrize('kosten,vollständig,bis', [
    (None, True, date(2026, 12, 31)),
    ({'2026': {'gesamtkosten': 240, 'km_start': 100, 'km_ende': 120}}, False, date(2026, 12, 31)),
    ({'2026': {'gesamtkosten': 240, 'km_start': 100, 'km_ende': 120}}, True, date(2026, 1, 31)),
    ({'2026': {'gesamtkosten': 240, 'km_start': 100, 'km_ende': 999}}, True, date(2026, 12, 31)),
    ({'2025': {'gesamtkosten': 240, 'km_start': 100, 'km_ende': 120}}, True, date(2026, 12, 31)),
])
def test_firmenwagen_unvollständig_bricht_ab(tmp_path, profil, kosten, vollständig, bis):
    profil['systeme']['fahrzeug'] = dn.FIRMENWAGEN
    with pytest.raises(ValueError):
        auswertung(tmp_path, profil, [KOPF,
            ['02.01.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich'],
        ], kosten=kosten, vollständig=vollständig, bis=bis)


@pytest.mark.parametrize('wert', [-1, 'NaN', 'Infinity', '12 Meilen', '', None, '12 km extra'])
def test_ungültige_strecke_wird_nicht_still_übersprungen(tmp_path, wert):
    pfad = excel(tmp_path, [KOPF, ['02.01.2026', 'A', 'B', 'Lieferung', wert, 'betrieblich']])
    with pytest.raises(ValueError, match='Zeile 2'):
        dn.lese_export(pfad, 'Musterwagen')


@pytest.mark.parametrize('zeile', [
    ['31.02.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich'],
    ['02.01.2026', 'A', 'B', 'Lieferung', '=10+10', 'betrieblich'],
    ['Unbekannte Fußzeile'],
])
def test_fehlerhafte_exportzeilen_brechen_ab(tmp_path, zeile):
    with pytest.raises(ValueError):
        dn.lese_export(excel(tmp_path, [KOPF, zeile]), 'Musterwagen')


def test_fehlender_kopf_und_mehrere_fahrtenblätter(tmp_path):
    with pytest.raises(ValueError, match='Fahrtenblatt'):
        dn.lese_export(excel(tmp_path, [['Keine Fahrten']]), 'Musterwagen')
    buch = Workbook()
    for blatt in (buch.active, buch.create_sheet()):
        blatt.append(KOPF)
        blatt.append(['02.01.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich'])
    pfad = tmp_path / 'mehrere.xlsx'
    buch.save(pfad)
    buch.close()
    with pytest.raises(ValueError, match='Fahrtenblatt'):
        dn.lese_export(pfad, 'Musterwagen')


def test_fremdes_fahrzeug_wird_abgewiesen(tmp_path):
    pfad = excel(tmp_path, [KOPF + ['Fahrzeug'],
        ['02.01.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich', 'Anderer Wagen'],
    ])
    with pytest.raises(ValueError, match='Fahrzeug'):
        dn.lese_export(pfad, 'Musterwagen')


def test_österreich_und_fremder_zeitraum_werden_abgewiesen(tmp_path, profil):
    zeilen = [KOPF, ['02.01.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich']]
    with pytest.raises(ValueError, match='außerhalb'):
        auswertung(tmp_path, profil, zeilen, von=date(2026, 2, 1))
    profil['firma']['sitzland'] = 'AT'
    with pytest.raises(ValueError, match='deutsche Profile'):
        auswertung(tmp_path, profil, zeilen)


def cli_daten(tmp_path, monkeypatch, profil):
    daten = tmp_path / 'daten'
    daten.mkdir()
    export = excel(daten, [KOPF, ['02.01.2026', 'A', 'B', 'Lieferung', 20, 'betrieblich']])
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(profil, allow_unicode=True), encoding='utf-8')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(daten))
    args = [export.name, '--profil', str(pfad), '--von', '2026-01-01', '--bis', '2026-01-31',
            '--ziel', 'ausgabe/bericht.json']
    return daten, args


def test_cli_probelauf_schreibt_nichts_ausführen_schreibt_einmal(tmp_path, monkeypatch, profil, capsys):
    daten, args = cli_daten(tmp_path, monkeypatch, profil)
    vorher = set(daten.rglob('*'))
    assert dn.main(args) == 0
    assert set(daten.rglob('*')) == vorher
    assert 'PROBELAUF' in capsys.readouterr().err
    assert dn.main(args + ['--ausführen']) == 0
    ziel = daten / 'ausgabe/bericht.json'
    gespeichert = ziel.read_bytes()
    assert json.loads(gespeichert)['eigenbelege'][0]['betrag'] == '6.00'
    assert dn.main(args + ['--ausführen']) == 1
    assert ziel.read_bytes() == gespeichert


@pytest.mark.parametrize('relativ', ['../ausbruch.json', '/tmp/ausbruch.json', '.'])
def test_pfadschutz_gegen_ausbruch(tmp_path, monkeypatch, relativ):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    with pytest.raises(ValueError):
        dn.datenpfad(relativ)


def test_symlink_nach_außen_wird_abgewiesen(tmp_path, monkeypatch):
    daten = tmp_path / 'daten'
    daten.mkdir()
    außen = tmp_path / 'außen'
    außen.mkdir()
    (daten / 'link').symlink_to(außen, target_is_directory=True)
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(daten))
    with pytest.raises(ValueError, match='verlässt'):
        dn.datenpfad('link/bericht.json')


def test_fehlende_eingabe_schreibt_nichts(tmp_path, monkeypatch, profil, capsys):
    daten, args = cli_daten(tmp_path, monkeypatch, profil)
    args[0] = 'fehlt.xlsx'
    assert dn.main(args + ['--ausführen']) == 1
    assert not (daten / 'ausgabe').exists()
    assert 'ABBRUCH' in capsys.readouterr().err


def test_defektes_excel_schreibt_nichts(tmp_path, monkeypatch, profil, capsys):
    daten, args = cli_daten(tmp_path, monkeypatch, profil)
    (daten / args[0]).write_text('Erfundener beschädigter Export', encoding='utf-8')
    assert dn.main(args + ['--ausführen']) == 1
    assert not (daten / 'ausgabe').exists()
    assert 'ABBRUCH' in capsys.readouterr().err


def test_modulschema_verlangt_pkw_und_kennung(profil):
    assert dn.profilwerkzeug.prüfe(profil) == ([], [])
    falsch = copy.deepcopy(profil)
    falsch['module']['fahrtenbuch']['fahrzeugart'] = 'motorrad'
    assert dn.profilwerkzeug.prüfe(falsch)[0]
    falsch = copy.deepcopy(profil)
    falsch['module']['fahrtenbuch']['fahrzeugkennung'] = ' '
    assert dn.profilwerkzeug.prüfe(falsch)[0]
