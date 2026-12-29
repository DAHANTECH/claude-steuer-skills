"""Erfundene österreichische Kennzahlen, unabhängig von echten Belegen."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

SPEC = importlib.util.spec_from_file_location('abgaben_at', Path(__file__).parents[1] / 'scripts' / 'uva_at.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


@pytest.fixture
def p():
    p = m.profilwerkzeug.lade_musterfirma()
    p['verkauf']['auslandsregistrierungen'] = ['AT']
    p['module']['steuerpaket-at'] = {'steuernummer': '999999999', 'finanzamt': 'Finanzamt Test',
                                    'turnus': 'vierteljährlich'}
    return p


@pytest.fixture
def daten():
    return {'zeitraum': '2026-Q3', 'abgrenzung_geprüft': True, 'kennzahlen': {
        '000': '1800.00', '011': '300.00', '017': '200.00', '022': '1000.00',
        '029': '200.00', '006': '100.00', '060': '50.00', '095': '183.00'}}


def test_kennzahlen_und_zahllast(daten, p):
    e = m.vorbereiten(daten, p)
    assert e['steuer_je_bemessungsgrundlage'] == {'022': '200.00', '029': '20.00', '006': '13.00'}
    assert e['kennzahlen']['095'] == '183.00'
    assert e['grundfrist'] == '2026-11-15'
    assert e['steuernummer'] == p['module']['steuerpaket-at']['steuernummer']
    assert e['steuernummer'] != p['firma']['steuernummer']


@pytest.mark.parametrize('nr,wert', [('000', '1799.99'), ('095', '184.00'), ('022', '200.00'),
                                    ('124', '100.00'), ('060', '-1.00'), ('060', 50)])
def test_plausibilitätsfehler(daten, p, nr, wert):
    daten['kennzahlen'][nr] = wert
    with pytest.raises(ValueError):
        m.vorbereiten(daten, p)


def test_vorsteuer_darf_nicht_fehlen(daten, p):
    del daten['kennzahlen']['060']
    with pytest.raises(ValueError):
        m.vorbereiten(daten, p)


def test_ohne_at_registrierung_gesperrt(daten, p):
    p['verkauf']['auslandsregistrierungen'] = []
    with pytest.raises(ValueError, match='Registrierung|registrierung'):
        m.vorbereiten(daten, p)


def test_ohne_at_stammdaten_keine_de_nummer(daten, p):
    p['module']['steuerpaket-at'] = {}
    with pytest.raises(ValueError, match='Steuernummer'):
        m.vorbereiten(daten, p)


def test_sitz_at_nutzt_kernprofil(daten, p):
    p['firma'].update(sitzland='AT', rechtsform='at_einzelunternehmen', steuernummer='999999999', ust_idnr='ATU12345678')
    p['steuer']['ustva_turnus'] = 'vierteljährlich'
    p['module']['steuerpaket-at'] = {}
    assert m.vorbereiten(daten, p)['finanzamt'] == p['firma']['finanzamt']


def test_erstattung_und_jahreswechsel(daten, p):
    daten['zeitraum'] = '2026-Q4'
    daten['kennzahlen'].update({'060': '300.00', '095': '-67.00'})
    assert m.vorbereiten(daten, p)['grundfrist'] == '2027-02-15'


def test_cli_probelauf_und_speicherung(tmp_path, monkeypatch, daten, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe = tmp_path / 'steuerpaket-at' / '2026-Q3'
    eingabe.mkdir(parents=True)
    (eingabe / 'kennzahlen.json').write_text(json.dumps(daten), encoding='utf-8')
    args = ['--profil', str(pfad), '--zeitraum', '2026-Q3']
    assert m.main(args) == 0
    assert not (eingabe / 'entwurf').exists()
    assert m.main(args + ['--ausführen']) == 0
    e = json.loads((eingabe / 'entwurf' / 'eintragung.json').read_text())
    assert e['kennzahlen']['095'] == '183.00'


def test_abgrenzung_nicht_bestätigt(daten, p):
    daten['abgrenzung_geprüft'] = False
    with pytest.raises(ValueError, match='Abgrenzung'):
        m.vorbereiten(daten, p)


def test_monat_und_cent_rundung(daten, p):
    daten['zeitraum'] = '2026-10'
    p['module']['steuerpaket-at']['turnus'] = 'monatlich'
    daten['kennzahlen'].update({'000': '1800.03', '022': '1000.03', '095': '183.01'})
    e = m.vorbereiten(daten, p)
    assert e['steuer_je_bemessungsgrundlage']['022'] == '200.01'
    assert e['grundfrist'] == '2026-12-15'
