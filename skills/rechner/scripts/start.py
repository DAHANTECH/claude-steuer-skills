#!/usr/bin/env python3
"""Statische Rechner-App ausschließlich auf der lokalen Loopback-Adresse ausliefern."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit
import webbrowser

APP = Path(__file__).resolve().parents[1] / 'app'


def daten_pfad(*teile):
    # Gleicher Vertrag wie scripts/profil.py; der Starter braucht nur die Standardbibliothek.
    return Path(os.environ.get('STEUER_SKILLS_DATEN') or '~/Steuer-Skills/daten').expanduser().joinpath(*teile)


def handler(app, vorbelegung):
    app = Path(app).resolve()
    vorbelegung = Path(vorbelegung)

    class Auslieferung(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            host = self.headers.get('Host', '')
            if host not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'):
                self.send_error(403)
                return
            route = unquote(urlsplit(self.path).path)
            if route == '/vorbelegung.json':
                datei = vorbelegung
            elif route == '/import.json':
                datei = daten_pfad('rechner', 'import.json')
            else:
                relative = 'index.html' if route == '/' else route.lstrip('/')
                datei = (app / relative).resolve()
                if not datei.is_relative_to(app) or (relative != 'index.html' and not relative.startswith('assets/')):
                    self.send_error(404)
                    return
            if not datei.is_file():
                self.send_error(404)
                return
            try:
                data = datei.read_bytes()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(datei.name)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
            self.end_headers()
            self.wfile.write(data)

    return Auslieferung


def server_erstellen(app=APP, vorbelegung=None, port=0):
    if not (Path(app) / 'index.html').is_file():
        raise FileNotFoundError('App-Build fehlt: skills/rechner/app/index.html')
    class LokalerServer(ThreadingHTTPServer):
        allow_reuse_port = False
    return LokalerServer(('127.0.0.1', port), handler(app, vorbelegung or daten_pfad('rechner', 'vorbelegung.json')))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--öffnen', action='store_true')
    parser.add_argument('--port', type=int, default=8765, help='Fester Browser-Speicherort; 0 wählt einen freien Port')
    args = parser.parse_args(argv)
    try:
        try:
            server = server_erstellen(port=args.port)
        except OSError as exc:
            import errno
            if exc.errno != errno.EADDRINUSE:
                raise
            server = server_erstellen(port=0)
            print('Standardport belegt. Neuer Port hat einen anderen Browser-Speicher. Daten bei Bedarf importieren.', flush=True)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'ABBRUCH: {exc}\n')
    adresse = f'http://127.0.0.1:{server.server_port}/'
    print(adresse, flush=True)
    if args.öffnen:
        webbrowser.open(adresse)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
