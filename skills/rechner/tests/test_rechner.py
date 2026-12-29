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
