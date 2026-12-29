"""Ausschließlich erfundene Kennzahlen der Musterfirma, keine Portalzugriffe."""
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml

DATEI = Path(__file__).parents[1] / 'scripts' / 'ustva_xml.py'
SPEC = importlib.util.spec_from_file_location('abgaben_ustva', DATEI)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


@pytest.fixture
def p():
    return m.profilwerkzeug.lade_musterfirma()


@pytest.fixture
def daten():
    return {'zeitraum': '2026-09', 'kennzahlen': {
        '81': '1000.00', '86': '200.00', '41': '300.00', '43': '400.00',
        '46': '100.00', '47': '19.00', '84': '200.00', '85': '38.00',
        '66': '50.00', '67': '57.00', '83': '154.00'}}


def test_vollständige_xml_aus_musterfirma(daten, p):
    xml, bericht = m.erzeuge(daten, p, '2026-10-01')
    assert b'ISO-8859-15' in xml and b'<Elster' not in xml
    wurzel = ET.fromstring(xml)
    ns = {'u': 'http://finkonsens.de/elster/elsteranmeldung/ustva/v2026'}
    assert wurzel.tag == '{' + ns['u'] + '}Anmeldungssteuern'
    assert wurzel.attrib == {'version': '2026'}
    assert [el.tag.split('}')[1] for el in wurzel] == ['Erstellungsdatum', 'DatenLieferant', 'Steuerfall']
    assert wurzel.find('u:Erstellungsdatum', ns).text == '20261001'
    assert wurzel.find('.//u:Unternehmer/u:Bezeichnung', ns).text == p['firma']['name']
    assert wurzel.find('.//u:Unternehmer/u:Name', ns).text == p['person']['nachname']
    assert wurzel.find('.//u:Unternehmer/u:Str', ns).text == 'Beispielallee'
    assert wurzel.find('.//u:Unternehmer/u:Hausnummer', ns).text == '7'
    assert wurzel.find('.//u:Steuernummer', ns).text == '1112034567890'
    kz = wurzel.find('.//u:Umsatzsteuervoranmeldung', ns)
    assert [el.tag.split('}')[1] for el in kz][3:] == ['Kz' + nr for nr in m.REIHENFOLGE if nr in daten['kennzahlen']]
    assert wurzel.find('.//u:Kz81', ns).text == '1000'
    assert wurzel.find('.//u:Kz83', ns).text == '154.00'
    assert bericht['finanzamt'] == p['firma']['finanzamt']
    assert bericht['belegprüfung'] == 'UNGEPRÜFT'


@pytest.mark.parametrize('feld', ['name', 'finanzamt', 'steuernummer'])
def test_pflichtstammdaten(daten, p, feld):
    p['firma'][feld] = ''
    with pytest.raises(ValueError):
        m.erzeuge(daten, p)


@pytest.mark.parametrize('nr,wert', [('83', '154.01'), ('81', '1000.01'), ('67', '58.00'),
                                    ('47', '7.00'), ('66', 50), ('66', 'NaN'), ('66', '50,00'),
                                    ('99', '0.00'), ('10', '0.00')])
def test_plausibilitätsfehler(daten, p, nr, wert):
    daten['kennzahlen'][nr] = wert
    with pytest.raises(ValueError):
        m.erzeuge(daten, p)


@pytest.mark.parametrize('nr', ['83', '81', '66', '46', '85'])
def test_fehlende_kennzahl(daten, p, nr):
    del daten['kennzahlen'][nr]
    with pytest.raises(ValueError):
        m.erzeuge(daten, p)


def test_keine_stille_bundeslandannahme(daten, p):
    p['module']['ustva'] = {}
    with pytest.raises(ValueError, match='13-stellige'):
        m.erzeuge(daten, p)
    p['firma']['steuernummer'] = '1112034567890'
    assert m.erzeuge(daten, p)[0]


def test_vierteljahr_und_berichtigung(daten, p):
    daten.update(zeitraum='2026-Q3', berichtigungsgrund='Erfundener Test einer Rechnungskorrektur')
    daten['kennzahlen']['10'] = '1.00'
    with pytest.raises(ValueError, match='Turnus|turnus'):
        m.erzeuge(daten, p)
    p['steuer']['ustva_turnus'] = 'vierteljährlich'
    assert b'<Zeitraum>43</Zeitraum>' in m.erzeuge(daten, p)[0]


def test_sondervorauszahlung_nur_mit_nachweis(daten, p):
    daten['kennzahlen'].update({'39': '40.00', '83': '114.00'})
    with pytest.raises(ValueError, match='Kz 39'):
        m.erzeuge(daten, p)
    daten['letzter_zeitraum_dauerfrist'] = True
    assert b'<Kz83>114.00</Kz83>' in m.erzeuge(daten, p)[0]


def test_nullmeldung_und_erstattung(p):
    daten = {'zeitraum': '2026-09', 'kennzahlen': {'81': '0.00', '66': '0.00', '83': '0.00'}}
    assert b'<Kz83>0.00</Kz83>' in m.erzeuge(daten, p)[0]
    daten['kennzahlen'].update({'66': '42.00', '83': '-42.00'})
    assert b'<Kz83>-42.00</Kz83>' in m.erzeuge(daten, p)[0]


def test_xml_escaping_und_ungültige_anschrift(daten, p):
    p['firma']['name'] = 'Erfundene Wärme & Licht <Test>'
    xml, _ = m.erzeuge(daten, p)
    assert b'&amp;' in xml and b'&lt;Test&gt;' in xml and 'Wärme' in xml.decode('iso-8859-15')
    p['firma']['anschrift']['straße'] = 'Ohne Hausnummer'
    with pytest.raises(ValueError):
        m.erzeuge(daten, p)


def test_centrest_reverse_charge(p):
    daten = {'zeitraum': '2026-09', 'kennzahlen': {'81': '0.00', '66': '0.00', '83': '0.00',
             '46': '0.00', '47': '0.06', '67': '0.06'}}
    assert b'<Kz47>0.06</Kz47>' in m.erzeuge(daten, p)[0]


def test_cli_fehlende_datei_kein_schreiben(tmp_path, monkeypatch, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    assert m.main(['--profil', str(pfad), '--zeitraum', '2026-09']) == 2
    assert not (tmp_path / 'daten').exists()


def test_cli_erzeugt_datei_und_bericht_ohne_überschreiben(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe = tmp_path / 'steuerpaket' / '2026-09'
    eingabe.mkdir(parents=True)
    (eingabe / 'kennzahlen.json').write_text(json.dumps(daten), encoding='utf-8')
    args = ['--profil', str(pfad), '--zeitraum', '2026-09']
    assert m.main(args) == 0
    ziel = tmp_path / 'ustva' / '2026-09' / 'fassung-1'
    assert sorted(x.name for x in ziel.iterdir()) == ['pruefbericht.json', 'voranmeldung.xml']
    vorher = (ziel / 'voranmeldung.xml').read_bytes()
    ET.fromstring(vorher)
    assert m.main(args + ['--ausführen']) == 0
    assert (ziel / 'voranmeldung.xml').read_bytes() == vorher
    zweite = ziel.parent / 'fassung-2'
    zweite_dateien = {x.name: x.read_bytes() for x in zweite.iterdir()}
    abgabe = ziel.parent / 'abgabe'
    abgabe.mkdir()
    (abgabe / 'bestätigung.txt').write_text('Erfundener Testnachweis', encoding='utf-8')
    daten.update(berichtigungsgrund='Erfundene Rechnungskorrektur')
    daten['kennzahlen'].update({'10': '1.00', '66': '51.00', '83': '153.00'})
    korrektur = tmp_path / 'korrektur.json'
    korrektur.write_text(json.dumps(daten), encoding='utf-8')
    assert m.main(args + ['--eingabe', str(korrektur)]) == 0
    dritte = ziel.parent / 'fassung-3'
    assert b'<Kz10>1</Kz10>' in (dritte / 'voranmeldung.xml').read_bytes()
    assert b'<Kz83>153.00</Kz83>' in (dritte / 'voranmeldung.xml').read_bytes()
    assert json.loads((dritte / 'pruefbericht.json').read_text())['kennzahlen']['83'] == '153.00'
    assert (ziel / 'voranmeldung.xml').read_bytes() == vorher
    assert {x.name: x.read_bytes() for x in zweite.iterdir()} == zweite_dateien
    assert (abgabe / 'bestätigung.txt').read_text() == 'Erfundener Testnachweis'


def test_fehlerhafte_eingabe_schreibt_nichts(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe = tmp_path / 'steuerpaket' / '2026-09'
    eingabe.mkdir(parents=True)
    daten['kennzahlen']['83'] = '1.00'
    (eingabe / 'kennzahlen.json').write_text(json.dumps(daten), encoding='utf-8')
    assert m.main(['--profil', str(pfad), '--zeitraum', '2026-09']) == 2
    assert not (tmp_path / 'ustva').exists()


@pytest.mark.parametrize('zeitraum', ['../../fremd', '2026-13', '2026-Q5', '2025-01'])
def test_zeitraum_verhindert_falsche_dateipfade(tmp_path, monkeypatch, zeitraum):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    assert m.main(['--zeitraum', zeitraum]) == 2
    assert not (tmp_path / 'daten').exists()


@pytest.mark.parametrize('daten', [None, [], 'kein Objekt'])
def test_ungültiger_json_typ(daten, p):
    with pytest.raises(ValueError, match='JSON-Objekt'):
        m.erzeuge(daten, p)


def test_quellskripte_sind_python312_syntax():
    import ast
    root = Path(__file__).parents[2]
    for modul in ('ustva', 'oss', 'zm', 'steuerpaket-at', 'elster-nachricht'):
        dateien = list((root / modul).rglob('*.py'))
        assert dateien, f'Keine Python-Dateien für {modul} gefunden'
        for datei in dateien:
            ast.parse(datei.read_text(encoding='utf-8'), feature_version=(3, 12))


def test_berichtigungsgrund_null_ist_fehlend(daten, p):
    daten['kennzahlen']['10'] = '1.00'
    daten['berichtigungsgrund'] = None
    with pytest.raises(ValueError, match='berichtigungsgrund'):
        m.erzeuge(daten, p)


@pytest.mark.parametrize('basis,steuer', [('46', '47'), ('84', '85')])
def test_belegweise_rc_rundung_ergibt_prüfhinweis(p, basis, steuer):
    # Drei erfundene Rechnungen zu 5,34 EUR: jeweils 1,01 EUR Steuer.
    daten = {'zeitraum': '2026-09', 'kennzahlen': {
        '81': '0.00', '66': '0.00', '83': '0.00',
        basis: '16.00', steuer: '3.03', '67': '3.03'}}
    xml, bericht = m.erzeuge(daten, p)
    assert f'<Kz{steuer}>3.03</Kz{steuer}>'.encode() in xml
    assert any(f'Kz {basis}/{steuer}' in hinweis for hinweis in bericht['prüfhinweise'])
    daten['kennzahlen'][basis] = '-16.00'
    with pytest.raises(ValueError, match='negative RC-Korrekturen'):
        m.erzeuge(daten, p)


def test_oss_bruttopreis_rundung_mit_gruppendifferenz(p):
    datei = DATEI.parents[2] / 'oss' / 'scripts' / 'oss.py'
    spec = importlib.util.spec_from_file_location('oss_rundung', datei)
    oss = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oss)
    daten = {'zeitraum': '2026-Q3', 'abgrenzung_geprüft': True, 'oss': [{
        'land': 'AT', 'versandland': 'DE', 'kundenart': 'b2c', 'sondergebiet': False,
        'satzart': 'STANDARD', 'satz': '20.00', 'netto': '8.32', 'steuer': '1.67',
        'satz_fundstelle': 'Erfundener Testnachweis'}]}
    ergebnis = oss.vorbereiten(daten, p)
    assert ergebnis['gesamtsteuer'] == '1.67'
    assert ergebnis['länder'][0]['rundungsdifferenz'] == '0.01'
    daten['oss'][0]['steuer'] = '1.68'
    with pytest.raises(ValueError, match='Steuer stimmt nicht'):
        oss.vorbereiten(daten, p)


@pytest.mark.parametrize('zeitraum,teil', [('2027-01', '01'), ('2028-Q4', '44')])
def test_ustva_folgejahre_mit_jahresnamespace_und_prüfhinweis(daten, p, zeitraum, teil):
    daten['zeitraum'] = zeitraum
    p['steuer']['ustva_turnus'] = 'vierteljährlich' if 'Q' in zeitraum else 'monatlich'
    xml, bericht = m.erzeuge(daten, p)
    wurzel = ET.fromstring(xml)
    jahr = zeitraum[:4]
    ns = {'u': f'http://finkonsens.de/elster/elsteranmeldung/ustva/v{jahr}'}
    assert wurzel.tag == '{' + ns['u'] + '}Anmeldungssteuern'
    assert wurzel.attrib['version'] == jahr
    assert wurzel.find('.//u:Jahr', ns).text == jahr
    assert wurzel.find('.//u:Zeitraum', ns).text == teil
    assert 'Kennzahlen und Schema des Jahres prüfen' in bericht['prüfhinweise']


@pytest.mark.parametrize('zeitraum,frist', [
    ('2027-01', '2027-03-15'), ('2027-11', '2028-01-15'), ('2028-Q4', '2029-02-15'),
    ('2025-01', None)])
def test_at_jahresgrenze_und_folgejahresfristen(tmp_path, monkeypatch, p, zeitraum, frist):
    datei = DATEI.parents[2] / 'steuerpaket-at' / 'scripts' / 'uva_at.py'
    spec = importlib.util.spec_from_file_location('at_folgejahre', datei)
    at = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(at)
    p['verkauf']['auslandsregistrierungen'] = ['AT']
    p['module']['steuerpaket-at'] = {
        'steuernummer': '999999999', 'finanzamt': 'Finanzamt Test',
        'turnus': 'vierteljährlich' if 'Q' in zeitraum else 'monatlich'}
    daten = {'zeitraum': zeitraum, 'abgrenzung_geprüft': True,
             'kennzahlen': {nr: '0.00' for nr in at.PFLICHT}}
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    profil = tmp_path / 'profil.yaml'
    profil.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe = tmp_path / 'steuerpaket-at' / zeitraum
    eingabe.mkdir(parents=True)
    (eingabe / 'kennzahlen.json').write_text(json.dumps(daten), encoding='utf-8')
    args = ['--profil', str(profil), '--zeitraum', zeitraum, '--ausführen']
    if frist is None:
        with pytest.raises(ValueError, match='Zeitraum'):
            at.vorbereiten(daten, p)
        assert at.main(args) == 2
        assert not (eingabe / 'entwurf').exists()
    else:
        assert at.main(args) == 0
        ergebnis = json.loads((eingabe / 'entwurf' / 'eintragung.json').read_text())
        assert ergebnis['zeitraum'] == zeitraum
        assert ergebnis['grundfrist'] == frist
        daten['kennzahlen']['124'] = '0.00'
        with pytest.raises(ValueError, match='Sonderfälle gesperrt'):
            at.vorbereiten(daten, p)


# Beispiele der Wikipedia-Tabelle „Steuernummer“, zur Laufzeit zusammengesetzt (Datenschutz-Sperre).
LÄNDER = [
    ('Baden-Württemberg', '93/815/' + '08152', '2893081508152'), ('Bayern', '181/815/' + '08155', '9181081508155'),
    ('Berlin', '21/815/' + '08150', '1121081508150'), ('Brandenburg', '048/815/' + '08155', '3048081508155'),
    ('Bremen', '75/815/' + '08152', '2475081508152'), ('Hamburg', '02/815/' + '08156', '2202081508156'),
    ('Hessen', '013/815/' + '08153', '2613081508153'), ('Mecklenburg-Vorpommern', '079/815/' + '08151', '4079081508151'),
    ('Niedersachsen', '24/815/' + '08151', '2324081508151'), ('Nordrhein-Westfalen', '133/8150/' + '8159', '5133081508159'),
    ('Rheinland-Pfalz', '22/815/' + '08154', '2722081508154'), ('Saarland', '10/815/' + '08182', '1010081508182'),
    ('Sachsen', '201/123/' + '12340', '3201012312340'), ('Sachsen-Anhalt', '101/815/' + '08154', '3101081508154'),
    ('Schleswig-Holstein', '29/815/' + '08158', '2129081508158'), ('Thüringen', '151/815/' + '08156', '4151081508156'),
]


@pytest.mark.parametrize('land,landesform,elster', LÄNDER)
def test_steuernummer_aller_länder(land, landesform, elster):
    assert m.elster_steuernummer(landesform, land) == elster
    assert m.elster_steuernummer(elster, None) == elster


def test_falsches_landesschema_ist_fehler():
    with pytest.raises(ValueError, match='Landesschema'):
        m.elster_steuernummer('21/815/' + '08150', 'Bayern')
