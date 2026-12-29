import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import profil  # noqa: E402


def baue_modul(skills, name='testmodul', regeln=None):
    d = skills / name
    d.mkdir(parents=True)
    (d / 'profil.schema.json').write_text(json.dumps({
        'type': 'object', 'required': ['ordner'], 'additionalProperties': False,
        'properties': {'ordner': {'type': 'string'}},
    }), encoding='utf-8')
    if regeln:
        (d / 'profil_regeln.py').write_text(regeln, encoding='utf-8')
    return d


def test_ohne_module_bleibt_musterfirma_gültig(tmp_path):
    assert profil.prüfe(profil.lade(profil.MUSTERFIRMA), tmp_path) == ([], [])


def test_modulabschnitt_wird_geprüft(tmp_path):
    baue_modul(tmp_path)
    p = profil.lade(profil.MUSTERFIRMA)
    p['module'] = {'testmodul': {'ordner': 'Belege'}}
    assert profil.prüfe(p, tmp_path) == ([], [])
    p['module']['testmodul'] = {'falsch': 1}
    fehler, _ = profil.prüfe(p, tmp_path)
    assert any('module/testmodul' in f for f in fehler)


def test_unbekanntes_modul_ist_fehler(tmp_path):
    p = profil.lade(profil.MUSTERFIRMA)
    p['module'] = {'gibtsnicht': {}}
    fehler, _ = profil.prüfe(p, tmp_path)
    assert any('gibtsnicht' in f for f in fehler)


def test_modulregeln_werden_angewendet(tmp_path):
    baue_modul(tmp_path, regeln='def regeln(p):\n    return ["kaputt"], ["achtung"]\n')
    p = profil.lade(profil.MUSTERFIRMA)
    p['module'] = {'testmodul': {'ordner': 'x'}}
    assert profil.prüfe(p, tmp_path) == (['module/testmodul: kaputt'], ['testmodul: achtung'])


def test_musterfirma_mit_allen_echten_modulen_ist_gültig():
    assert profil.prüfe(profil.lade_musterfirma()) == ([], [])
