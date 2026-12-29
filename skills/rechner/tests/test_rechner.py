import importlib.util
import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def modul(name):
    spec = importlib.util.spec_from_file_location('rechner_' + name, SCRIPTS / (name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vorbelegung_nur_belegte_felder(tmp_path):
    m = modul('vorbelegung')
    p = {'firma': {'sitzland': 'DE'}, 'person': {'familienstand': 'ledig', 'kinder': 0, 'vorname': 'Erfunden'}}
    assert m.sammeln(p, tmp_path) == {'familienstand': 'ledig', 'kinder': 0}
    (tmp_path / 'kennzahlen.json').write_text(json.dumps({'zeitraum': '2026-Q1', 'kennzahlen': {'81': '735.00'}}))
    assert 'gewinn_bisher' not in m.sammeln(p, tmp_path)
    assert m.sammeln(p, tmp_path)['jahr'] == 2026
    (tmp_path / 'rechner-uebergabe.json').write_text(json.dumps({'jahr': 2026, 'gewinn_bisher': 7312.45}))
    assert m.sammeln(p, tmp_path)['gewinn_bisher'] == 7312.45


def test_widerspruch_und_ungueltige_angaben(tmp_path):
    m = modul('vorbelegung')
    (tmp_path / 'rechner-uebergabe.json').write_text('{"kinder": 2}')
    with pytest.raises(ValueError, match='Widersprüchliche'):
        m.sammeln({'person': {'kinder': 0}}, tmp_path)
    for value in ({'gewinn_bisher': 'unbekannt'}, {'jahr': 2035}, {'kinder': -1}, {'geheim': 'x'}, {'fixkosten_firma': [{'name': 'Miete'}]}):
        with pytest.raises(ValueError):
            m.prüfen(value)
    with pytest.raises(ValueError, match='österreichische'):
        m.sammeln({'firma': {'sitzland': 'AT'}}, tmp_path)


def test_skript_schreibt_nur_nutzerdaten(tmp_path, monkeypatch):
    m = modul('vorbelegung')
    profil = tmp_path / 'profil.yaml'
    profil.write_text('firma:\n  sitzland: DE\nperson:\n  kinder: 0\n  kirchensteuer: false\n')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    assert m.main(['--profil', str(profil)]) == 0
    ziel = tmp_path / 'daten/rechner/vorbelegung.json'
    assert json.loads(ziel.read_text()) == {'kinder': 0, 'kirchensteuer': False}
    assert m.main(['--profil', str(profil)]) == 0
    assert m.main(['--profil', str(tmp_path / 'fehlt.yaml')]) == 1
    assert json.loads(ziel.read_text())['kinder'] == 0
    # Geändertes Profil: neue Vorbelegung, alte Fassung als Sicherung.
    profil.write_text('firma:\n  sitzland: DE\nperson:\n  kinder: 2\n  kirchensteuer: false\n')
    assert m.main(['--profil', str(profil)]) == 0
    assert json.loads(ziel.read_text())['kinder'] == 2
    assert json.loads((ziel.parent / 'vorbelegung.json.bak').read_text())['kinder'] == 0


def test_server_liefert_app_und_vorbelegung_ohne_browser(tmp_path):
    m = modul('start')
    app = tmp_path / 'app'
    app.mkdir()
    (app / 'assets').mkdir()
    (app / 'index.html').write_text('<html>Rechner</html>')
    (app / 'assets/app.js').write_text('const rechner = true;')
    secret = tmp_path / 'privat.txt'
    secret.write_text('Nicht öffentlich')
    (app / 'assets/link.txt').symlink_to(secret)
    vorbelegung = tmp_path / 'vorbelegung.json'
    vorbelegung.write_text('{"jahr":2026}')
    with m.server_erstellen(app, vorbelegung) as server:
        assert server.server_address[0] == '127.0.0.1'
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(base + '/') as r:
                assert b'Rechner' in r.read()
                assert r.headers['Cache-Control'] == 'no-store'
            assert json.load(urlopen(base + '/vorbelegung.json')) == {'jahr': 2026}
            assert b'rechner' in urlopen(base + '/assets/app.js').read()
            for path in ('/../privat.txt', '/%2e%2e/privat.txt', '/assets/link.txt', '/assets/', '/scripts/start.py'):
                with pytest.raises(HTTPError) as e:
                    urlopen(base + path)
                assert e.value.code == 404
            with pytest.raises(HTTPError) as e:
                urlopen(Request(base + '/', headers={'Host': 'fremde-seite.invalid'}))
            assert e.value.code == 403
            with pytest.raises(HTTPError) as e:
                urlopen(Request(base + '/', data=b'kein Schreiben'))
            assert e.value.code == 501
            vorbelegung.unlink()
            with pytest.raises(HTTPError) as e:
                urlopen(base + '/vorbelegung.json')
            assert e.value.code == 404
        finally:
            server.shutdown()
            thread.join(timeout=3)


def test_server_bindet_nur_loopback_ohne_netzwerk(tmp_path, monkeypatch):
    """Serverkonfiguration prüfen; HTTP-Antworten prüft der echte Handler unten."""
    m = modul('start')
    app = tmp_path / 'app'
    app.mkdir()
    (app / 'index.html').write_text('<html>Rechner</html>')
    bindungen = []
    aktivierungen = []
    # Nur die Netzwerkgrenze ersetzen: Der echte Server wird erstellt und geschlossen.
    monkeypatch.setattr(m.ThreadingHTTPServer, 'server_bind', lambda server: bindungen.append(server.server_address))
    monkeypatch.setattr(m.ThreadingHTTPServer, 'server_activate', lambda server: aktivierungen.append(server.server_address))
    with m.server_erstellen(app, tmp_path / 'vorbelegung.json', port=8765) as server:
        assert server.server_address == ('127.0.0.1', 8765)
        assert server.allow_reuse_port is False
        assert bindungen == [('127.0.0.1', 8765)]
        assert aktivierungen == bindungen
    assert server.socket.fileno() == -1


def test_start_main_oeffnet_nur_auf_wunsch(monkeypatch, capsys):
    m = modul('start')
    geöffnet = []
    class Server:
        server_port = 12345
        closed = False
        def serve_forever(self):
            raise KeyboardInterrupt
        def server_close(self):
            self.closed = True
    server = Server()
    monkeypatch.setattr(m, 'server_erstellen', lambda **_: server)
    monkeypatch.setattr(m.webbrowser, 'open', geöffnet.append)
    assert m.main([]) == 0
    assert not geöffnet
    assert server.closed
    assert m.main(['--öffnen']) == 0
    assert geöffnet == ['http://127.0.0.1:12345/']
    assert '127.0.0.1' in capsys.readouterr().out


def test_build_ist_enthalten():
    m = modul('start')
    assert (m.APP / 'index.html').is_file()
    assert list((m.APP / 'assets').glob('*.js'))


def test_http_handler_ohne_netzwerk(tmp_path):
    """HTTP-Protokoll einschließlich Schutzgrenzen ohne Socket ausführen."""
    import io
    from types import SimpleNamespace
    m = modul('start')
    app = tmp_path / 'app'
    app.mkdir()
    (app / 'assets').mkdir()
    (app / 'index.html').write_text('<html>Rechner</html>')
    (app / 'assets/app.js').write_text('const rechner = true;')
    vor = tmp_path / 'vorbelegung.json'
    vor.write_text('{"jahr":2026}')
    geheim = tmp_path / 'privat.txt'
    geheim.write_text('nicht ausliefern')
    (app / 'assets/link.txt').symlink_to(geheim)

    def anfrage(pfad, host='127.0.0.1:8765', method='GET'):
        class Transport:
            def __init__(self):
                self.output = io.BytesIO()
            def makefile(self, *_):
                return io.BytesIO(f'{method} {pfad} HTTP/1.0\r\nHost: {host}\r\n\r\n'.encode())
            def sendall(self, data):
                self.output.write(data)
        verbindung = Transport()
        m.handler(app, vor)(verbindung, ('127.0.0.1', 12345), SimpleNamespace(server_port=8765))
        return verbindung.output.getvalue()

    assert b'200 OK' in anfrage('/')
    assert b'<html>Rechner</html>' in anfrage('/')
    assert b'Cache-Control: no-store' in anfrage('/')
    assert b'const rechner' in anfrage('/assets/app.js')
    assert b'{"jahr":2026}' in anfrage('/vorbelegung.json')
    for pfad in ('/../privat.txt', '/%2e%2e/privat.txt', '/assets/link.txt', '/assets/', '/scripts/start.py'):
        assert b'404 Not Found' in anfrage(pfad)
    assert b'403 Forbidden' in anfrage('/', 'fremde-seite.invalid')
    assert b'501 Unsupported method' in anfrage('/', method='POST')
    assert b'Content-Type: application/json' in anfrage('/vorbelegung.json')
    assert b'Cross-Origin-Resource-Policy: same-origin' in anfrage('/vorbelegung.json')
    vor.unlink()
    assert b'404 Not Found' in anfrage('/vorbelegung.json')


def test_neuestes_unterstütztes_steuerpaket_jahr(tmp_path):
    m = modul('vorbelegung')
    for jahr in (2023, 2028, 2027, 2025, 2024, 2026):
        ordner = tmp_path / str(jahr)
        ordner.mkdir()
        (ordner / 'kennzahlen.json').write_text(json.dumps({'zeitraum': f'{jahr}-Q1'}))
    assert m.sammeln({}, tmp_path) == {'jahr': 2027}
    assert m.sammeln({}, tmp_path / '2027') == {'jahr': 2027}
    assert m.sammeln({}, tmp_path / '2028') == {}
    assert m.sammeln({}, tmp_path / '2023') == {}
    assert m.sammeln({}, tmp_path / '2025') == {'jahr': 2025}


def test_agent_import_schreibt_gültige_eingabe(tmp_path, monkeypatch, capsys):
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    eingabe = tmp_path / 'eingabe.json'
    daten = {'jahr': 2026, 'gewinn_bisher': -25.5, 'kinder': 0, 'kirchensteuer': False,
             'fixkosten_firma': [{'name': 'Büro', 'betrag': 12.5, 'turnus': 'jährlich', 'vorsteuer': True}]}
    eingabe.write_text(json.dumps(daten), encoding='utf-8')
    assert m.main(['--eingabe', str(eingabe)]) == 0
    ziel = tmp_path / 'rechner/import.json'
    assert json.loads(ziel.read_text(encoding='utf-8')) == daten
    assert str(ziel) in capsys.readouterr().out
    assert list(ziel.parent.iterdir()) == [ziel]


@pytest.mark.parametrize('daten', [
    {'unbekannt': 1}, {'kinder': 'zwei'}, {'jahr': True}, {'jahr': 2028},
    {'jahr': 2023}, {'jahr': 2025.5}, {'kinder': -1}, {'kinder': 0.5},
    {'gewinn_bisher': None}, {'gewinn_bisher': float('nan')},
    {'gewinn_bisher': float('inf')}, {'gewerbesteuer_hebesatz': -1},
    {'kirchensteuer': 1}, {'bundesland': 42}, {'familienstand': []},
    {'zusammenveranlagung': True}, {'kirchensteuer': True},
    {'fixkosten_privat': {}}, {'fixkosten_firma': [{'name': 'Miete'}]},
    {'fixkosten_privat': [{'name': 'Miete', 'betrag': -1, 'turnus': 'monatlich', 'vorsteuer': False}]},
    {'fixkosten_privat': [{'name': 'Miete', 'betrag': True, 'turnus': 'monatlich', 'vorsteuer': False}]},
    {'__proto__': {}}, [], None,
])
def test_agent_import_lehnt_ungültige_eingabe_ab(tmp_path, monkeypatch, capsys, daten):
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    eingabe = tmp_path / 'eingabe.json'
    eingabe.write_text(json.dumps(daten), encoding='utf-8')
    assert m.main(['--eingabe', str(eingabe)]) == 1
    assert 'ABBRUCH:' in capsys.readouterr().err
    assert not (tmp_path / 'rechner').exists()


def test_agent_import_prüfen_schreibt_nichts(tmp_path, monkeypatch):
    import io
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    monkeypatch.setattr(m.sys, 'stdin', io.StringIO('{"jahr":2024}'))
    assert m.main(['--prüfen']) == 0
    assert not list(tmp_path.iterdir())


def test_agent_import_sichert_vorhandene_datei(tmp_path, monkeypatch):
    import io
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    ziel = tmp_path / 'rechner/import.json'
    ziel.parent.mkdir()
    original = b'{"kinder":0}\n'
    ziel.write_bytes(original)
    monkeypatch.setattr(m.sys, 'stdin', io.StringIO('{"kinder":2}'))
    assert m.main([]) == 0
    assert json.loads(ziel.read_text()) == {'kinder': 2}
    assert ziel.with_name('import.json.bak').read_bytes() == original
    monkeypatch.setattr(m.sys, 'stdin', io.StringIO('{"kinder":"falsch"}'))
    assert m.main([]) == 1
    assert json.loads(ziel.read_text()) == {'kinder': 2}
    assert ziel.with_name('import.json.bak').read_bytes() == original


def test_agent_import_fehlende_datei_und_defektes_json(tmp_path, monkeypatch):
    import io
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    assert m.main(['--eingabe', str(tmp_path / 'fehlt.json')]) == 1
    monkeypatch.setattr(m.sys, 'stdin', io.StringIO('{'))
    assert m.main([]) == 1
    assert not list(tmp_path.iterdir())


def test_agent_import_schreibfehler_erhält_alte_datei(tmp_path, monkeypatch):
    import io
    m = modul('agent_import')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    ziel = tmp_path / 'rechner/import.json'
    ziel.parent.mkdir()
    ziel.write_text('{"kinder":0}')
    replace = m.os.replace
    def ersetzen(quelle, zielpfad):
        if zielpfad == ziel:
            raise OSError('Schreiben fehlgeschlagen')
        replace(quelle, zielpfad)
    monkeypatch.setattr(m.os, 'replace', ersetzen)
    monkeypatch.setattr(m.sys, 'stdin', io.StringIO('{"kinder":2}'))
    assert m.main([]) == 1
    assert json.loads(ziel.read_text()) == {'kinder': 0}
    assert sorted(p.name for p in ziel.parent.iterdir()) == ['import.json', 'import.json.bak']


def test_server_liefert_agent_import_und_ohne_datei_404(tmp_path, monkeypatch):
    """Echten HTTP-Handler ohne Netzwerkzugriff mit isolierten Daten prüfen."""
    import io
    from types import SimpleNamespace
    m = modul('start')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    ziel = tmp_path / 'rechner/import.json'
    ziel.parent.mkdir()

    def anfrage(host='127.0.0.1:8765', methode='GET'):
        class Transport:
            def __init__(self):
                self.output = io.BytesIO()
            def makefile(self, *_):
                return io.BytesIO(f'{methode} /import.json HTTP/1.0\r\nHost: {host}\r\n\r\n'.encode())
            def sendall(self, daten):
                self.output.write(daten)
        verbindung = Transport()
        m.handler(tmp_path / 'app', tmp_path / 'vorbelegung.json')(
            verbindung, ('127.0.0.1', 12345), SimpleNamespace(server_port=8765))
        return verbindung.output.getvalue()

    assert b'404 Not Found' in anfrage()
    ziel.write_text('{"jahr":2026}')
    antwort = anfrage()
    assert b'200 OK' in antwort
    assert antwort.endswith(b'{"jahr":2026}')
    assert b'Content-Type: application/json' in antwort
    assert b'Cache-Control: no-store' in antwort
    assert b'Cross-Origin-Resource-Policy: same-origin' in antwort
    assert b'403 Forbidden' in anfrage('fremde-seite.invalid')
    assert b'501 Unsupported method' in anfrage(methode='POST')


def test_planjahre_in_python_und_app_gleich():
    import re
    ts = (Path(__file__).resolve().parents[3] / 'apps/rechner/src/lib/tax/estimate2026.ts').read_text(encoding='utf-8')
    jahre = [int(j) for j in re.search(r'export const PLANJAHRE = \[([^\]]+)\]', ts)[1].split(',')]
    assert modul('agent_import').PLANJAHRE == (min(jahre), max(jahre))
    v = modul('vorbelegung')
    assert (v.PLANJAHR_MIN, v.PLANJAHR_MAX) == (min(jahre), max(jahre))
