"""Erfundene Monatsdaten, unabhängige Sollsummen und feste Prüfzeit."""
import importlib.util
from datetime import date
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('abschluss_test', Path(__file__).parents[1] / 'scripts/abschluss.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def daten():
    bank = [dict(id='u1', datum='2026-04-12', betrag='-42.17', währung='EUR', partner='Wolkenwerk',
                 verwendungszweck='Rechnung TEST-17', beleg_id='b1', geprüft='ja')]
    belege = [dict(id='b1', datum='2026-04-10', betrag='42.17', währung='EUR', partner='Wolkenwerk',
                   rechnungsnummer='TEST-17', richtung='ausgang', umsatz_id='u1', bezahlt='ja',
                   verbucht='ja', inhalt_geprüft='ja')]
    nachweis = dict(monat='2026-04', von='2026-04-01', bis='2026-04-30', stand='2026-05-04',
                    bank_anzahl=1, beleg_anzahl=1, alle_konten=True, belegexport_vollständig=True,
                    quellen_geprüft=True, summe_eingang='0', summe_ausgang='42.17',
                    auszugsquelle='Erfundener unabhängiger Auszug, Seite 1')
    return bank, belege, nachweis


def lauf(daten):
    bank, belege, nachweis = daten
    return m.abschließen('2026-04', bank, belege, {}, nachweis, date(2026, 5, 5))


def test_fertiger_monat_wiederholbar(daten):
    result = lauf(daten)
    assert result['status'] == 'BEREIT_ZUR_ÜBERGABE'
    assert result['zähler']['erledigt'] == 1
    assert lauf(daten) == result


@pytest.mark.parametrize('feld,wert', [('bank_anzahl', 2), ('beleg_anzahl', 0), ('alle_konten', False),
    ('belegexport_vollständig', False), ('quellen_geprüft', False), ('summe_ausgang', '42.18'),
    ('stand', '2026-05-01'), ('stand', '2026-05-06'), ('bis', '2026-04-29'), ('monat', '2025-04')])
def test_nachweis_sperrt(daten, feld, wert):
    daten[2][feld] = wert
    assert lauf(daten)['status'] == 'GESPERRT'


@pytest.mark.parametrize('feld', ['bezahlt', 'verbucht', 'inhalt_geprüft'])
def test_vorhandener_beleg_ist_nicht_automatisch_erledigt(daten, feld):
    daten[1][0][feld] = 'nein'
    assert lauf(daten)['zähler']['offen_in_datev'] == 1
    assert lauf(daten)['status'] == 'GESPERRT'


def test_lücke(daten):
    bank, belege, nachweis = daten
    belege.clear()
    bank[0]['beleg_id'] = ''
    nachweis['beleg_anzahl'] = 0
    assert lauf(daten)['zähler']['lücken'] == 1


def test_einnahme_ohne_beleg_bleibt_offen(daten):
    bank, belege, nachweis = daten
    bank[0].update(betrag='42.17', beleg_id='')
    belege.clear()
    nachweis.update(beleg_anzahl=0, summe_eingang='42.17', summe_ausgang='0')
    assert lauf(daten)['status'] == 'GESPERRT'


def test_jahr_filter_und_konflikt_über_monatsgrenze(daten):
    bank, _, _ = daten
    bank.append(dict(bank[0], id='alt', datum='2025-04-12', beleg_id=''))
    assert lauf(daten)['zähler']['erledigt'] == 1
    bank[-1]['beleg_id'] = 'b1'
    assert lauf(daten)['status'] == 'GESPERRT'


def test_ungültiger_monat(daten):
    bank, belege, nachweis = daten
    with pytest.raises(ValueError):
        m.abschließen('2026-13', bank, belege, {}, nachweis)


def test_fehlender_nachweis_schreibt_nichts(tmp_path, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    assert m.main(['2026-04', '--profil', str(tmp_path / 'fehlt'), '--umsätze', 'fehlt',
                   '--belege', 'fehlt', '--nachweis', 'fehlt']) == 1
    assert not (tmp_path / 'daten').exists()


def test_gemischte_währungen_sperren(daten):
    bank, _, nachweis = daten
    bank.append(dict(bank[0], id='u2', währung='USD', beleg_id=''))
    nachweis.update(bank_anzahl=2, summe_ausgang='84.34')
    assert 'Gemischte Währungen müssen getrennt geprüft werden' in lauf(daten)['sperren']


def test_cli_bericht_und_wiederholung(daten, tmp_path, monkeypatch):
    import csv
    import json
    import yaml
    from scripts.profil import lade_musterfirma
    bank, belege, nachweis = daten
    for name, zeilen, felder in [('bank.csv', bank, m.abgleich.BANK), ('belege.csv', belege, m.abgleich.BELEG)]:
        with (tmp_path / name).open('w', newline='', encoding='utf-8') as datei:
            writer = csv.DictWriter(datei, fieldnames=felder, delimiter=';')
            writer.writeheader()
            writer.writerows(zeilen)
    (tmp_path / 'profil.yaml').write_text(yaml.safe_dump(lade_musterfirma()), encoding='utf-8')
    (tmp_path / 'nachweis.json').write_text(json.dumps(nachweis), encoding='utf-8')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'aus'))
    original = m.abschließen
    monkeypatch.setattr(m, 'abschließen', lambda *args: original(*args, heute=date(2026, 5, 5)))
    args = ['2026-04', '--profil', str(tmp_path / 'profil.yaml'), '--umsätze', str(tmp_path / 'bank.csv'),
            '--belege', str(tmp_path / 'belege.csv'), '--nachweis', str(tmp_path / 'nachweis.json')]
    assert m.main(args) == 0
    bericht = tmp_path / 'aus/datev/abschluss_2026-04.json'
    vorher = bericht.read_bytes()
    assert json.loads(vorher)['zähler']['erledigt'] == 1
    assert m.main(args) == 0
    assert vorher == bericht.read_bytes()
    nachweis['alle_konten'] = False
    (tmp_path / 'nachweis.json').write_text(json.dumps(nachweis), encoding='utf-8')
    assert m.main(args) == 2
    assert json.loads(bericht.read_bytes())['status'] == 'GESPERRT'
