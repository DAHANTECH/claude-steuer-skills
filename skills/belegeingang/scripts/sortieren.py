#!/usr/bin/env python3
"""Belege planen und nur mit --ausführen umbenennen und nach Monat verschieben."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from email.utils import parseaddr
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Protocol

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from profil import lade, profil_pfad, daten_pfad  # noqa: E402
import jsonschema

MODUL = Path(__file__).resolve().parents[1]
ENDUNGEN = {'.pdf', '.tif', '.tiff', '.txt'}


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


def metadaten(name, meta, schema='{datum}_{partner}_{betrag}_{nummer}'):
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


def sortieren(ablage: Ablage, cfg, ausführen=False):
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
                meta = metadaten(b.name, b.meta, cfg['benennung'])
            except (ValueError, TypeError):
                aktion['status'] = 'prüfen: vollständige Belegmetadaten fehlen'
                plan.append(aktion)
                continue
            ordner = f"{cfg['monatsablage']}/{meta['datum'][:7]}"
            name = dateiname(meta, cfg['benennung'], Path(b.name).suffix)
            if ((ordner, name.casefold()) in namen or
                    (name != b.name and (cfg['eingang'], name.casefold()) in namen)):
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


def main():
    args = argumente(__doc__).parse_args()
    try:
        cfg = einstellungen(lade(args.profil))
        with sperre(daten_pfad('belegeingang', 'sortieren.lock'), args.ausführen):
            plan = sortieren(ablage_aus_profil(cfg, args.ausführen), cfg, args.ausführen)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 2 if any(p['status'].startswith('prüfen') for p in plan) else 0
    except Exception:
        print('Sortierung abgebrochen: Profil, Ablage und Laufsperre prüfen.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
