import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import profil  # noqa: E402

MUSTER = profil.lade(profil.ROOT / 'profil' / 'musterfirma.yaml')


def geändert(**pfade):
    p = copy.deepcopy(MUSTER)
    for pfad, wert in pfade.items():
        ziel = p
        *weg, letzter = pfad.split('__')
        for schritt in weg:
            ziel = ziel[schritt]
        ziel[letzter] = wert
    return p


def test_musterfirma_ist_gültig():
    fehler, warnungen = profil.prüfe(MUSTER)
    assert fehler == []
    assert warnungen == []


def test_unbekanntes_feld_ist_fehler():
    p = geändert(firma__lieblingsfarbe='grün')
    fehler, _ = profil.prüfe(p)
    assert any('lieblingsfarbe' in f for f in fehler)


def test_ungültiger_wert_ist_fehler():
    fehler, _ = profil.prüfe(geändert(steuer__versteuerung='halb'))
    assert any('steuer/versteuerung' in f for f in fehler)


def test_zusammenveranlagung_nur_bei_ehe():
    fehler, _ = profil.prüfe(geändert(person__familienstand='ledig'))
    assert any('zusammenveranlagung' in f for f in fehler)


def test_gmbh_muss_bilanzieren():
    fehler, _ = profil.prüfe(geändert(firma__rechtsform='gmbh'))
    assert any('gewinnermittlung' in f for f in fehler)


def test_rechtsform_passt_zum_sitzland():
    fehler, _ = profil.prüfe(geändert(firma__sitzland='AT'))
    assert any('firma/rechtsform' in f for f in fehler)


def test_dauerfrist_ohne_voranmeldung_ist_fehler():
    p = geändert(steuer__ustva_turnus='keine', steuer__kleinunternehmer=True, verkauf__oss=False)
    fehler, _ = profil.prüfe(p)
    assert any('dauerfristverlängerung' in f for f in fehler)


def test_kleinunternehmer_mit_voranmeldung_warnt():
    fehler, warnungen = profil.prüfe(geändert(steuer__kleinunternehmer=True, verkauf__oss=False))
    assert fehler == []
    assert any('Kleinunternehmer' in w for w in warnungen)


def test_eu_verbraucher_ohne_oss_warnt():
    _, warnungen = profil.prüfe(geändert(verkauf__oss=False))
    assert any('§ 3c' in w for w in warnungen)


def test_fehlendes_profil_meldet_einrichtung(tmp_path, capsys):
    assert profil.main(['profil.py', str(tmp_path / 'fehlt.yaml')]) == 1
    assert 'Einrichtungsgespräch' in capsys.readouterr().err


@pytest.mark.parametrize('datei', ['musterfirma.yaml'])
def test_cli_mit_musterfirma(datei):
    assert profil.main(['profil.py', str(profil.ROOT / 'profil' / datei)]) == 0
