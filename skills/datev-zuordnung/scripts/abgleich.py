#!/usr/bin/env python3
"""Strenger lokaler CSV-Abgleich. Führt keinerlei DATEV-Aufrufe aus."""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.profil import daten_pfad, lade, profil_pfad, prüfe

BANK = ('id', 'datum', 'betrag', 'währung', 'partner', 'verwendungszweck', 'beleg_id', 'geprüft')
BELEG = ('id', 'datum', 'betrag', 'währung', 'partner', 'rechnungsnummer', 'richtung',
         'umsatz_id', 'bezahlt', 'verbucht', 'inhalt_geprüft')
AUSGABE = ('umsatz_id', 'beleg_id', 'status', 'grund')


def normal(text):
    return ' '.join(text.casefold().split())


def betrag(text):
    """Keine Rundung, keine Tausendertrennzeichen, genau Cent oder ganze Einheiten."""
    if not re.fullmatch(r'-?\d+(?:[.,]\d{1,2})?', text):
        raise ValueError('Betrag muss eine endliche Dezimalzahl mit höchstens zwei Nachkommastellen sein')
    return Decimal(text.replace(',', '.'))


def datum(text):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        raise ValueError('Datum muss JJJJ-MM-TT sein')
    return date.fromisoformat(text)


def csv_lesen(pfad, felder):
    with Path(pfad).open(encoding='utf-8-sig', newline='') as datei:
        leser = csv.DictReader(datei, delimiter=';')
        if leser.fieldnames is None or len(set(leser.fieldnames)) != len(leser.fieldnames):
            raise ValueError('CSV-Kopf fehlt oder enthält doppelte Spalten')
        if not set(felder) <= set(leser.fieldnames):
            raise ValueError('CSV-Pflichtspalten fehlen: ' + ', '.join(sorted(set(felder) - set(leser.fieldnames))))
        zeilen = []
        for zeile in leser:
            if None in zeile or any(v is None for v in zeile.values()):
                raise ValueError('CSV-Zeile hat eine falsche Spaltenzahl')
            zeilen.append({k: v.strip() for k, v in zeile.items()})
        return zeilen


def validiere(zeilen, art):
    gültig, fehler, nicht_abgleichbar = [], [], []
    ids = Counter(z.get('id', '') for z in zeilen)
    for nr, z in enumerate(zeilen, 2):
        try:
            if not z.get('id') or ids[z['id']] != 1:
                raise ValueError('ID fehlt oder ist doppelt')
            datum(z['datum'])
            wert = betrag(z['betrag'])
            if wert == 0:
                raise ValueError('Nullbetrag: Sonderfall prüfen')
            if not re.fullmatch('[A-Z]{3}', z['währung']):
                raise ValueError('Währung fehlt oder ist ungültig')
            if not z['partner'].strip():
                raise ValueError('Geschäftspartner fehlt')
            schalter = ('geprüft',) if art == 'bank' else ('bezahlt', 'verbucht', 'inhalt_geprüft')
            if any(z[k] not in ('ja', 'nein') for k in schalter):
                raise ValueError('Status muss ja oder nein sein')
            if art == 'beleg' and z['richtung'] not in ('eingang', 'ausgang'):
                raise ValueError('Zahlungsrichtung fehlt oder ist ungültig')
            if art == 'beleg' and (not z['rechnungsnummer'].strip() or wert < 0):
                nicht_abgleichbar.append(dict(umsatz_id='', beleg_id=z['id'], status='NICHT_ABGLEICHBAR',
                                             grund=f'{art}, Zeile {nr}: Rechnungsnummer fehlt oder negativer Belegbetrag; manuell prüfen'))
                if wert < 0:
                    continue
            gültig.append(z)
        except (ValueError, KeyError) as exc:
            fehler.append(dict(umsatz_id=z.get('id', '') if art == 'bank' else '',
                               beleg_id=z.get('id', '') if art == 'beleg' else '',
                               status='FEHLER', grund=f'{art}, Zeile {nr}: {exc}'))
    return gültig, fehler, nicht_abgleichbar


def verletzungen(u, b, bestehend=False):
    gründe = []
    if abs(betrag(u['betrag'])) != betrag(b['betrag']):
        gründe.append('Bruttobetrag abweichend')
    if u['währung'] != b['währung']:
        gründe.append('Währung abweichend')
    if not bestehend and abs((datum(u['datum']) - datum(b['datum'])).days) > 3:
        gründe.append('Datum außerhalb ±3 Tage')
    if not bestehend and not b['rechnungsnummer'].strip():
        gründe.append('Rechnungsnummer fehlt')
    nummer = re.escape(b['rechnungsnummer'])
    if not bestehend and not re.search(r'(?<![\w/-])' + nummer + r'(?![\w/-])', u['verwendungszweck'], re.I):
        gründe.append('Rechnungsnummer nicht vollständig im Verwendungszweck')
    if not bestehend and normal(u['partner']) != normal(b['partner']):
        gründe.append('Geschäftspartner abweichend')
    if ('eingang' if betrag(u['betrag']) > 0 else 'ausgang') != b['richtung']:
        gründe.append('Zahlungsrichtung abweichend')
    return gründe


def sonderregeln(profil):
    regeln = profil.get('module', {}).get('datev-zuordnung', {}).get('sonderfälle', [])
    for regel in regeln:
        if ('verwendungszweck' in regel) == ('verwendungszweck_muster' in regel):
            raise ValueError('Genau Verwendungszweck oder Verwendungszweckmuster angeben')
        if 'verwendungszweck_muster' in regel:
            muster = regel['verwendungszweck_muster']
            if not isinstance(muster, str) or not muster.startswith('^') or not muster.endswith('$'):
                raise ValueError('Verwendungszweckmuster muss mit ^ beginnen und mit $ enden')
            try:
                re.compile(muster)
            except re.error as exc:
                raise ValueError('Ungültiges Verwendungszweckmuster') from exc
    return regeln


def zweck_passt(regel, zweck):
    if 'verwendungszweck_muster' in regel:
        return re.fullmatch(regel['verwendungszweck_muster'], zweck) is not None
    return normal(regel['verwendungszweck']) == normal(zweck)


def abgleichen(umsätze, belege, profil, fortschritt=None):
    profilregeln = sonderregeln(profil)
    bank, fehler_bank, _ = validiere(umsätze, 'bank')
    dokumente, fehler_belege, nicht_abgleichbar = validiere(belege, 'beleg')
    ergebnis = {'sichere_buchungen': [], 'unsichere_faelle': [],
                'fehler': fehler_bank + fehler_belege + nicht_abgleichbar}
    # Bestehende Verknüpfungen nur auf Betrag, Währung und Richtung prüfen.
    kandidaten = {u['id']: [b for b in dokumente
                           if (not u['beleg_id'] or b['id'] == u['beleg_id'])
                           and not verletzungen(u, b, bestehend=bool(u['beleg_id']))] for u in bank}
    nutzung = Counter(b['id'] for liste in kandidaten.values() for b in liste)
    rückverweise = Counter(b.get('umsatz_id') for b in belege if b.get('umsatz_id'))
    # Auch schon verknüpfte oder ungültige Zeilen reservieren ihren Beleg.
    reserviert = {}
    for u in umsätze:
        if u.get('beleg_id'):
            reserviert.setdefault(u['beleg_id'], set()).add(u.get('id'))
    for i, u in enumerate(bank, 1):
        treffer = kandidaten[u['id']]
        zeile = dict(umsatz_id=u['id'], beleg_id='', status='PRÜFEN', grund='')
        ziel = 'unsichere_faelle'
        regeln = [r for r in profilregeln
                  if normal(r['partner']) == normal(u['partner'])
                  and zweck_passt(r, u['verwendungszweck'])
                  and r['währung'] == u['währung']
                  and r['richtung'] == ('eingang' if betrag(u['betrag']) > 0 else 'ausgang')]
        if fehler_belege:
            zeile['grund'] = 'Belegexport enthält Fehler; erst vollständig berichtigen'
        elif len(treffer) == 1:
            b = treffer[0]
            zeile['beleg_id'] = b['id']
            konflikt = (nutzung[b['id']] != 1 or reserviert.get(b['id'], set()) - {u['id']}
                        or rückverweise[u['id']] > 1
                        or b['umsatz_id'] not in ('', u['id'])
                        or u['beleg_id'] not in ('', b['id'])
                        or bool(u['beleg_id']) != bool(b['umsatz_id'])
                        or (b['bezahlt'] == 'ja' and b['umsatz_id'] != u['id'])
                        or (b['verbucht'] == 'ja' and b['umsatz_id'] != u['id']))
            if konflikt:
                zeile['grund'] = 'Mehrfachverwendung, bestehende Zuordnung oder Belegstatus widersprüchlich'
            else:
                ziel = 'sichere_buchungen'
                vorhanden = u['beleg_id'] == b['id'] and b['umsatz_id'] == u['id']
                zeile.update(status='BEREITS_ZUGEORDNET' if vorhanden else 'ZUORDNEN',
                             grund='Alle Regeln erfüllt; Dokument vor Ausführung prüfen')
        elif len(treffer) > 1:
            zeile['grund'] = 'Mehrere passende Belege: ' + ', '.join(b['id'] for b in treffer)
        elif u['beleg_id']:
            ziel = 'fehler'
            zeile.update(status='FEHLER', beleg_id=u['beleg_id'], grund='Bestehende Zuordnung erfüllt die Regeln nicht')
        elif len(regeln) == 1:
            regel = regeln[0]
            ziel = 'sichere_buchungen'
            zeile.update(status='SONDERFALL', grund=regel['art'] + ': ' + regel['nachweis'])
        elif len(regeln) > 1:
            zeile['grund'] = 'Mehrere Profilregeln passen; Regelwerk klären'
        else:
            hinweise = [b for b in dokumente if b['rechnungsnummer'].strip()
                        and (normal(b['partner']) == normal(u['partner'])
                             or b['rechnungsnummer'].casefold() in u['verwendungszweck'].casefold())]
            if hinweise:
                zeile['grund'] = ' | '.join(b['id'] + ': ' + ', '.join(verletzungen(u, b)) for b in hinweise)
                if min(len(verletzungen(u, b)) for b in hinweise) > 1:
                    ziel = 'fehler'
                    zeile['status'] = 'FEHLER'
            else:
                ziel = 'fehler'
                zeile.update(status='KEIN_TREFFER', grund='Kein belegbarer Treffer im Export; Beschaffung prüfen')
        ergebnis[ziel].append(zeile)
        if fortschritt:
            fortschritt(i, len(bank))
    bestätigt = {z['beleg_id'] for z in ergebnis['sichere_buchungen']
                 if z['status'] == 'BEREITS_ZUGEORDNET'}
    ergebnis['fehler'] = [z for z in ergebnis['fehler']
                          if z['status'] != 'NICHT_ABGLEICHBAR' or z['beleg_id'] not in bestätigt]
    return ergebnis


def veralten(pfad):
    """Vorigen Lauf umbenennen, ohne frühere Sicherungen zu überschreiben."""
    if not pfad.exists():
        return
    ziel = pfad.with_suffix('.veraltet' + pfad.suffix)
    nummer = 0
    while ziel.exists() or ziel.is_symlink():
        nummer += 1
        ziel = pfad.with_suffix(f'.{nummer}.veraltet' + pfad.suffix)
    pfad.rename(ziel)


def schreiben(ergebnis, ordner):
    ordner.mkdir(parents=True, exist_ok=True)
    for name, zeilen in ergebnis.items():
        with (ordner / (name + '.csv')).open('w', encoding='utf-8', newline='') as datei:
            writer = csv.DictWriter(datei, fieldnames=AUSGABE, delimiter=';')
            writer.writeheader()
            writer.writerows(zeilen)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profil_pfad())
    parser.add_argument('--umsätze', type=Path, required=True)
    parser.add_argument('--belege', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        ordner = daten_pfad('datev')
        ausgaben = [ordner / (name + '.csv')
                    for name in ('sichere_buchungen', 'unsichere_faelle', 'fehler')]
        eingaben = {args.profil.resolve(), args.umsätze.resolve(), args.belege.resolve()}
        if any(p.resolve() in eingaben for p in ausgaben):
            raise ValueError('Ausgabepfad würde eine Eingabedatei überschreiben')
        for pfad in ausgaben:
            veralten(pfad)
        profil = lade(args.profil)
        fehler, _ = prüfe(profil)
        if fehler:
            raise ValueError('Profil ungültig: ' + '; '.join(fehler))
        umsätze = csv_lesen(args.umsätze, BANK)
        belege = csv_lesen(args.belege, BELEG)
        ergebnis = abgleichen(umsätze, belege, profil,
                             lambda i, n: print(f'Fortschritt {i}/{n}', file=sys.stderr))
        schreiben(ergebnis, ordner)
        print(json.dumps({k: len(v) for k, v in ergebnis.items()}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
