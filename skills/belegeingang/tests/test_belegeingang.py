"""Erfundene Belege, keine echten Zugänge und kein Netzwerk in diesen Tests."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

MODUL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODUL / 'scripts'))
import sortieren as s
import datev_upload as u
import profil


@pytest.fixture
def cfg():
    return s.einstellungen(profil.lade_musterfirma())


@pytest.fixture
def meta():
    return {'datum': '2026-02-14', 'partner': 'Musterbüro', 'betrag': '42,37EUR', 'nummer': 'R-8'}


def anlegen(wurzel, cfg, name='roh.txt', inhalt=b'Erfundener Beleg', meta=None):
    eingang = wurzel / cfg['eingang']
    eingang.mkdir(parents=True, exist_ok=True)
    p = eingang / name
    p.write_bytes(inhalt)
    if meta is not None:
        manifest = wurzel / 'metadaten.json'
        daten = json.loads(manifest.read_text()) if manifest.exists() else {}
        daten[hashlib.sha256(inhalt).hexdigest()] = meta
        manifest.write_text(json.dumps(daten))
    return p


def test_schema_beispiel_und_musterfirma(cfg):
    assert cfg == yaml.safe_load((MODUL / 'beispiel.yaml').read_text())
    assert profil.prüfe(profil.lade_musterfirma()) == ([], [])


@pytest.mark.parametrize('feld,wert', [
    ('eingang', '../fremd'), ('eingang', '..'), ('monatsablage', 'Eingang'),
    ('datev_upload_adresse', 'falsch@example.test'), ('datev_upload_adresse', 'x\r\n@example.test'),
    ('benennung', '{datum}/{partner}_{betrag}_{nummer}'),
    ('benennung', '{datum}_{partner}_{betrag}_{nummer}_{datum}'),
])
def test_ungültiges_profil_stoppt(cfg, feld, wert):
    cfg[feld] = wert
    with pytest.raises(Exception):
        s.einstellungen({'module': {'belegeingang': cfg}})


def test_probelauf_ist_ohne_dateisystemwirkung(tmp_path, cfg, meta):
    p = anlegen(tmp_path, cfg, meta=meta)
    vorher = {str(x.relative_to(tmp_path)): x.read_bytes() for x in tmp_path.rglob('*') if x.is_file()}
    plan = s.sortieren(s.Lokal(tmp_path), cfg)
    assert plan == [{'datei': 'roh.txt', 'status': 'sortieren',
                     'ziel': 'Monatsablage/2026-02/2026-02-14_Musterbüro_42,37EUR_R-8.txt'}]
    assert vorher == {str(x.relative_to(tmp_path)): x.read_bytes() for x in tmp_path.rglob('*') if x.is_file()}
    assert p.exists() and not (tmp_path / cfg['monatsablage']).exists()


def test_sortiert_benennt_und_wiederholt_ohne_doppelwirkung(tmp_path, cfg, meta):
    anlegen(tmp_path, cfg, meta=meta)
    anlegen(tmp_path, cfg, '2026-01-03_Fantasieladen_3,19EUR_A-2.txt', b'Zweiter erfundener Beleg')
    ablage = s.Lokal(tmp_path, True)
    plan = s.sortieren(ablage, cfg, True)
    assert len(plan) == 2
    assert (tmp_path / 'Monatsablage/2026-02/2026-02-14_Musterbüro_42,37EUR_R-8.txt').read_bytes() == b'Erfundener Beleg'
    assert (tmp_path / 'Monatsablage/2026-01/2026-01-03_Fantasieladen_3,19EUR_A-2.txt').exists()
    assert s.sortieren(ablage, cfg, True) == []


def test_inhaltsdublette_auch_mit_anderem_namen(tmp_path, cfg, meta):
    anlegen(tmp_path, cfg, 'eins.txt', meta=meta)
    anlegen(tmp_path, cfg, 'zwei.txt', meta=meta)
    ablage = s.Lokal(tmp_path, True)
    plan = s.sortieren(ablage, cfg, True)
    assert sum(p['status'] == 'sortieren' for p in plan) == 1
    assert len(ablage.liste(cfg['monatsablage'], True)) == 1
    assert 'Dublette' in s.sortieren(ablage, cfg, True)[0]['status']
    assert len(ablage.liste(cfg['eingang'])) == 1  # Keine Löschung ohne Prüfung.


def test_namenskollision_überschreibt_nichts(tmp_path, cfg, meta):
    anlegen(tmp_path, cfg, 'eins.txt', b'Erfunden eins', meta)
    anlegen(tmp_path, cfg, 'zwei.txt', b'Erfunden zwei', meta)
    ablage = s.Lokal(tmp_path, True)
    s.sortieren(ablage, cfg, True)
    assert {b.inhalt for b in ablage.liste(cfg['monatsablage'], True)} == {b'Erfunden eins', b'Erfunden zwei'}


@pytest.mark.parametrize('absender,betreff,erwartet', [
    ('Person <post@werbung.example>', 'Beleg', True),
    ('post@sub.werbung.example', 'Beleg', True),
    ('post@nichtwerbung.example', 'Beleg', False),
    ('werbung.example@lieferant.example', 'Beleg', False),
    ('post@lieferant.example', 'Unser NEWSLETTER', True),
])
def test_ausschlüsse(cfg, absender, betreff, erwartet):
    assert s.ausgeschlossen({'absender': absender, 'betreff': betreff}, cfg) is erwartet


def test_unvollständige_und_ausgeschlossene_belege_bleiben(tmp_path, cfg, meta):
    anlegen(tmp_path, cfg, 'unbekannt.txt', b'Ohne Metadaten')
    anlegen(tmp_path, cfg, 'werbung.txt', b'Werbung', {**meta, 'betreff': 'Newsletter'})
    anlegen(tmp_path, cfg, 'AGB.txt', b'Bedingungen', meta)
    plan = s.sortieren(s.Lokal(tmp_path, True), cfg, True)
    assert sorted(p['status'] for p in plan) == ['ausgeschlossen', 'ausgeschlossen', 'prüfen: vollständige Belegmetadaten fehlen']
    assert len(list((tmp_path / 'Eingang').iterdir())) == 3


def test_schreibschutz_der_ablage(tmp_path, cfg, meta):
    anlegen(tmp_path, cfg, meta=meta)
    ablage = s.Lokal(tmp_path)
    b = ablage.liste(cfg['eingang'])[0]
    with pytest.raises(PermissionError):
        ablage.umbenenne(b, 'neu.txt')
    with pytest.raises(PermissionError):
        ablage.verschiebe(b, 'anderer-ordner')
    with pytest.raises(ValueError):
        ablage.pfad('../fremd')
    (tmp_path / 'Eingang/verweis.txt').symlink_to(tmp_path / 'Eingang/roh.txt')
    with pytest.raises(ValueError):
        ablage.liste(cfg['eingang'])


def test_abbruch_nach_umbenennung_ist_wiederholbar(tmp_path, cfg, meta):
    cfg['benennung'] = '{partner}_{datum}_{nummer}_{betrag}'
    anlegen(tmp_path, cfg, meta=meta)
    class Abbruch(s.Lokal):
        def verschiebe(self, beleg, ordner):
            raise OSError('Erfundener Ausfall')
    with pytest.raises(OSError):
        s.sortieren(Abbruch(tmp_path, True), cfg, True)
    # Auch ohne Metadatenmanifest kann der neue Name wieder eingelesen werden.
    (tmp_path / 'metadaten.json').write_text('{}')
    s.sortieren(s.Lokal(tmp_path, True), cfg, True)
    assert len(s.Lokal(tmp_path).liste(cfg['monatsablage'], True)) == 1


def test_benennung_mit_umlauten_und_gutschrift(cfg, meta):
    meta.update(partner='Büro / Süd', betrag='-42,37EUR', nummer='../R:8')
    name = s.dateiname(meta, cfg['benennung'], '.PDF')
    assert name == '2026-02-14_Büro-Süd_-42,37EUR_R-8.pdf'
    with pytest.raises(ValueError):
        s.metadaten('2026-02-30_Büro_2,00EUR_R.txt', {})


def upload_beleg(tmp_path, cfg):
    cfg['datev_upload_adresse'] = 'muster' + '@uploadmail.datev.de'
    monat = tmp_path / cfg['monatsablage'] / '2026-02'
    monat.mkdir(parents=True)
    # Kein PDF im Repo: nur Textbytes im temporären Testordner.
    (monat / 'muster.pdf').write_bytes(b'Erfundener Anhang')
    (monat / 'zweiter-name.pdf').write_bytes(b'Erfundener Anhang')
    return s.Lokal(tmp_path)


def test_upload_probelauf_ohne_smtp_oder_zustandsdatei(tmp_path, cfg, monkeypatch):
    ablage = upload_beleg(tmp_path, cfg)
    monkeypatch.setattr(u, 'smtp_sender', lambda: pytest.fail('SMTP im Probelauf'))
    status = tmp_path / 'zustand/gesendet.json'
    assert u.upload(ablage, cfg, status_pfad=status) == [{'datei': 'muster.pdf', 'status': 'Probelauf'}]
    assert not status.parent.exists()


def test_upload_einmal_je_inhalt_und_empfänger(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'zustand/gesendet.json'
    gesendet = []
    u.upload(ablage, cfg, True, status, lambda *args: gesendet.append(args))
    assert len(gesendet) == 1
    assert u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Doppelversand'))[0]['status'] == 'schon gesendet'
    cfg['datev_upload_adresse'] = 'anderes-ziel' + '@uploadmail.datev.de'
    u.upload(ablage, cfg, True, status, lambda *args: gesendet.append(args))
    assert len(gesendet) == 2


def test_unklarer_versand_wird_nicht_wiederholt(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'gesendet.json'
    def ausfall(*args):
        raise OSError('Erfundener Verbindungsabbruch nach Annahme')
    with pytest.raises(OSError):
        u.upload(ablage, cfg, True, status, ausfall)
    assert 'prüfen' in u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Erneuter Versand'))[0]['status']
    status.write_text('{defekt')
    with pytest.raises(ValueError):
        u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Versand bei kaputtem Status'))


def test_sperre_verhindert_parallelversand(tmp_path):
    lock = tmp_path / 'versand.lock'
    with s.sperre(lock, True):
        with pytest.raises(RuntimeError):
            with s.sperre(lock, True):
                pytest.fail('Zweite Sperre erhalten')
    assert not lock.exists()


class Antwort:
    def __init__(self, daten):
        self.daten = daten
    def execute(self):
        return self.daten


class DriveAttrappe:
    def __init__(self):
        self.aufrufe = []
    def files(self):
        return self
    def list(self, **kw):
        self.aufrufe.append(kw)
        if kw.get('pageToken'):
            return Antwort({'files': [{'id': 'zwei', 'name': 'zweite.txt'}]})
        return Antwort({'files': [{'id': 'eins', 'name': 'erste.txt'}], 'nextPageToken': 'weiter'})
    def update(self, **kw):
        pytest.fail('Schreiben im Probelauf')
    def create(self, **kw):
        pytest.fail('Ordner im Probelauf angelegt')


def test_drive_paginierung_und_schreibschutz():
    dienst = DriveAttrappe()
    drive = s.Drive('erfundene-wurzel', dienst=dienst)
    assert len(drive.kinder('ordner')) == 2
    assert all(k['supportsAllDrives'] and k['includeItemsFromAllDrives'] for k in dienst.aufrufe)
    b = s.Beleg('datei', 'roh.txt', 'Eingang', b'Muster', {})
    with pytest.raises(PermissionError):
        drive.umbenenne(b, 'neu.txt')
    with pytest.raises(PermissionError):
        drive.verschiebe(b, 'Monatsablage')


def test_cli_sortiert_tmp_musterbelege(tmp_path, cfg, meta, monkeypatch):
    p = profil.lade_musterfirma()
    profilpfad = tmp_path / 'profil.yaml'
    profilpfad.write_text(yaml.safe_dump(p, allow_unicode=True))
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    wurzel = tmp_path / 'daten/belegeingang'
    anlegen(wurzel, cfg, meta=meta)
    befehl = [sys.executable, str(MODUL / 'scripts/sortieren.py'), '--profil', str(profilpfad)]
    probe = subprocess.run(befehl, capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr
    assert not (wurzel / cfg['monatsablage']).exists()
    lauf = subprocess.run([*befehl, '--ausführen'], capture_output=True, text=True)
    assert lauf.returncode == 0, lauf.stderr
    assert (wurzel / 'Monatsablage/2026-02/2026-02-14_Musterbüro_42,37EUR_R-8.txt').exists()


def test_workflow_und_profil_zeitplan_passen(cfg):
    w = yaml.safe_load((MODUL / 'vorlagen/belegeingang-sync.yml').read_text())
    assert w['on']['schedule'][0]['cron'] == cfg['zeitplan']['cron_utc']
    assert w['permissions'] == {'contents': 'read'}
    assert w['on']['workflow_dispatch']['inputs']['ausfuehren']['default'] is False


def test_workflow_temporäre_pfade_ohne_runner_im_job_env(tmp_path):
    w = yaml.safe_load((MODUL / 'vorlagen/belegeingang-sync.yml').read_text())
    job = w['jobs']['sortieren']
    assert all('runner.' not in wert for wert in job['env'].values())
    umgebung = tmp_path / 'github-env'
    lauf = subprocess.run(
        ['bash', '-e', '-o', 'pipefail', '-c', job['steps'][0]['run']],
        env={'RUNNER_TEMP': str(tmp_path), 'GITHUB_ENV': str(umgebung)},
        capture_output=True, text=True,
    )
    assert lauf.returncode == 0, lauf.stderr
    assert dict(zeile.split('=', 1) for zeile in umgebung.read_text().splitlines()) == {
        'STEUER_SKILLS_PROFIL': str(tmp_path / 'firmenprofil.yaml'),
        'STEUER_SKILLS_DATEN': str(tmp_path / 'belegeingang-daten'),
    }


def test_workflow_prüfbedarf_und_fehler_melden_monitorfehler():
    w = yaml.safe_load((MODUL / 'vorlagen/belegeingang-sync.yml').read_text())
    schritt = next(schritt for schritt in w['jobs']['sortieren']['steps']
                   if schritt.get('name') == 'Sortieren')
    for code in (0, 2, 1, 7):
        lauf = subprocess.run(
            ['bash', '-e', '-o', 'pipefail', '-c',
             f'python() {{ return {code}; }}\n' + schritt['run']],
            env={'EREIGNIS': 'schedule', 'AUSFUEHREN': 'false', 'AUTOMATIK': ''},
            capture_output=True, text=True,
        )
        assert lauf.returncode == code, lauf.stderr
        assert ('::warning::' in lauf.stdout) == (code == 2)
        monitor = next(schritt for schritt in w['jobs']['sortieren']['steps']
                       if schritt.get('name') == 'Optionalen Laufmonitor benachrichtigen')
        assert monitor['if'] == 'always()'
        assert monitor['env']['ERGEBNIS'] == '${{ job.status }}'
        ping = subprocess.run(
            ['bash', '-e', '-o', 'pipefail', '-c',
             'curl() { printf "%s\\n" "${@: -1}"; }\n' + monitor['run']],
            env={'HEALTHCHECKS_URL': 'https://monitor.example.test/ping',
                 'ERGEBNIS': 'success' if lauf.returncode == 0 else 'failure'},
            capture_output=True, text=True,
        )
        assert ping.returncode == 0, ping.stderr
        assert ping.stdout.strip() == 'https://monitor.example.test/ping' + ('/fail' if code else '')


def test_upload_ohne_adresse_braucht_keinen_zugang(cfg):
    assert u.upload(None, cfg, True) == [{'status': 'DATEV-Upload nicht eingerichtet'}]


def test_upload_schließt_anhangmuster_aus(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    (tmp_path / 'Monatsablage/2026-02/AGB.pdf').write_bytes(b'Erfundene Bedingungen')
    assert len(u.upload(ablage, cfg, status_pfad=tmp_path / 'gesendet.json')) == 1


@pytest.mark.parametrize('port', ['465', '587'])
def test_smtp_tls_und_ein_anhang(monkeypatch, port):
    ereignisse = []
    for key, wert in {'SMTP_HOST': 'smtp.example.test', 'SMTP_PORT': port,
                      'SMTP_USER': 'benutzer', 'SMTP_PASSWORD': 'nur-erfundener-testwert',
                      'SMTP_ABSENDER': 'belege@example.test'}.items():
        monkeypatch.setenv(key, wert)
    class SMTP:
        def __init__(self, *args, **kw):
            ereignisse.append(('verbindung', kw))
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def ehlo(self):
            ereignisse.append(('ehlo', None))
        def starttls(self, **kw):
            ereignisse.append(('tls', kw))
        def login(self, *args):
            ereignisse.append(('login', None))
        def send_message(self, mail):
            anhänge = list(mail.iter_attachments())
            assert len(anhänge) == 1
            assert anhänge[0].get_payload(decode=True) == b'Erfundener Beleg'
            assert mail['From'] == 'belege@example.test'
            ereignisse.append(('mail', None))
            return {}
    monkeypatch.setattr(u.smtplib, 'SMTP', SMTP)
    monkeypatch.setattr(u.smtplib, 'SMTP_SSL', SMTP)
    senden = u.smtp_sender()
    senden(s.Beleg('x', 'muster.pdf', 'Monatsablage/2026-02', b'Erfundener Beleg', {}),
           'muster' + '@uploadmail.datev.de', 'erfundene-kennung')
    namen = [e[0] for e in ereignisse]
    if port == '587':
        assert namen.index('tls') < namen.index('login') < namen.index('mail')
    else:
        assert ereignisse[0][1]['context'].check_hostname


def test_upload_monatsgrenze_schützt_altbestand(tmp_path, cfg, monkeypatch, capsys):
    ablage = upload_beleg(tmp_path, cfg)
    alt = tmp_path / cfg['monatsablage'] / '2026-01'
    alt.mkdir()
    (alt / 'alt.pdf').write_bytes(b'Erfundener Altbestand')
    später = tmp_path / cfg['monatsablage'] / '2026-03'
    später.mkdir()
    (später / 'neu.tiff').write_bytes(b'Erfundener neuer Beleg')
    status = tmp_path / 'zustand/gesendet.json'
    monkeypatch.setattr(u, 'lade', lambda _: {})
    monkeypatch.setattr(u, 'einstellungen', lambda _: cfg)
    monkeypatch.setattr(u, 'ablage_aus_profil', lambda _: ablage)
    monkeypatch.setattr(u, 'daten_pfad', lambda *args: status)
    gesendet = []
    monkeypatch.setattr(u, 'smtp_sender', lambda: lambda b, *args: gesendet.append(b.name))
    for ausführen in (False, True):
        monkeypatch.setattr(sys, 'argv', ['datev_upload.py', '--ab', '2026-02'] +
                            (['--ausführen'] if ausführen else []))
        assert u.main() == 0
        plan = json.loads(capsys.readouterr().out)
        assert [p['datei'] for p in plan] == ['muster.pdf', 'neu.tiff']
        assert status.exists() is ausführen
        assert gesendet == (['muster.pdf', 'neu.tiff'] if ausführen else [])
    for ungültig in ('2026-00', '2026-13', '2026-2', 'beliebig'):
        with pytest.raises(ValueError):
            u.upload(ablage, cfg, True, status, ab=ungültig)
    assert gesendet == ['muster.pdf', 'neu.tiff']
