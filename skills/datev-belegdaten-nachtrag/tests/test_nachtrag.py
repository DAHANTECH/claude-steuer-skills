import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('nachtrag_test', Path(__file__).parents[1] / 'scripts/nachtrag.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_nachtrag_quellen_readback_und_wiederholung():
    werte = dict(betrag='42.17', währung='EUR', datum='2026-04-10', rechnungsnummer='TEST-17', partner='Wolkenwerk')
    belegt = {k: {'wert': v, 'quelle': 'Erfundenes Dokument, Seite 1'} for k, v in werte.items()}
    plan = m.plane({}, belegt)
    assert plan['status'] == 'NACHTRAGEN'
    assert m.bestätige({}, werte, plan)
    assert not m.bestätige({}, dict(werte, partner='Vorbelegung'), plan)
    assert m.plane(werte, belegt)['status'] == 'UNVERÄNDERT'
    assert m.plane(dict(werte, partner='Vorbelegung'), belegt)['änderungen'] == {}
    belegt['betrag']['quelle'] = ''
    assert m.plane({}, belegt)['status'] == 'PRÜFEN'


def test_status_darf_nicht_nebenbei_verändert_werden():
    assert not m.bestätige({'bezahlt': 'nein'}, {'bezahlt': 'ja'}, {'offen': [], 'änderungen': {}})
