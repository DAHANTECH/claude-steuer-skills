"""Erfundene Länderliste; keinerlei echte Umsätze oder Netzzugriffe."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

SPEC = importlib.util.spec_from_file_location('abgaben_oss', Path(__file__).parents[1] / 'scripts' / 'oss.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


@pytest.fixture
def p():
    return m.profilwerkzeug.lade_musterfirma()


@pytest.fixture
def daten():
    zeile = {'land': 'AT', 'versandland': 'DE', 'kundenart': 'b2c', 'sondergebiet': False,
             'satzart': 'STANDARD', 'satz': '20.00', 'netto': '100.00', 'steuer': '20.00',
             'satz_fundstelle': 'Erfundener Testnachweis, keine echte Satzprüfung'}
    return {'zeitraum': '2026-Q3', 'abgrenzung_geprüft': True, 'oss': [zeile, dict(zeile)]}


def test_aggregation_land_und_satz(daten, p):
    daten['oss'].append({**daten['oss'][0], 'satzart': 'REDUCED', 'satz': '10.00', 'steuer': '10.00'})
    ergebnis = m.vorbereiten(daten, p)
    assert ergebnis['gesamtsteuer'] == '50.00'
    assert len(ergebnis['länder']) == 2
    assert ergebnis['länder'][1]['netto'] == '200.00'
    assert ergebnis['frist'] == '2026-10-31'  # Samstag bleibt Samstag.
    assert ergebnis['erst_ab'] == '2026-10-01'


@pytest.mark.parametrize('feld,wert', [('land', 'CH'), ('versandland', 'AT'), ('kundenart', 'b2b'),
                                     ('sondergebiet', True), ('steuer', '19.99'), ('satz', 'NaN'),
                                     ('netto', '-1.00'), ('satz_fundstelle', '')])
def test_ungültige_zeile(daten, p, feld, wert):
    daten['oss'][0][feld] = wert
    with pytest.raises(ValueError):
        m.vorbereiten(daten, p)


def test_oss_sperre_im_profil(daten, p):
    p['verkauf']['oss'] = False
    with pytest.raises(ValueError, match='OSS erfordert'):
        m.vorbereiten(daten, p)


def test_nullmeldung_muss_explizit_sein(daten, p):
    daten['oss'] = []
    with pytest.raises(ValueError, match='Nullmeldung'):
        m.vorbereiten(daten, p)
    daten.update(nullmeldung=True, zeitraum='2026-Q4')
    ergebnis = m.vorbereiten(daten, p)
    assert ergebnis['gesamtsteuer'] == '0.00' and ergebnis['frist'] == '2027-01-31'


def test_cli_probelauf_und_speicherung(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    pfad, eingabe = tmp_path / 'profil.yaml', tmp_path / 'eingabe.json'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe.write_text(json.dumps(daten), encoding='utf-8')
    args = ['--profil', str(pfad), '--zeitraum', '2026-Q3', '--datei', str(eingabe)]
    assert m.main(args) == 0
    assert not (tmp_path / 'daten').exists()
    assert m.main(args + ['--ausführen']) == 0
    ergebnis = json.loads((tmp_path / 'daten' / 'oss' / '2026-Q3' / 'eintragung.json').read_text())
    assert ergebnis['gesamtsteuer'] == '40.00'
    assert m.main(args + ['--ausführen']) == 2


@pytest.mark.parametrize('daten', [None, [], 'kein Objekt'])
def test_ungültiger_json_typ(daten, p):
    with pytest.raises(ValueError, match='JSON-Objekt'):
        m.vorbereiten(daten, p)


def test_berichtigungen_nicht_still_ignorieren(daten, p):
    daten['berichtigungen'] = [{'steuer': '10.00'}]
    with pytest.raises(ValueError, match='Berichtigungen'):
        m.vorbereiten(daten, p)


def test_fehler_keine_datei_auch_mit_ausführen(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    pfad, eingabe = tmp_path / 'profil.yaml', tmp_path / 'eingabe.json'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    daten['oss'][0]['steuer'] = '999.00'
    eingabe.write_text(json.dumps(daten), encoding='utf-8')
    assert m.main(['--profil', str(pfad), '--zeitraum', '2026-Q3', '--datei', str(eingabe), '--ausführen']) == 2
    assert not (tmp_path / 'daten').exists()


def test_satznachweis_null_ist_fehlend(daten, p):
    daten['oss'][0]['satz_fundstelle'] = None
    with pytest.raises(ValueError, match='Fundstelle'):
        m.vorbereiten(daten, p)
