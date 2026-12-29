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


def test_upload_einmal_je_inhalt_auch_bei_adresswechsel(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'zustand/gesendet.json'
    gesendet = []
    u.upload(ablage, cfg, True, status, lambda *args: gesendet.append(args), ab='2026-02')
    assert len(gesendet) == 1
    assert u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Doppelversand'))[0]['status'] == 'schon gesendet'
    cfg['datev_upload_adresse'] = 'anderes-ziel' + '@uploadmail.datev.de'
    probe = u.upload(ablage, cfg, status_pfad=status)
    assert 'DATEV-Adresse geändert' in probe[0]['status']
    assert probe[1]['status'] == 'schon gesendet'
    u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Doppelversand'))
    assert len(gesendet) == 1


def test_unklarer_versand_wird_nicht_wiederholt(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'gesendet.json'
    def ausfall(*args):
        raise OSError('Erfundener Verbindungsabbruch nach Annahme')
    with pytest.raises(OSError):
        u.upload(ablage, cfg, True, status, ausfall, ab='2026-02')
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


def test_workflow_nur_echte_fehler_melden_monitorfehler():
    w = yaml.safe_load((MODUL / 'vorlagen/belegeingang-sync.yml').read_text())
    schritt = next(schritt for schritt in w['jobs']['sortieren']['steps']
                   if schritt.get('name') == 'Sortieren')
    for code in (0, 1):
        lauf = subprocess.run(
            ['bash', '-e', '-o', 'pipefail', '-c',
             f'python() {{ return {code}; }}\n' + schritt['run']],
            env={'EREIGNIS': 'schedule', 'AUSFUEHREN': 'false', 'AUTOMATIK': ''},
            capture_output=True, text=True,
        )
        assert lauf.returncode == code, lauf.stderr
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
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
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


def mini_pdf(text):
    """Ein Text-PDF von Hand bauen; nur flüchtige Bytes, keine Repository-Datei."""
    zeilen = text.splitlines()
    strom = ('BT /F1 12 Tf 40 780 Td 16 TL ' + ' '.join(
        '(' + z.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)') + ') Tj T*'
        for z in zeilen) + ' ET').encode('latin-1')
    objekte = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] '
        b'/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Length ' + str(len(strom)).encode() + b' >>\nstream\n' + strom + b'\nendstream',
    ]
    daten = b'%PDF-1.4\n'
    positionen = [0]
    for i, objekt in enumerate(objekte, 1):
        positionen.append(len(daten))
        daten += f'{i} 0 obj\n'.encode() + objekt + b'\nendobj\n'
    start = len(daten)
    daten += b'xref\n0 6\n0000000000 65535 f \n'
    daten += b''.join(f'{pos:010d} 00000 n \n'.encode() for pos in positionen[1:])
    return daten + f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode()


@pytest.mark.parametrize('datum', ['14.02.2026', '2026-02-14', '14 Feb 2026'])
@pytest.mark.parametrize('betrag', ['1.234,56 EUR', 'EUR 1,234.56'])
@pytest.mark.parametrize('sprache', ['de', 'en'])
def test_erkenne_erfundene_rechnungen(datum, betrag, sprache):
    beschriftungen = ('Rechnungsdatum', 'Rechnungsnummer', 'Gesamt') if sprache == 'de' else (
        'Invoice date', 'Invoice number', 'Total')
    text = (f'Fantasiewerk GmbH\n{beschriftungen[0]}: {datum}\n'
            f'{beschriftungen[1]}: R-123\nLieferdatum: 01.02.2026\nDue date: 20 Feb 2026\n'
            f'Netto: 1037,45 EUR\nSubtotal: 1037.45 EUR\n{beschriftungen[2]}: {betrag}\n')
    assert s.erkenne(text) == {'datum': '2026-02-14', 'partner': 'Fantasiewerk GmbH',
                              'betrag': '1234,56EUR', 'nummer': 'R-123'}


@pytest.mark.parametrize('text,feld', [
    ('Rechnungsdatum: 31.02.2026', 'datum'),
    ('Invoice date: 14 Feb 2026\nInvoice date: 15 Feb 2026', 'datum'),
    ('Due date: 14 Feb 2026', 'datum'),
    ('Total: 1,234.56', 'betrag'),
    ('Subtotal: 12.34 EUR\nNet total: 12.34 EUR', 'betrag'),
    ('Total: 12.34 EUR\nGesamt: 13,45 EUR', 'betrag'),
    ('Total: $12.34', 'betrag'),
    ('Rechnungsnummer: A-1\nRechnungsnummer: B-2', 'nummer'),
    ('Rechnung\nRechnung an: Fantasiewerk GmbH', 'partner'),
    ('Invoice\nBill to\nFantasiewerk GmbH', 'partner'),
])
def test_erkenne_unsicheres_bleibt_offen(text, feld):
    assert feld not in s.erkenne(text)


@pytest.mark.parametrize('text,erwartet', [
    ('Summe MwSt 19%: 19,00 €\nRechnungsbetrag: 119,00 €', '119,00EUR'),
    ('Total excl. VAT: 100.00 EUR\nAmount due: 119.00 EUR', None),
])
def test_steuer_und_nettosummen_sind_kein_bruttobetrag(text, erwartet):
    assert s.erkenne(text).get('betrag') == erwartet


@pytest.mark.parametrize('beschriftung', ['Rechnungsbetrag', 'Endbetrag'])
def test_nettosumme_neben_bruttobetrag_bleibt_zur_prüfung(tmp_path, cfg, beschriftung):
    text = ('Fantasiewerk GmbH\nRechnungsdatum: 14.02.2026\nRechnungsnummer: R-123\n'
            f'Summe: 100,00 €\nMwSt 19%: 19,00 €\n{beschriftung}: 119,00 €')
    assert 'betrag' not in s.erkenne(text)
    quelle = anlegen(tmp_path, cfg, 'Rechnung.pdf', mini_pdf(text.replace('€', 'EUR')))
    assert s.sortieren(s.Lokal(tmp_path, True), cfg, True)[0]['status'].startswith('prüfen')
    assert quelle.exists()


@pytest.mark.parametrize('hinweis', [
    'Bitte Rechnungsnummer angeben.', 'Invoice notes: 2026', 'Invoice notes123: offen',
])
def test_fließtext_ist_keine_rechnungsnummer(hinweis):
    text = f'Rechnungsnummer\nR-123\n{hinweis}'
    assert 'nummer' not in s.erkenne(text)
    for beschriftung in ('Rechnungs-Nr.', 'Invoice no.', 'Invoice #'):
        assert s.erkenne(f'{text}\n{beschriftung}: R-123')['nummer'] == 'R-123'


def test_eigene_firma_im_pdf_kopf_bleibt_zur_prüfung(tmp_path, monkeypatch, capsys):
    firma = profil.lade_musterfirma()
    firma['firma']['name'] = 'Meine Firma GmbH'
    cfg = s.einstellungen(firma)
    inhalt = mini_pdf('MEINE FIRMA GMBH\nHerr Beispiel\nFantasiewerk GmbH\n'
                      'Rechnungsdatum: 14.02.2026\nRechnungsnummer: R-123\nGesamt: 119,00 EUR')
    quelle = anlegen(tmp_path, cfg, 'Rechnung.pdf', inhalt)
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    monkeypatch.setattr(s, 'lade', lambda _: firma)
    monkeypatch.setattr(s, 'ablage_aus_profil', lambda cfg, ausführen: s.Lokal(tmp_path, ausführen))
    monkeypatch.setattr(sys, 'argv', ['sortieren', '--ausführen'])
    assert s.main() == 0
    assert json.loads(capsys.readouterr().out)[0]['status'].startswith('prüfen')
    assert quelle.read_bytes() == inhalt
    assert not (tmp_path / cfg['monatsablage']).exists()


def test_pdf_dependency_error_bleibt_zur_prüfung(monkeypatch):
    from pypdf.errors import DependencyError

    def unlesbar(*args, **kwargs):
        raise DependencyError('Erfundener Fehler beim Lesen eines verschlüsselten PDFs')

    monkeypatch.setattr('pypdf.PdfReader', unlesbar)
    assert s.pdf_metadaten(b'Erfundener PDF-Inhalt') == {}


def test_normaler_pdf_anhang_wird_sortiert(tmp_path, cfg):
    inhalt = mini_pdf('Fantasiewerk GmbH\nRechnungsdatum: 14.02.2026\n'
                      'Rechnungsnummer: 123\nNetto: 1037,45 EUR\nGesamt: 1.234,56 EUR')
    anlegen(tmp_path, cfg, 'Rechnung_123.pdf', inhalt)
    ablage = s.Lokal(tmp_path, True)
    plan = s.sortieren(ablage, cfg, True)
    ziel = 'Monatsablage/2026-02/2026-02-14_Fantasiewerk-GmbH_1234,56EUR_123.pdf'
    assert plan[0]['ziel'] == ziel
    assert (tmp_path / ziel).read_bytes() == inhalt
    assert s.sortieren(ablage, cfg, True) == []


def test_pdf_ergänzt_nur_fehlendes_und_absender_hat_vorrang(cfg):
    inhalt = mini_pdf('Fantasiewerk GmbH\nInvoice date: 14 Feb 2026\n'
                      'Invoice no.: 123\nTotal: 1,234.56 USD')
    meta = s.metadaten('Rechnung_123.pdf', {'absender': 'Beispielwerk <post@example.test>',
                                          'datum': '2026-02-13'}, inhalt=inhalt)
    assert meta['partner'] == 'Beispielwerk'
    assert meta['datum'] == '2026-02-13'
    assert meta['betrag'] == '1234,56USD'
    assert s.metadaten('Rechnung.pdf', {'absender': 'post@example.test'}, inhalt=inhalt)['partner'] == 'Fantasiewerk GmbH'



@pytest.mark.parametrize('zeile', ['Gesamt: 1 234,56 EUR', 'Gesamt: 1\u00a0234,56 €', 'Summe 1\u202f234,56 EUR'])
def test_leerzeichen_als_tausendertrennung(zeile):
    assert s.erkenne(zeile)['betrag'] == '1234,56EUR'


def test_tabellenkopf_ohne_zahl_blockiert_betrag_nicht():
    assert s.erkenne('Pos Menge Preis Gesamt\nGesamtbetrag: 119,00 EUR')['betrag'] == '119,00EUR'


def test_eigene_firma_und_mailadresse_als_absender_sind_kein_partner():
    rest = {'datum': '2026-02-14', 'betrag': '10,00EUR', 'nummer': 'R-1'}
    with pytest.raises(ValueError, match='Partner'):
        s.metadaten('Rechnung.pdf', {'absender': 'Sonnenfeld  Naturwaren <scan@sonnenfeld.example>', **rest},
                    eigene_firma='Sonnenfeld Naturwaren')
    with pytest.raises(ValueError, match='Partner'):
        s.metadaten('Rechnung.pdf', {'absender': '"rechnung@lieferant.example" <rechnung@lieferant.example>', **rest})
    assert s.metadaten('Rechnung.pdf', {'absender': 'Lieferwerk <post@lieferwerk.example>', **rest},
                       eigene_firma='Sonnenfeld Naturwaren')['partner'] == 'Lieferwerk'


def test_defektes_pdf_bleibt_zur_prüfung(tmp_path, cfg):
    anlegen(tmp_path, cfg, 'Rechnung.pdf', b'Kein lesbares PDF')
    assert s.sortieren(s.Lokal(tmp_path), cfg)[0]['status'].startswith('prüfen')


def test_große_endung_braucht_keinen_hash(tmp_path, cfg, meta):
    name = '2026-02-14_Musterbüro_42,37EUR_R-8.PDF'
    anlegen(tmp_path, cfg, name, b'Erfundener Beleg', meta)
    plan = s.sortieren(s.Lokal(tmp_path, True), cfg, True)
    assert plan[0]['ziel'] == 'Monatsablage/2026-02/' + name[:-4] + '.pdf'


@pytest.mark.parametrize('skript', [s, u])
def test_cli_prüfbedarf_ist_erfolg_und_wird_protokolliert(tmp_path, monkeypatch, capsys, skript):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    monkeypatch.setattr(skript, 'lade', lambda _: {})
    monkeypatch.setattr(skript, 'einstellungen', lambda _: {'datev_upload_adresse': 'vorhanden'})
    monkeypatch.setattr(skript, 'ablage_aus_profil', lambda *args: object())
    monkeypatch.setattr(skript, 'sortieren' if skript is s else 'upload',
                        lambda *args, **kw: [{'datei': 'offen.pdf', 'status': 'prüfen: Angaben fehlen'}])
    pfad = tmp_path / 'belegeingang/prüfen.json'
    for ausführen in (False, True):
        monkeypatch.setattr(sys, 'argv', ['skript'] + (['--ausführen'] if ausführen else []) +
                            (['--ab', '2026-02'] if skript is u else []))
        assert skript.main() == 0
        assert 'Hinweis:' in capsys.readouterr().err
        assert pfad.exists() is ausführen
    assert json.loads(pfad.read_text())[0]['datei'] == 'offen.pdf'


def test_prüfliste_bewahrt_anderen_bereich_und_entfernt_erledigte(tmp_path, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    plan = [{'datei': 'offen.pdf', 'status': 'prüfen: unklar'}]
    s.prüfliste(plan, 'sortieren', True)
    s.prüfliste(plan, 'datev', True)
    s.prüfliste([], 'sortieren', True)
    assert json.loads((tmp_path / 'belegeingang/prüfen.json').read_text()) == [dict(plan[0], bereich='datev')]


@pytest.mark.parametrize('skript', [s, u])
def test_cli_zugriffsfehler_ist_exit_eins(monkeypatch, skript):
    def fehler(*args):
        raise OSError('Erfundener Zugriffsfehler')
    monkeypatch.setattr(skript, 'lade', fehler)
    monkeypatch.setattr(sys, 'argv', ['skript'])
    assert skript.main() == 1


def test_upload_erster_lauf_braucht_grenze(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'gesendet.json'
    with pytest.raises(u.Versandkonfiguration, match='--ab JJJJ-MM'):
        u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Versand ohne Grenze'))
    assert not status.exists()


def test_upload_grenze_bleibt_auch_ohne_argument(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    alt = tmp_path / 'Monatsablage/2026-01'
    alt.mkdir()
    (alt / 'alt.pdf').write_bytes(b'Erfundener Altbestand')
    status = tmp_path / 'gesendet.json'
    gesendet = []
    u.upload(ablage, cfg, True, status, lambda b, *args: gesendet.append(b.name), ab='2026-02')
    assert json.loads(status.read_text())['ab_monat'] == '2026-02'
    for ab in (None, '2026-01'):
        plan = u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Altbestand versendet'), ab=ab)
        assert all(p['datei'] != 'alt.pdf' for p in plan)
    assert gesendet == ['muster.pdf']


def test_upload_leerer_bestand_speichert_grenze(tmp_path, cfg):
    cfg['datev_upload_adresse'] = 'muster' + '@uploadmail.datev.de'
    status = tmp_path / 'gesendet.json'
    assert u.upload(s.Lokal(tmp_path), cfg, True, status, ab='2026-02') == []
    assert json.loads(status.read_text())['ab_monat'] == '2026-02'


def test_upload_alter_status_wird_nicht_als_neuer_bestand_versendet(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'gesendet.json'
    status.write_text(json.dumps({'version': 1, 'belege': {'alte-kennung': 'gesendet'}}))
    with pytest.raises(u.Versandkonfiguration, match='adressabhängigen'):
        u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Neuversand'), ab='2026-02')
    assert json.loads(status.read_text())['version'] == 1


class SchreibDriveAttrappe:
    def __init__(self, inhalt):
        self.inhalt = inhalt
        self.dateien = {
            'eingang': {'id': 'eingang', 'name': 'Eingang', 'parents': ['wurzel'],
                        'mimeType': 'application/vnd.google-apps.folder'},
            'beleg': {'id': 'beleg', 'name': 'Rechnung_123.pdf', 'parents': ['eingang'],
                      'mimeType': 'application/pdf', 'description': json.dumps({
                          'belegeingang': {'absender': 'Beispielwerk <post@example.test>'}})},
        }
        self.änderungen = []
        self.ordneranlagen = []

    def files(self):
        return self

    def list(self, **kw):
        parent = kw['q'].split("'")[1]
        return Antwort({'files': [dict(f) for f in self.dateien.values() if parent in f['parents']]})

    def get_media(self, **kw):
        assert kw['fileId'] == 'beleg'
        return Antwort(self.inhalt)

    def create(self, **kw):
        self.ordneranlagen.append(kw)
        kennung = f'ordner-{len(self.ordneranlagen)}'
        self.dateien[kennung] = dict(kw['body'], id=kennung)
        return Antwort({'id': kennung})

    def update(self, **kw):
        self.änderungen.append(kw)
        f = self.dateien[kw['fileId']]
        f.update(kw['body'])
        if 'addParents' in kw:
            assert kw['removeParents'] in f['parents']
            f['parents'].remove(kw['removeParents'])
            f['parents'].append(kw['addParents'])
        return Antwort(dict(f))


def test_drive_sortiert_pdf_mit_beschreibung_und_legt_monatsordner_an(cfg):
    dienst = SchreibDriveAttrappe(mini_pdf('Fantasiewerk GmbH\nInvoice date: 14 Feb 2026\n'
                                          'Invoice number: 123\nTotal: 1,234.56 EUR'))
    probe = s.Drive('wurzel', dienst=dienst)
    plan = s.sortieren(probe, cfg)
    assert plan[0]['ziel'] == 'Monatsablage/2026-02/2026-02-14_Beispielwerk_1234,56EUR_123.pdf'
    assert dienst.änderungen == dienst.ordneranlagen == []
    drive = s.Drive('wurzel', True, dienst)
    assert s.sortieren(drive, cfg, True) == plan
    assert [a['body']['name'] for a in dienst.ordneranlagen] == ['Monatsablage', '2026-02']
    assert dienst.ordneranlagen[1]['body']['parents'] == ['ordner-1']
    assert dienst.änderungen == [
        {'fileId': 'beleg', 'body': {'name': '2026-02-14_Beispielwerk_1234,56EUR_123.pdf'},
         'supportsAllDrives': True},
        {'fileId': 'beleg', 'body': {}, 'addParents': 'ordner-2', 'removeParents': 'eingang',
         'supportsAllDrives': True},
    ]
    assert s.sortieren(drive, cfg, True) == []


def test_unklarer_versand_bleibt_auch_nach_adresswechsel_gesperrt(tmp_path, cfg):
    ablage = upload_beleg(tmp_path, cfg)
    status = tmp_path / 'gesendet.json'
    def ausfall(*args):
        raise OSError('Erfundener Ausfall')
    with pytest.raises(OSError):
        u.upload(ablage, cfg, True, status, ausfall, ab='2026-02')
    cfg['datev_upload_adresse'] = 'anderes-ziel' + '@uploadmail.datev.de'
    plan = u.upload(ablage, cfg, True, status, lambda *args: pytest.fail('Erneuter Versand'))
    assert 'DATEV-Adresse geändert' in plan[0]['status']
    assert plan[1]['status'].startswith('prüfen')


def test_cli_schreibfehler_der_prüfliste_ist_exit_eins(tmp_path, cfg, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    monkeypatch.setattr(s, 'lade', lambda _: {})
    monkeypatch.setattr(s, 'einstellungen', lambda _: cfg)
    monkeypatch.setattr(s, 'ablage_aus_profil', lambda *args: s.Lokal(tmp_path))
    def ausfall(*args):
        raise OSError('Erfundener Schreibfehler')
    monkeypatch.setattr(s.os, 'replace', ausfall)
    monkeypatch.setattr(sys, 'argv', ['sortieren', '--ausführen'])
    assert s.main() == 1


def test_vollständige_metadaten_brauchen_keinen_pdf_leser(meta, monkeypatch):
    monkeypatch.setattr(s, 'pdf_metadaten', lambda _: pytest.fail('Unnötiger PDF-Zugriff'))
    assert s.metadaten('Rechnung.pdf', meta, inhalt=b'Erfundener Beleg') == meta


def test_gutschrift_betrag_und_eurozeichen():
    assert s.erkenne('Gesamt: -1.234,56 €')['betrag'] == '-1234,56EUR'


def test_cli_fehlende_startgrenze_wird_vor_drive_zugriff_gemeldet(tmp_path, cfg, monkeypatch, capsys):
    cfg['datev_upload_adresse'] = 'muster' + '@uploadmail.datev.de'
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    monkeypatch.setattr(u, 'lade', lambda _: {})
    monkeypatch.setattr(u, 'einstellungen', lambda _: cfg)
    monkeypatch.setattr(u, 'ablage_aus_profil', lambda *args: pytest.fail('Zugriff ohne Startmonat'))
    monkeypatch.setattr(sys, 'argv', ['datev_upload', '--ausführen'])
    assert u.main() == 1
    assert '--ab JJJJ-MM' in capsys.readouterr().err
