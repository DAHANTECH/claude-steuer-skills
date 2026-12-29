"""Erfundene Profile und isolierte Modulbestände, keine echten Dienste oder Schreibläufe."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / 'skills' / 'einrichtung'
SKRIPT = SKILL / 'scripts' / 'einrichtung.py'
spec = importlib.util.spec_from_file_location('einrichtung_test', SKRIPT)
einrichtung = importlib.util.module_from_spec(spec)
spec.loader.exec_module(einrichtung)


@pytest.fixture
def muster():
    return einrichtung.profilwerkzeug.lade_musterfirma()


def dienstleistung(muster):
    profil = copy.deepcopy(muster)
    profil['steuer'].update(kleinunternehmer=True, ustva_turnus='keine', dauerfristverlängerung=False)
    profil['verkauf'].update(leistungsarten=['dienstleistung'], kunden=['b2c'],
                           verkaufsländer=['DE'], oss=False, auslandsregistrierungen=[])
    profil['systeme'].update(buchhaltung='keine', datev_zugang='keiner', fahrzeug='keins', fahrtenbuch='keins')
    profil['empfehlungen'].update(steuergestaltung='aus', vermögensschutz='aus')
    return profil


def test_musterfirma_auswahl_und_unverändert(muster):
    vorher = copy.deepcopy(muster)
    gewählt = einrichtung.module_für(muster)
    assert set(gewählt) == {
        'belegeingang', 'steuerpaket-de', 'elster-nachricht', 'ustva', 'oss', 'zm',
        'datev-schnittstelle', 'datev-belegdaten-nachtrag', 'datev-zuordnung', 'monatsabschluss',
        'fahrtenbuch', 'steuergestaltung', 'vermoegensschutz', 'rechner',
    }
    assert all(gewählt.values())
    assert 'Nachfrage' in gewählt['vermoegensschutz']
    assert muster == vorher


def test_kleinunternehmer_dienstleistung_ohne_fahrzeug(muster):
    profil = dienstleistung(muster)
    assert einrichtung.profilwerkzeug.prüfe(profil) == ([], [])
    assert set(einrichtung.module_für(profil)) == {'belegeingang', 'elster-nachricht', 'rechner'}


def test_gmbh_mit_sitz_at(muster):
    profil = dienstleistung(muster)
    profil['firma'].update(rechtsform='at_gmbh', sitzland='AT')
    profil['firma'].pop('ust_idnr', None)
    profil['steuer'].update(gewinnermittlung='bilanz', kleinunternehmer=False, ustva_turnus='monatlich')
    profil['verkauf']['verkaufsländer'] = ['AT']
    assert einrichtung.profilwerkzeug.prüfe(profil) == ([], [])
    assert set(einrichtung.module_für(profil)) == {'belegeingang', 'steuerpaket-at'}


def test_stufe_eins_ohne_datev(muster):
    profil = dienstleistung(muster)
    profil['werkzeuge']['stufe'] = 1
    gewählt = einrichtung.module_für(profil)
    assert 'von Hand' in gewählt['belegeingang']
    assert not any(name.startswith('datev-') for name in gewählt)
    assert 'monatsabschluss' not in gewählt


def test_at_mit_oss_und_eu_b2b_ohne_deutsche_meldemodule(muster, tmp_path):
    profil = dienstleistung(muster)
    profil['firma'].update(rechtsform='at_gmbh', sitzland='AT')
    profil['firma'].pop('ust_idnr', None)
    profil['steuer'].update(gewinnermittlung='bilanz', kleinunternehmer=False, ustva_turnus='monatlich')
    profil['verkauf'].update(oss=True, kunden=['b2b'], verkaufsländer=['DE'])
    gewählt = einrichtung.module_für(profil)
    assert 'oss' not in gewählt
    assert 'zm' not in gewählt
    assert 'steuerpaket-at' in gewählt
    ergebnis = cli(tmp_path, profil)
    assert ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr
    assert 'OFFEN: OSS/ZM in AT über FinanzOnline nicht abgedeckt.' in ergebnis.stdout
    assert '- oss:' not in ergebnis.stdout
    assert '- zm:' not in ergebnis.stdout


@pytest.mark.parametrize('stufe', [1, 2, 3])
def test_automatik_erst_ab_stufe_zwei(muster, stufe):
    muster['werkzeuge']['stufe'] = stufe
    gewählt = einrichtung.module_für(muster)
    assert 'belegeingang' in gewählt
    if stufe == 1:
        assert 'von Hand' in gewählt['belegeingang']
        assert 'Automatik erst ab Stufe 2' in gewählt['datev-zuordnung']
    else:
        assert 'Automatik ab Stufe 2' in gewählt['belegeingang']


@pytest.mark.parametrize('kunden,länder,erwartet', [
    (['b2b'], ['DE'], False), (['b2c'], ['FR'], False),
    (['b2b'], ['CH', 'US', 'GB'], False), (['b2b'], ['FR'], True),
    (['b2b', 'b2c'], ['DE', 'AT'], True),
])
def test_zm_nur_eu_ausland_und_b2b(muster, kunden, länder, erwartet):
    muster['verkauf'].update(kunden=kunden, verkaufsländer=länder)
    gewählt = einrichtung.module_für(muster)
    assert ('zm' in gewählt) == erwartet
    if erwartet:
        assert 'nicht verknüpft' in gewählt['zm']


def test_oss_und_registrierung_sind_eigenständige_bedingungen(muster):
    muster['verkauf']['oss'] = False
    assert 'oss' not in einrichtung.module_für(muster)
    assert 'steuerpaket-at' not in einrichtung.module_für(muster)  # Verkauf nach AT genügt nicht.
    muster['verkauf']['auslandsregistrierungen'] = ['AT']
    assert 'steuerpaket-at' in einrichtung.module_für(muster)
    assert 'steuerpaket-de' in einrichtung.module_für(muster)


@pytest.mark.parametrize('modus,aktiv', [('aus', False), ('auf_nachfrage', True), ('proaktiv', True)])
def test_empfehlungen_getrennt(muster, modus, aktiv):
    muster['empfehlungen'].update(steuergestaltung=modus, vermögensschutz='aus')
    assert ('steuergestaltung' in einrichtung.module_für(muster)) == aktiv
    assert 'vermoegensschutz' not in einrichtung.module_für(muster)
    muster['empfehlungen'].update(steuergestaltung='aus', vermögensschutz=modus)
    assert ('vermoegensschutz' in einrichtung.module_für(muster)) == aktiv
    assert 'steuergestaltung' not in einrichtung.module_für(muster)


def test_optionaler_vermögensschutz_nur_auf_nachfrage(muster):
    muster['empfehlungen'].pop('vermögensschutz')
    assert 'nur auf ausdrückliche Nachfrage' in einrichtung.module_für(muster)['vermoegensschutz']


def test_fehlende_abschnitte_nur_ausgewählte_module_mit_schema(muster, tmp_path):
    for name in ('belegeingang', 'fahrtenbuch', 'oss'):
        ordner = tmp_path / name
        ordner.mkdir()
        (ordner / 'profil.schema.json').write_text('{}', encoding='utf-8')
    muster.pop('module', None)
    assert set(einrichtung.fehlende_abschnitte(muster, tmp_path)) == {'belegeingang', 'fahrtenbuch', 'oss'}
    muster['module'] = {'belegeingang': {}}
    assert set(einrichtung.fehlende_abschnitte(muster, tmp_path)) == {'fahrtenbuch', 'oss'}
    muster['systeme']['fahrzeug'] = 'keins'
    assert einrichtung.fehlende_abschnitte(muster, tmp_path) == ['oss']


def test_ungültiger_abschnitt_ist_profilfehler(muster):
    muster['module']['belegeingang'] = None
    assert 'belegeingang' not in einrichtung.fehlende_abschnitte(muster)
    assert einrichtung.profilwerkzeug.prüfe(muster)[0]


def test_vorlage_unverändert_mit_musterhinweis():
    for name in einrichtung.profilwerkzeug.module():
        if name not in einrichtung.MODULE:
            continue
        text = einrichtung.vorlage(name)
        original = (ROOT / 'skills' / name / 'beispiel.yaml').read_text(encoding='utf-8')
        assert 'Musterwerte' in text.splitlines()[0]
        assert text.endswith(original)
        assert yaml.safe_load(text) == yaml.safe_load(original)


@pytest.mark.parametrize('name', ['../profil', '/tmp', 'unbekannt'])
def test_vorlage_verhindert_fremde_pfade(name):
    with pytest.raises(ValueError):
        einrichtung.vorlage(name)


def test_fehlende_vorlage_wird_nicht_erfunden(tmp_path):
    with pytest.raises(FileNotFoundError):
        einrichtung.vorlage('oss', tmp_path)


def test_vorlage_verhindert_symlink_nach_außen(tmp_path):
    bestand = tmp_path / 'skills'
    bestand.mkdir()
    außen = tmp_path / 'außen'
    außen.mkdir()
    (außen / 'beispiel.yaml').write_text('wert: privat', encoding='utf-8')
    (bestand / 'oss').symlink_to(außen, target_is_directory=True)
    with pytest.raises(ValueError):
        einrichtung.vorlage('oss', bestand)


def test_fragenkatalog_deckt_alle_pflichtfelder_und_schemafelder_ab():
    schema = json.loads((ROOT / 'profil' / 'profil.schema.json').read_text(encoding='utf-8'))
    katalog = yaml.safe_load((SKILL / 'fragen.yaml').read_text(encoding='utf-8'))
    assert list(katalog['blöcke']) == ['Person', 'Firma', 'Steuer', 'Verkauf', 'Systeme', 'Werkzeuge', 'Empfehlungen']
    fragen = [frage for block in katalog['blöcke'].values() for frage in block]
    pfade = [frage['feldpfad'] for frage in fragen]
    assert len(pfade) == len(set(pfade))
    pflichtfelder, alle = set(), set()

    def sammeln(knoten, pfad=''):
        for name, kind in knoten.get('properties', {}).items():
            if not pfad and name == 'module':
                continue
            feld = f'{pfad}.{name}' if pfad else name
            alle.add(feld)
            if name in knoten.get('required', []):
                pflichtfelder.add(feld)
            sammeln(kind, feld)

    sammeln(schema)
    assert pflichtfelder <= set(pfade)
    assert alle == set(pfade)
    for frage in fragen:
        assert all(isinstance(frage[feld], str) and frage[feld].strip()
                   for feld in ('feldpfad', 'frage', 'erklärung', 'bedingung'))
    assert next(f for f in fragen if f['feldpfad'] == 'version')['ableitung'] == 1


def cli(tmp_path, profil=None, roh=None, umgebung=False):
    pfad = tmp_path / 'eigenes profil.yaml'
    pfad.write_text(roh if roh is not None else yaml.safe_dump(profil, allow_unicode=True), encoding='utf-8')
    vorher = pfad.read_bytes()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', STEUER_SKILLS_PROFIL=str(pfad))
    befehl = [sys.executable, str(SKRIPT)]
    if not umgebung:
        befehl += ['--profil', str(pfad)]
        env['STEUER_SKILLS_PROFIL'] = str(tmp_path / 'nicht_vorhanden.yaml')
    ergebnis = subprocess.run(befehl, env=env, cwd=tmp_path, capture_output=True, text=True)
    assert pfad.read_bytes() == vorher
    assert set(tmp_path.iterdir()) == {pfad}
    return ergebnis


@pytest.mark.parametrize('umgebung', [False, True])
def test_cli_gültig_und_pfadwahl(muster, tmp_path, umgebung):
    ergebnis = cli(tmp_path, muster, umgebung=umgebung)
    assert ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr
    assert 'Fehlende Abschnitte: keine' in ergebnis.stdout
    for name in einrichtung.module_für(muster):
        assert f'skills/{name}/SKILL.md' in ergebnis.stdout


def test_cli_fehlender_abschnitt(muster, tmp_path):
    muster['module'].pop('belegeingang')
    ergebnis = cli(tmp_path, muster)
    assert ergebnis.returncode == 1
    assert 'Fehlende Abschnitte: module.belegeingang' in ergebnis.stdout


@pytest.mark.parametrize('buchhaltung', ['keine', 'lexoffice', 'sevdesk', 'buchhaltungsbutler', 'sonstige'])
def test_steuerpaket_ohne_datev_nur_formatklärung(muster, tmp_path, buchhaltung):
    profil = dienstleistung(muster)
    profil['systeme']['buchhaltung'] = buchhaltung
    profil['module'].pop('steuerpaket-de')
    assert 'steuerpaket-de' not in einrichtung.module_für(profil)
    assert 'steuerpaket-de' not in einrichtung.fehlende_abschnitte(profil)
    ergebnis = cli(tmp_path, profil)
    assert ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr
    assert 'OFFEN: steuerpaket-de: Format offen' in ergebnis.stdout
    assert 'Fehlende Abschnitte: keine' in ergebnis.stdout
    assert 'module.steuerpaket-de' not in ergebnis.stdout


@pytest.mark.parametrize('roh', ['[', 'null', '[]', '{}', 'version: 9'])
def test_cli_ungültiges_profil(tmp_path, roh):
    ergebnis = cli(tmp_path, roh=roh)
    assert ergebnis.returncode == 1
    assert 'FEHLER' in ergebnis.stdout + ergebnis.stderr
    assert 'Traceback' not in ergebnis.stderr


def test_cli_fehlende_datei(tmp_path):
    ergebnis = subprocess.run([sys.executable, str(SKRIPT), '--profil', str(tmp_path / 'fehlt.yaml')],
                              capture_output=True, text=True)
    assert ergebnis.returncode == 1
    assert 'nicht lesbar' in ergebnis.stderr


def test_cli_warnung_bleibt_sichtbar_bei_exit_null(muster, tmp_path):
    muster['werkzeuge']['stufe'] = 1
    ergebnis = cli(tmp_path, muster)
    assert ergebnis.returncode == 0
    assert 'WARNUNG' in ergebnis.stdout
    assert 'Mit dem Nutzer klären' in ergebnis.stdout
    assert 'keine Automatik einschalten' in ergebnis.stdout


def test_noch_fehlendes_paket_ist_offen_nicht_fertig(muster, tmp_path, monkeypatch, capsys):
    pfad = tmp_path / 'profil.yaml'
    pfad.write_text(yaml.safe_dump(muster, allow_unicode=True), encoding='utf-8')
    monkeypatch.setattr(einrichtung, 'SKILLS', tmp_path / 'fehlender_bestand')
    assert einrichtung.main(['--profil', str(pfad)]) == 0
    ausgabe = capsys.readouterr().out
    assert 'OFFEN: Modulpaket fehlt' in ausgabe
    assert 'weder betriebsbereite Dienste' in ausgabe


def test_fahrtenbuch_ohne_driversnote_verlangt_keinen_abschnitt(muster, capsys, tmp_path):
    p = copy.deepcopy(muster)
    p['systeme']['fahrtenbuch'] = 'papier'
    p['module'].pop('fahrtenbuch', None)
    assert 'fahrtenbuch' in einrichtung.module_für(p)
    assert 'fahrtenbuch' not in einrichtung.fehlende_abschnitte(p)
    datei = tmp_path / 'profil.yaml'
    datei.write_text(yaml.safe_dump(p, allow_unicode=True), encoding='utf-8')
    einrichtung.main(['--profil', str(datei)])
    assert 'OFFEN: fahrtenbuch' in capsys.readouterr().out


def test_fahrtenbuch_mit_driversnote_verlangt_abschnitt(muster):
    p = copy.deepcopy(muster)
    p['module'].pop('fahrtenbuch', None)
    assert 'fahrtenbuch' in einrichtung.fehlende_abschnitte(p)
