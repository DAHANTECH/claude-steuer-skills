"""Erfundene Nachricht; Prüfen und Schreiben bleiben lokal."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

SPEC = importlib.util.spec_from_file_location('abgaben_nachricht', Path(__file__).parents[1] / 'scripts' / 'nachricht.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)
TEXT = 'Erfundene Testmitteilung\n\nGuten Tag,\nbitte bestätigen Sie den Eingang dieser Testmitteilung.'


@pytest.fixture
def p():
    return m.profilwerkzeug.lade_musterfirma()


def test_text_unverändert_und_absender_aus_profil(p):
    e = m.vorbereiten(TEXT, p, [], True, '2027-01-15')
    assert e['betreff'] == TEXT.split('\n')[0]
    assert e['text'] == TEXT.split('\n\n')[1]
    assert e['absender']['firma'] == p['firma']['name']
    assert e['absender']['nachname'] == p['person']['nachname']
    assert e['steuernummer'] == p['firma']['steuernummer']
    assert e['anlagen'] == []


@pytest.mark.parametrize('text', ['Nur ein Betreff', '\n\nText', 'Betreff\n\n', 'Betreff\n\n' + 'x' * 15001])
def test_text_fehlt_oder_zu_lang(text, p):
    with pytest.raises(ValueError):
        m.vorbereiten(text, p, [], False)


def test_wiedervorlage_pflicht(p):
    with pytest.raises(ValueError, match='Wiedervorlagedatum'):
        m.vorbereiten(TEXT, p, [], True)


def test_fehlende_anlage(p, tmp_path):
    with pytest.raises(ValueError, match='Anlage'):
        m.vorbereiten(TEXT, p, [tmp_path / 'fehlt.pdf'], False)


def test_cli_probelauf_und_speicherung(tmp_path, monkeypatch, p):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    pfad, eingabe = tmp_path / 'profil.yaml', tmp_path / 'text.txt'
    pfad.write_text(yaml.safe_dump(p), encoding='utf-8')
    eingabe.write_text(TEXT, encoding='utf-8')
    args = ['--profil', str(pfad), '--fall', 'testmitteilung', '--textdatei', str(eingabe),
            '--ohne-anlagen', '--keine-antwort']
    assert m.main(args) == 0
    assert not (tmp_path / 'daten').exists()
    assert m.main(args + ['--ausführen']) == 0
    ziel = tmp_path / 'daten' / 'elster-nachricht' / 'testmitteilung' / 'entwurf.json'
    assert json.loads(ziel.read_text())['betreff'] == TEXT.split('\n')[0]
    assert m.main(args + ['--ausführen']) == 2
