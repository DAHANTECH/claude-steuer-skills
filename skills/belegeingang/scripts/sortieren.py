#!/usr/bin/env python3
"""Belege planen und nur mit --ausführen umbenennen und nach Monat verschieben."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from email.utils import parseaddr
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from typing import Protocol

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from profil import lade, profil_pfad, daten_pfad  # noqa: E402
import jsonschema

MODUL = Path(__file__).resolve().parents[1]
ENDUNGEN = {'.pdf', '.tif', '.tiff', '.txt'}


def erkenne(text):
    """Nur eindeutige, beschriftete Belegdaten; keine Schätzung von Datum oder Währung."""
    zeilen = [z.strip() for z in text.splitlines() if z.strip()]
    kandidaten = {k: set() for k in ('datum', 'betrag', 'nummer')}
    monate = {m: i for i, m in enumerate(
        'jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}
    datum_muster = r'\b(?:\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}|\d{1,2} [A-Za-z]{3} \d{4})\b'
    zahl = r'-?(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:,\d{3})+\.\d{2}|\d+[.,]\d{2})'
    währung = r'(?:EUR|USD|GBP|CHF|€)'
    summen = []
    for zeile in zeilen:
        if re.search(r'\b(?:Rechnungsdatum|Belegdatum|Invoice date|Date of invoice)\b', zeile, re.I):
            for roh in re.findall(datum_muster, zeile):
                try:
                    if '.' in roh:
                        tag, monat, jahr = map(int, roh.split('.'))
                    elif ' ' in roh:
                        tag, monat, jahr = roh.split()
                        tag, monat, jahr = int(tag), monate[monat.lower()], int(jahr)
                    else:
                        jahr, monat, tag = map(int, roh.split('-'))
                    kandidaten['datum'].add(date(jahr, monat, tag).isoformat())
                except (ValueError, KeyError):
                    kandidaten['datum'].add(None)
        nummer = re.search(
            r'\b(?:(?:Rechnungsnummer|Rechnungs[- ]?Nr|Belegnummer|Invoice\s*(?:number|no))\b\.?|Invoice\s*#)'
            r'\s*[:#]?\s*(?=[A-Za-z0-9/._-]*\d)([A-Za-z0-9][A-Za-z0-9/._-]*)', zeile, re.I)
        if nummer:
            kandidaten['nummer'].add(nummer[1])
        # Netto-/Zwischensummen und Restzahlungen sind kein Bruttobetrag.
        if (re.search(r'\b(?:Gesamt(?:betrag|summe)?|Summe|Total|Grand total|Bruttobetrag|Rechnungsbetrag|Endbetrag)\b', zeile, re.I)
                and not re.search(r'netto|net\b|subtotal|sub.total|zwischen|rest|remaining', zeile, re.I)
                and (not re.search(r'mwst|ust\b|umsatzsteuer|steuer|vat|tax|excl|exkl|ohne|zzgl', zeile, re.I)
                     or re.search(r'inkl|incl|brutto', zeile, re.I))):
            summen.append(zeile)
    for zeile in summen:
        # Leerzeichen als Tausendertrennung (DIN 5008, auch geschützt oder schmal) vorher entfernen.
        zeile = re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d{3}(?:[ \u00a0\u202f]\d{3})*[.,]\d{2}\b)', '', zeile)
        treffer = list(re.finditer(
            rf'(?<![\w.,])(?:(?P<vor>{währung})\s*(?P<a>{zahl})|'
            rf'(?P<b>{zahl})\s*(?P<nach>{währung}))(?![\w.,])', zeile, re.I))
        # Tabellenköpfe wie „Pos Menge Preis Gesamt“ ohne Zahl sind keine Summenzeile.
        if not treffer and re.search(zahl, zeile):
            kandidaten['betrag'].add(None)
        for m in treffer:
            roh = m['a'] or m['b']
            ganz, cent = roh[:-3], roh[-2:]
            code = (m['vor'] or m['nach']).upper().replace('€', 'EUR')
            kandidaten['betrag'].add(re.sub(r'[.,]', '', ganz) + ',' + cent + code)
    werte = {k: next(iter(v)) for k, v in kandidaten.items() if len(v) == 1 and None not in v}
    # Nur der erste Kopf vor einem Empfängerblock; Überschriften sind kein Partner.
    for zeile in zeilen[:5]:
        if re.search(r'\b(?:bill(?:ed)? to|invoice to|ship to|rechnung an|rechnungsempfänger|kunde|customer)\b', zeile, re.I):
            break
        if re.fullmatch(r'(?:tax )?(?:invoice|rechnung|gutschrift)', zeile, re.I):
            continue
        if re.fullmatch(r'[^\d:<>@]{3,80}', zeile) and re.search(r'[^\W\d_]', zeile):
            werte['partner'] = zeile
        break
    return werte


def pdf_metadaten(inhalt):
    """Unlesbare oder verschlüsselte PDFs bleiben zur Prüfung im Eingang."""
    from pypdf import PdfReader
    try:
        pdf = PdfReader(BytesIO(inhalt))
        return erkenne('\n'.join(seite.extract_text() or '' for seite in pdf.pages))
    except Exception:
        return {}


def einstellungen(profil):
    cfg = profil['module']['belegeingang']
    schema = json.loads((MODUL / 'profil.schema.json').read_text(encoding='utf-8'))
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(cfg)
    if cfg['eingang'].casefold() == cfg['monatsablage'].casefold():
        raise ValueError('Eingang und Monatsablage müssen verschieden sein.')
    if any(cfg['benennung'].count('{' + f + '}') != 1 for f in ('datum', 'partner', 'betrag', 'nummer')):
        raise ValueError('Jedes Benennungsfeld muss genau einmal vorkommen.')
    return cfg


def bereinige(wert):
    """Umlaute erhalten, Pfadzeichen und Steuerzeichen entfernen."""
    return re.sub(r'[^\w.,-]+', '-', str(wert), flags=re.UNICODE).strip('.-_')[:40]


def ausgeschlossen(meta, cfg):
    domain = parseaddr(meta.get('absender', ''))[1].lower().rsplit('@', 1)[-1]
    gmail = cfg['gmail']
    return (any(domain == d.lower() or domain.endswith('.' + d.lower())
                for d in gmail['ausgeschlossene_domains'])
            or any(m.casefold() in meta.get('betreff', '').casefold()
                   for m in gmail['ausgeschlossene_betreff_muster']))


def metadaten(name, meta, schema='{datum}_{partner}_{betrag}_{nummer}', inhalt=None, eigene_firma=''):
    """Nur belegte Felder: JSON-Metadaten oder festes Eingangsformat, niemals Maildatum."""
    m = re.fullmatch(r'(\d{4}-\d{2}-\d{2})_([^_]+)_(-?\d+[.,]\d{2}[A-Z]{3})_([^_]+)',
                     Path(name).stem)
    werte = dict(zip(('datum', 'partner', 'betrag', 'nummer'), m.groups())) if m else {}
    if not werte:
        muster = re.escape(schema)
        for feld, regex in {'datum': r'\d{4}-\d{2}-\d{2}', 'partner': r'.+?',
                            'betrag': r'-?\d+[.,]\d{2}[A-Z]{3}', 'nummer': r'.+?'}.items():
            muster = muster.replace(re.escape('{' + feld + '}'), f'(?P<{feld}>{regex})')
        treffer = re.fullmatch(muster + r'(?:_[0-9a-f]{64})?', Path(name).stem)
        if treffer:
            werte = treffer.groupdict()
    werte.update(meta)

    def eigene(wert):
        return ' '.join(wert.casefold().split()) == ' '.join(eigene_firma.casefold().split())

    if not werte.get('partner'):
        absender, adresse = parseaddr(meta.get('absender', ''))
        # Weitergeleitete Belege vom eigenen Konto und bloße Mail-Adressen ergeben keinen Partner.
        if absender and '@' in adresse and '@' not in absender and not eigene(absender):
            werte['partner'] = absender
    if inhalt is not None and Path(name).suffix.lower() == '.pdf' and any(
            not werte.get(k) for k in ('datum', 'betrag', 'nummer', 'partner')):
        for k, v in pdf_metadaten(inhalt).items():
            # Der eigene Firmenkopf kann zum Empfänger gehören; keinen Partner raten.
            if k == 'partner' and eigene(v):
                continue
            if not werte.get(k):
                werte[k] = v
    datum = date.fromisoformat(str(werte.get('datum', '')))
    if not re.fullmatch(r'-?\d+[.,]\d{2}[A-Z]{3}', str(werte.get('betrag', ''))):
        raise ValueError('Belegbetrag mit Währung fehlt oder ist ungültig.')
    for feld in ('partner', 'nummer'):
        if not isinstance(werte.get(feld), str) or not bereinige(werte[feld]):
            raise ValueError('Partner oder Belegnummer fehlt.')
    return {**werte, 'datum': datum.isoformat(), 'betrag': werte['betrag'].replace('.', ',')}


def dateiname(meta, schema, endung):
    werte = {k: bereinige(meta[k]) for k in ('datum', 'partner', 'nummer')}
    werte['betrag'] = meta['betrag']
    return schema.format(**werte) + endung.lower()


@dataclass
class Beleg:
    kennung: str
    name: str
    ordner: str
    inhalt: bytes
    meta: dict

    @property
    def hash(self):
        return hashlib.sha256(self.inhalt).hexdigest()


class Ablage(Protocol):
    def liste(self, ordner: str, rekursiv: bool = False) -> list[Beleg]: ...
    def umbenenne(self, beleg: Beleg, name: str) -> None: ...
    def verschiebe(self, beleg: Beleg, ordner: str) -> None: ...


class Lokal:
    def __init__(self, wurzel, ausführen=False):
        self.wurzel = Path(wurzel).resolve()
        self.ausführen = ausführen

    def pfad(self, relativ):
        p = self.wurzel / relativ
        if p.is_symlink() or not p.resolve().is_relative_to(self.wurzel):
            raise ValueError('Pfad verlässt die Ablage oder ist ein Symlink.')
        # Auch Verzeichnissymlinks innerhalb der Ablage ablehnen.
        if any(x.is_symlink() for x in [p, *p.parents] if x != self.wurzel.parent):
            raise ValueError('Symlinks sind in der Ablage nicht erlaubt.')
        return p

    def liste(self, ordner, rekursiv=False):
        basis = self.pfad(ordner)
        if not basis.exists():
            return []
        manifest = self.pfad('metadaten.json')
        meta = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
        result = []
        for p in sorted(basis.rglob('*') if rekursiv else basis.iterdir()):
            self.pfad(p.relative_to(self.wurzel))
            if p.is_file() and p.suffix.lower() in ENDUNGEN:
                inhalt = p.read_bytes()
                h = hashlib.sha256(inhalt).hexdigest()
                result.append(Beleg(str(p.relative_to(self.wurzel)), p.name,
                                    str(p.parent.relative_to(self.wurzel)), inhalt, meta.get(h, {})))
        return result

    def _verschieben(self, beleg, ordner, name):
        if not self.ausführen:
            raise PermissionError('Ablage ist schreibgeschützt: --ausführen fehlt.')
        quelle = self.pfad(beleg.kennung)
        ziel = self.pfad(Path(ordner) / name)
        if quelle == ziel:
            return
        if (str(quelle).casefold() == str(ziel).casefold() and ziel.exists()
                and quelle.samefile(ziel)):
            if hashlib.sha256(quelle.read_bytes()).hexdigest() != beleg.hash:
                raise RuntimeError('Beleg wurde seit der Planung verändert.')
            # Auf Dateisystemen ohne Beachtung der Großschreibung ist dies dieselbe Datei.
            quelle.rename(ziel)
            beleg.kennung = str(ziel.relative_to(self.wurzel))
            beleg.name, beleg.ordner = name, ordner
            return
        if ziel.exists():
            raise FileExistsError('Ziel existiert bereits; nichts überschrieben.')
        if hashlib.sha256(quelle.read_bytes()).hexdigest() != beleg.hash:
            raise RuntimeError('Beleg wurde seit der Planung verändert.')
        ziel.parent.mkdir(parents=True, exist_ok=True)
        # Hardlink verhindert Überschreiben auch bei einem konkurrierenden Ziel.
        os.link(quelle, ziel)
        quelle.unlink()
        beleg.kennung = str(ziel.relative_to(self.wurzel))
        beleg.name, beleg.ordner = name, ordner

    def umbenenne(self, beleg, name):
        self._verschieben(beleg, beleg.ordner, name)

    def verschiebe(self, beleg, ordner):
        self._verschieben(beleg, ordner, beleg.name)


def drive_dienst(ausführen=False):
    """Optionale Bibliotheken erst beim Drive-Zugriff laden; Secrets nie ausgeben."""
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError('Drive benötigt google-api-python-client und google-auth.') from exc
    try:
        info = json.loads(os.environ['GOOGLE_SERVICE_ACCOUNT_JSON'])
        scope = 'https://www.googleapis.com/auth/drive' + ('' if ausführen else '.readonly')
        creds = Credentials.from_service_account_info(info, scopes=[scope])
        return build('drive', 'v3', credentials=creds, cache_discovery=False)
    except Exception:
        raise RuntimeError('Service-Account fehlt oder ist ungültig.') from None


class Drive:
    def __init__(self, wurzel_id, ausführen=False, dienst=None):
        if not wurzel_id:
            raise ValueError('DRIVE_WURZEL_ID fehlt.')
        self.wurzel = wurzel_id
        self.ausführen = ausführen
        self.dienst = dienst if dienst is not None else drive_dienst(ausführen)

    @staticmethod
    def zitat(wert):
        return wert.replace('\\', '\\\\').replace("'", "\\'")

    def kinder(self, parent):
        seite = None
        result = []
        while True:
            antwort = self.dienst.files().list(
                q=f"'{self.zitat(parent)}' in parents and trashed = false",
                fields='nextPageToken,files(id,name,mimeType,description,parents)',
                pageSize=1000, pageToken=seite, supportsAllDrives=True,
                includeItemsFromAllDrives=True).execute()
            result.extend(antwort.get('files', []))
            seite = antwort.get('nextPageToken')
            if not seite:
                return result

    def ordner(self, pfad, anlegen=False):
        parent = self.wurzel
        for teil in PurePosixPath(pfad).parts:
            if teil in ('.', '..', '/'):
                raise ValueError('Ungültiger Ordnerpfad.')
            treffer = [x for x in self.kinder(parent) if x['name'] == teil
                       and x['mimeType'] == 'application/vnd.google-apps.folder']
            if len(treffer) > 1:
                raise ValueError('Ordnername ist in Drive nicht eindeutig.')
            if treffer:
                parent = treffer[0]['id']
            elif anlegen:
                self.schreibbar()
                parent = self.dienst.files().create(body={
                    'name': teil, 'parents': [parent],
                    'mimeType': 'application/vnd.google-apps.folder'},
                    fields='id', supportsAllDrives=True).execute()['id']
            else:
                return None
        return parent

    def liste(self, ordner, rekursiv=False):
        parent = self.ordner(ordner)
        if parent is None:
            return []
        result = []
        for f in sorted(self.kinder(parent), key=lambda x: (x['name'], x['id'])):
            if f['mimeType'] == 'application/vnd.google-apps.folder':
                if rekursiv:
                    result.extend(self.liste(f"{ordner}/{f['name']}", True))
            elif Path(f['name']).suffix.lower() in ENDUNGEN:
                roh = self.dienst.files().get_media(fileId=f['id'], supportsAllDrives=True).execute()
                beschreibung = f.get('description', '')
                try:
                    meta = json.loads(beschreibung).get('belegeingang', {}) if beschreibung else {}
                except (ValueError, AttributeError):
                    meta = {}
                result.append(Beleg(f['id'], f['name'], ordner, roh, meta))
        return result

    def schreibbar(self):
        if not self.ausführen:
            raise PermissionError('Drive ist schreibgeschützt: --ausführen fehlt.')

    def frei(self, parent, beleg, name):
        if any(f['name'] == name and f['id'] != beleg.kennung for f in self.kinder(parent)):
            raise FileExistsError('Drive-Zielname ist bereits belegt.')

    def umbenenne(self, beleg, name):
        self.schreibbar()
        self.frei(self.ordner(beleg.ordner), beleg, name)
        self.dienst.files().update(fileId=beleg.kennung, body={'name': name},
                                   supportsAllDrives=True).execute()
        beleg.name = name

    def verschiebe(self, beleg, ordner):
        self.schreibbar()
        parent = self.ordner(ordner, anlegen=True)
        self.frei(parent, beleg, beleg.name)
        alt = self.ordner(beleg.ordner)
        self.dienst.files().update(fileId=beleg.kennung, addParents=parent,
                                   removeParents=alt, body={}, supportsAllDrives=True).execute()
        beleg.ordner = ordner


def ablage_aus_profil(cfg, ausführen=False):
    if cfg['ablage'] == 'drive':
        return Drive(os.environ.get('DRIVE_WURZEL_ID'), ausführen)
    return Lokal(daten_pfad('belegeingang'), ausführen)


@contextmanager
def sperre(pfad, aktiv):
    """Nur ein schreibender Prozess je Datenordner; alte Sperren manuell prüfen."""
    if not aktiv:
        yield
        return
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(pfad, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise RuntimeError('Laufsperre vorhanden. Lauf oder Abbruch zuerst prüfen.') from None
    try:
        os.close(fd)
        yield
    finally:
        pfad.unlink()


def sortieren(ablage: Ablage, cfg, ausführen=False, eigene_firma=''):
    eingang = ablage.liste(cfg['eingang'])
    bestand = ablage.liste(cfg['monatsablage'], True)
    gesehen = {b.hash for b in bestand}
    namen = {(b.ordner, b.name.casefold()) for b in bestand + eingang}
    plan = []
    for b in eingang:
        aktion = {'datei': b.name}
        if ausgeschlossen(b.meta, cfg) or any(
                m.casefold() in b.name.casefold() for m in cfg['gmail']['ausgeschlossene_anhang_muster']):
            aktion['status'] = 'ausgeschlossen'
        elif b.hash in gesehen:
            aktion['status'] = 'Dublette; bleibt im Eingang'
        else:
            try:
                meta = metadaten(b.name, b.meta, cfg['benennung'], b.inhalt, eigene_firma)
            except (ValueError, TypeError):
                aktion['status'] = 'prüfen: vollständige Belegmetadaten fehlen'
                plan.append(aktion)
                continue
            ordner = f"{cfg['monatsablage']}/{meta['datum'][:7]}"
            name = dateiname(meta, cfg['benennung'], Path(b.name).suffix)
            if ((ordner, name.casefold()) in namen or
                    (name.casefold() != b.name.casefold() and (cfg['eingang'], name.casefold()) in namen)):
                name = f'{Path(name).stem}_{b.hash}{Path(name).suffix}'
            if (ordner, name.casefold()) in namen:
                raise FileExistsError('Auch der Name mit Inhaltskennung ist bereits belegt.')
            aktion.update(status='sortieren', ziel=f'{ordner}/{name}')
            if ausführen:
                # Der neue Name lässt sich nach einem Abbruch wieder einlesen.
                ablage.umbenenne(b, name)
                ablage.verschiebe(b, ordner)
            gesehen.add(b.hash)
            namen.add((ordner, name.casefold()))
        plan.append(aktion)
    return plan


def argumente(beschreibung):
    parser = argparse.ArgumentParser(description=beschreibung)
    parser.add_argument('--profil', type=Path, default=profil_pfad())
    parser.add_argument('--ausführen', action='store_true')
    return parser


def prüfliste(plan, bereich, ausführen):
    """Prüfbedarf ist ein Hinweis; im Schreibbetrieb die private Liste aktualisieren."""
    offen = [dict(p, bereich=bereich) for p in plan if p['status'].startswith('prüfen')]
    if offen:
        print(f'Hinweis: {len(offen)} Beleg(e) benötigen Prüfung ({bereich}).', file=sys.stderr)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::warning::Belege im Eingang benötigen manuelle Prüfung.', file=sys.stderr)
    if ausführen:
        pfad = daten_pfad('belegeingang', 'prüfen.json')
        with sperre(pfad.with_suffix('.lock'), True):
            vorher = json.loads(pfad.read_text(encoding='utf-8')) if pfad.exists() else []
            liste = [p for p in vorher if p['bereich'] != bereich] + offen
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=pfad.parent,
                                             prefix='.prüfen-', delete=False) as f:
                json.dump(liste, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(f.name, pfad)


def main():
    args = argumente(__doc__).parse_args()
    try:
        profil = lade(args.profil)
        cfg = einstellungen(profil)
        with sperre(daten_pfad('belegeingang', 'sortieren.lock'), args.ausführen):
            plan = sortieren(ablage_aus_profil(cfg, args.ausführen), cfg, args.ausführen,
                             eigene_firma=profil.get('firma', {}).get('name', ''))
            prüfliste(plan, 'sortieren', args.ausführen)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    except Exception:
        print('Sortierung abgebrochen: Profil, Ablage und Laufsperre prüfen.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
