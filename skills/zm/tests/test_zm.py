"""Erfundene EU-Empfänger und Beträge."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

SPEC = importlib.util.spec_from_file_location('abgaben_zm', Path(__file__).parents[1] / 'scripts' / 'zm.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


@pytest.fixture
def p():
    return m.profilwerkzeug.lade_musterfirma()


@pytest.fixture
def daten():
    zeile = {'ust_idnr': 'ATU12345678', 'art': 'L', 'betrag': '100.99',
             'uid_geprüft': True, 'nachweis': 'Erfundener Nachweis für Test',
             'versandland': 'DE', 'gelangen_geprüft': True}
    return {'zeitraum': '2026-Q3', 'periodenzuordnung_geprüft': True, 'quartalsmeldung_zulässig': True,
            'quartalssummen': {'2026-Q3': '201.98', '2026-Q2': '0.00', '2026-Q1': '0.00',
                              '2025-Q4': '0.00', '2025-Q3': '0.00'}, 'zm': [zeile, dict(zeile)]}


def test_summe_erst_nach_aggregation_abschneiden(daten, p):
    daten['zm'].append({**daten['zm'][0], 'art': 'S', 'betrag': '50.99'})
    e = m.vorbereiten(daten, p)
    assert [(z['art'], z['betrag']) for z in e['zeilen']] == [('L', '201'), ('S', '50')]
    assert e['zeilen'][0]['rundungsrest'] == '0.98'
    assert e['grundfrist'] == '2026-10-25'


@pytest.mark.parametrize('feld,wert', [('ust_idnr', 'DE111222333'), ('art', 'D'), ('uid_geprüft', False),
                                     ('nachweis', ''), ('gelangen_geprüft', False), ('versandland', 'AT')])
def test_zeilenfehler(daten, p, feld, wert):
    daten['zm'][0][feld] = wert
    with pytest.raises(ValueError):
        m.vorbereiten(daten, p)


def test_quartalsgrenze_und_fehlende_historie(daten, p):
    daten['quartalssummen']['2025-Q3'] = '50000.01'
    with pytest.raises(ValueError, match='50.000'):
        m.vorbereiten(daten, p)
    del daten['quartalssummen']
    with pytest.raises(ValueError, match='Vorquartale'):
        m.vorbereiten(daten, p)


def test_monatsmeldung_ohne_historie(daten, p):
    daten['zeitraum'] = '2026-12'
    del daten['quartalssummen']
    assert m.vorbereiten(daten, p)['grundfrist'] == '2027-01-25'


def test_leistungen_eigener_turnus(daten, p):
    daten['zm'] = [{**daten['zm'][0], 'art': 'S'}]
    del daten['quartalssummen']
    assert m.vorbereiten(daten, p)['zeilen'][0]['art'] == 'S'
    daten['zeitraum'] = '2026-09'
    with pytest.raises(ValueError, match='Monatliche'):
        m.vorbereiten(daten, p)
    daten['leistungen_monatlich'] = True
    assert m.vorbereiten(daten, p)['zeilen']


def test_ohne_b2b_gesperrt(daten, p):
    p['verkauf']['kunden'] = ['b2c']
    with pytest.raises(ValueError, match='EU-B2B'):
        m.vorbereiten(daten, p)


def test_keine_nullmeldung(daten, p):
    daten['zm'] = []
    assert m.vorbereiten(daten, p)['status'] == 'KEINE MELDUNG, KEINE NULLMELDUNG'


def test_cli_probelauf_und_speicherung(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    pfad, eingabe = tmp_path / 'profil.yaml', tmp_path / 'eingabe.json'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe.write_text(json.dumps(daten), encoding='utf-8')
    args = ['--profil', str(pfad), '--zeitraum', '2026-Q3', '--datei', str(eingabe)]
    assert m.main(args) == 0
    assert not (tmp_path / 'daten').exists()
    assert m.main(args + ['--ausführen']) == 0
    e = json.loads((tmp_path / 'daten' / 'zm' / '2026-Q3' / 'eintragung.json').read_text())
    assert e['zeilen'][0]['betrag'] == '201'


@pytest.mark.parametrize('wert', [True, 'true', 1])
def test_berichtigung_gesperrt(daten, p, wert):
    daten['berichtigung'] = wert
    with pytest.raises(ValueError, match='Berichtigung'):
        m.vorbereiten(daten, p)


def test_negative_entgeltänderung_erst_summieren(daten, p):
    daten['zm'] = [{**daten['zm'][0], 'art': 'S', 'betrag': '-10.99'}]
    assert m.vorbereiten(daten, p)['zeilen'][0]['betrag'] == '-10'


def test_uidnachweis_null_ist_fehlend(daten, p):
    daten['zm'][0]['nachweis'] = None
    with pytest.raises(ValueError, match='Prüfung fehlt'):
        m.vorbereiten(daten, p)
