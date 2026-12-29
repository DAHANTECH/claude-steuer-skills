"""Testwerte werden zur Laufzeit zusammengesetzt, damit diese Datei selbst die Sperre besteht."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import leak_check as lc  # noqa: E402


def gültige_iban(bban='370400440532013001'):
    for pz in range(100):
        kandidat = f'DE{pz:02d}{bban}'
        if lc.iban_gültig(kandidat):
            return kandidat
    raise AssertionError('keine Prüfziffer gefunden')


def arten(text, wörter=(), allow=()):
    return [art for _, art, _ in lc.scanne_text(text, list(wörter), set(allow))]


def test_gültige_iban_wird_gefunden():
    assert 'iban' in arten('Konto ' + gültige_iban())


def test_ungültige_iban_wird_ignoriert():
    iban = gültige_iban()
    falsch = iban[:2] + ('00' if iban[2:4] != '00' else '01') + iban[4:]
    assert 'iban' not in arten(falsch)


def test_erlaubter_wert_wird_ignoriert():
    iban = gültige_iban()
    assert arten(iban, allow=[iban]) == []


def test_ust_idnr_und_steuernummer():
    gefunden = arten('DE' + '987654321' + ' und ' + '98/' + '765/43210')
    assert 'ust-idnr' in gefunden and 'steuernummer' in gefunden


def test_echte_mail_ja_beispielmail_nein():
    assert 'email' in arten('max' + '@' + 'firma.de')
    assert arten('max' + '@' + 'firma.example') == []
    assert arten('123+name' + '@' + 'users.noreply.github.com') == []


def test_lokaler_pfad():
    assert 'lokaler-pfad' in arten('/Us' + 'ers/max/Belege')


def test_privater_begriff_wird_maskiert():
    wörter = lc.kompiliere_wörter('# Kommentar\nGeheimfirma\n')
    funde = lc.scanne_text('Rechnung der geheimfirma GmbH', wörter, set())
    assert funde == [(1, 'privater-begriff', 'ge*********')]


def test_begriff_nur_als_ganzes_wort():
    wörter = lc.kompiliere_wörter('Anna')
    assert arten('Savanna und Annabell', wörter) == []


def test_binärdatei_ist_gesperrt(tmp_path):
    (tmp_path / 'beleg.pdf').write_bytes(b'%PDF')
    funde = lc.prüfe_datei(str(tmp_path), 'beleg.pdf', [], set(), [])
    assert funde and funde[0][2] == 'dateityp'


def test_freigegebener_pfad_wird_übersprungen(tmp_path):
    (tmp_path / 'beleg.pdf').write_bytes(b'%PDF')
    assert lc.prüfe_datei(str(tmp_path), 'beleg.pdf', ['*.pdf'], set(), []) == []
