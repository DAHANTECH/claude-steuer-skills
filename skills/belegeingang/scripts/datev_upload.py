#!/usr/bin/env python3
"""Neue Monatsbelege per SMTP versenden; ohne --ausführen ausschließlich planen."""
from datetime import datetime, timezone
from email.message import EmailMessage
import json
import os
from pathlib import Path
import re
import smtplib
import ssl
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sortieren import (ablage_aus_profil, argumente, ausgeschlossen, daten_pfad,
                      einstellungen, lade, sperre, prüfliste)


class Versandkonfiguration(ValueError):
    """Verständliche, geheimnisfreie Hinweise zur sicheren Versandkonfiguration."""


def lade_status(pfad):
    if not pfad.exists():
        return {'version': 2, 'belege': {}}
    status = json.loads(pfad.read_text(encoding='utf-8'))
    if status.get('version') == 1:
        raise Versandkonfiguration('Alter Versandstatus mit adressabhängigen Kennungen: '
                                   'vor dem Versand anhand der bisherigen Versandbelege migrieren; '
                                   'gesendet.json nicht löschen oder zurücksetzen.')
    if (status.get('version') != 2 or not isinstance(status.get('belege'), dict)
            or any(v not in ('begonnen', 'gesendet') for v in status['belege'].values())):
        raise ValueError('Versandstatus ungültig; nicht zurücksetzen, zuerst prüfen.')
    if not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', str(status.get('ab_monat', ''))):
        raise Versandkonfiguration('Versandstatus ohne gültigen ab_monat: Status zuerst prüfen.')
    if not isinstance(status.get('adresse'), str) or not status['adresse']:
        raise Versandkonfiguration('Versandstatus ohne bisherige DATEV-Adresse: Status zuerst prüfen.')
    return status


def speichere_status(pfad, status):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=pfad.parent,
                                     prefix='.gesendet-', delete=False) as f:
        json.dump(status, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
        name = f.name
    os.replace(name, pfad)


def smtp_sender():
    """Nur bei Ausführung aufrufen. TLS-Zertifikate prüfen, kein Klartext-Fallback."""
    werte = {k: os.environ[k] for k in ('SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_ABSENDER')}
    if not re.fullmatch(r'[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+', werte['SMTP_ABSENDER']):
        raise ValueError('SMTP_ABSENDER muss genau eine Mail-Adresse sein.')
    port = int(werte['SMTP_PORT'])
    if port not in (465, 587):
        raise ValueError('SMTP_PORT muss 465 (TLS) oder 587 (STARTTLS) sein.')

    def senden(beleg, adresse, kennung):
        mail = EmailMessage()
        mail['From'] = werte['SMTP_ABSENDER']
        mail['To'] = adresse
        mail['Subject'] = 'Beleg zur Übernahme'
        mail['Message-ID'] = f'<{kennung}@{werte["SMTP_ABSENDER"].split("@", 1)[1]}>'
        mail['Date'] = datetime.now(timezone.utc)
        mail.set_content('Bitte den beigefügten Beleg übernehmen.')
        typ = ('application', 'pdf') if Path(beleg.name).suffix.lower() == '.pdf' else ('image', 'tiff')
        mail.add_attachment(beleg.inhalt, maintype=typ[0], subtype=typ[1], filename=beleg.name)
        context = ssl.create_default_context()
        if port == 465:
            verbindung = smtplib.SMTP_SSL(werte['SMTP_HOST'], port, timeout=60, context=context)
        else:
            verbindung = smtplib.SMTP(werte['SMTP_HOST'], port, timeout=60)
        with verbindung as smtp:
            if port == 587:
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
            smtp.login(werte['SMTP_USER'], werte['SMTP_PASSWORD'])
            abgelehnt = smtp.send_message(mail)
            if abgelehnt:
                raise RuntimeError('Empfänger wurde abgelehnt.')
    return senden


def upload(ablage, cfg, ausführen=False, status_pfad=None, sende=None, ab=None):
    if ab is not None and not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", ab):
        raise Versandkonfiguration("--ab muss ein Monat im Format JJJJ-MM sein.")
    adresse = cfg.get('datev_upload_adresse')
    if not adresse:
        return [{'status': 'DATEV-Upload nicht eingerichtet'}]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._+%-]*@uploadmail\.datev\.de', adresse):
        raise ValueError('Ungültige DATEV-Upload-Adresse.')
    pfad = Path(status_pfad) if status_pfad is not None else daten_pfad('belegeingang', 'gesendet.json')
    plan = []
    with sperre(pfad.with_suffix('.lock'), ausführen):
        status = lade_status(pfad)
        if ausführen and not pfad.exists() and ab is None:
            raise Versandkonfiguration('Erster Versand: --ausführen benötigt --ab JJJJ-MM. '
                                       'Damit bleibt der Altbestand vom Versand ausgeschlossen.')
        grenze = max(filter(None, (status.get('ab_monat'), ab)), default=None)
        if status.get('adresse') and status['adresse'] != adresse:
            plan.append({'status': 'Hinweis: DATEV-Adresse geändert. Bereits gesendete Belege '
                         'werden nicht erneut versendet; unklare Versände bleiben gesperrt.'})
        if ausführen:
            status.setdefault('ab_monat', ab)
            status['adresse'] = adresse
            # Grenze auch bei leerem Bestand und vor dem ersten Netzwerkzugriff sichern.
            speichere_status(pfad, status)
        gesehen = set()
        for b in ablage.liste(cfg['monatsablage'], True):
            if Path(b.name).suffix.lower() not in {'.pdf', '.tif', '.tiff'}:
                continue
            # Nur echte Monatsordner, keine beliebigen Dateien im Ablagestamm.
            if not re.fullmatch(re.escape(cfg['monatsablage']) + r'/\d{4}-(0[1-9]|1[0-2])', b.ordner):
                continue
            if grenze is not None and b.ordner.rsplit('/', 1)[1] < grenze:
                continue
            if ausgeschlossen(b.meta, cfg) or any(
                    m.casefold() in b.name.casefold() for m in cfg['gmail']['ausgeschlossene_anhang_muster']):
                continue
            kennung = b.hash
            if kennung in gesehen:
                continue
            gesehen.add(kennung)
            alt = status['belege'].get(kennung)
            if alt:
                plan.append({'datei': b.name, 'status': 'schon gesendet' if alt == 'gesendet' else
                             'prüfen: Versand zuvor begonnen, Ergebnis unklar'})
                continue
            plan.append({'datei': b.name, 'status': 'senden' if ausführen else 'Probelauf'})
            if ausführen:
                if sende is None:
                    sende = smtp_sender()
                # Vor dem Netzwerkzugriff festhalten. Unklarer Ausgang wird nie blind wiederholt.
                status['belege'][kennung] = 'begonnen'
                speichere_status(pfad, status)
                sende(b, adresse, kennung)
                status['belege'][kennung] = 'gesendet'
                speichere_status(pfad, status)
    return plan


def main():
    parser = argumente(__doc__)
    parser.add_argument("--ab", metavar="JJJJ-MM", help="Erster Versandmonat (dauerhafte Untergrenze).")
    args = parser.parse_args()
    try:
        cfg = einstellungen(lade(args.profil))
        if (cfg.get('datev_upload_adresse') and args.ausführen and args.ab is None
                and not daten_pfad('belegeingang', 'gesendet.json').exists()):
            raise Versandkonfiguration('Erster Versand: --ausführen benötigt --ab JJJJ-MM. '
                                       'Damit bleibt der Altbestand vom Versand ausgeschlossen.')
        # DATEV liest Drive immer nur; Ausführungsrecht gilt allein für SMTP und Status.
        plan = upload(ablage_aus_profil(cfg) if cfg.get('datev_upload_adresse') else None,
                      cfg, args.ausführen, ab=args.ab)
        prüfliste(plan, 'datev', args.ausführen)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    except Versandkonfiguration as exc:
        print(f'Upload abgebrochen: {exc}', file=sys.stderr)
        return 1
    except Exception:
        print('Upload abgebrochen: Konfiguration, Zugriff und Versandstatus prüfen. '
              'Ein begonnener Versand wird nicht automatisch wiederholt.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
