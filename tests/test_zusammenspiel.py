"""Zusammenspiel der Module: Steuerpaket -> kennzahlen.json -> ELSTER-Datei der Voranmeldung."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import profil  # noqa: E402


def lade(name, datei):
    spec = importlib.util.spec_from_file_location(name, datei)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_steuerpaket_liefert_eingabe_für_ustva(tmp_path, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    sp_test = lade('sp_test', ROOT / 'skills/steuerpaket-de/tests/test_steuerpaket.py')
    steuerpaket = sp_test.steuerpaket
    belegexport = sp_test.belegexport
    p = profil.lade_musterfirma()
    m = p['module']['steuerpaket-de']
    m['belegexport'] = 'export.txt'
    (tmp_path / 'export.txt').write_text(sp_test.DATEN, encoding='utf-8-sig')
    m['vorsteuer_ausnahmen'] = [
        sp_test.regel(r'\bBuch\b', '7'),
        sp_test.regel(r'\bEU-Abo\b', 'reverse-charge', rc_fall='eu-dienstleistung', rc_satz='19'),
        sp_test.regel(r'\bDrittland-Abo\b', 'reverse-charge', rc_fall='drittland-dienstleistung', rc_satz='19'),
        sp_test.regel(r'\b(Versicherungsbeitrag|Bankgebühr|Porto|Kleinunternehmer)\b', '0'),
        sp_test.regel(r'\bprivater Einkauf\b', 'privat'),
    ]
    for b in belegexport.lese(tmp_path / 'export.txt'):
        a = {'steuerdatum': b.datum.isoformat(), 'begründung': 'Erfundener Beleg',
             'zahlungen': [{'datum': '2026-11-25', 'betrag': str(b.brutto)}]}
        if b.typ == 'Rechnungsausgang':
            a.update(ausgangsart={'A4': 'eu-lieferung', 'A5': 'eu-dienstleistung', 'A6': 'oss'}.get(b.id, 'inland'),
                     ausgangssatz=str(b.steuersatz))
        m['belegangaben'][b.id] = a

    excel, _ = steuerpaket.erzeuge(p, '2026-11')
    übergabe = excel.parent / 'kennzahlen.json'
    daten = json.loads(übergabe.read_text(encoding='utf-8'))
    assert daten['kennzahlen']['83'] == '162.80'

    ustva = lade('ustva_xml', ROOT / 'skills/ustva/scripts/ustva_xml.py')
    xml, _ = ustva.erzeuge(daten, p, erstellungsdatum='2026-12-05')
    text = xml if isinstance(xml, str) else xml.decode('utf-8')
    assert '<Kz81>900</Kz81>' in text.replace(' ', '') or '<Kz81>900.00</Kz81>' in text
    assert '<Kz83>162.80</Kz83>' in text or '<Kz83>162,80</Kz83>' in text
