#!/usr/bin/env python3
"""Sonstige Nachricht lokal vorbereiten. Kein Versand, keine Portalverbindung."""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug


def vorbereiten(text, p, anlagen, antwort_erwartet, wiedervorlage=None):
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Profil ungültig: ' + '; '.join(fehler))
    firma = p['firma']
    if firma['sitzland'] != 'DE':
        raise ValueError('Dieses Modul unterstützt deutsche Finanzamtsnachrichten')
    for feld in ('name', 'steuernummer', 'finanzamt'):
        if not isinstance(firma.get(feld), str) or not firma[feld].strip():
            raise ValueError(f'firma.{feld} fehlt')
    if any(not str(w).strip() for w in firma['anschrift'].values()):
        raise ValueError('Absenderanschrift unvollständig')
    betreff, trenner, inhalt = text.replace('\r\n', '\n').partition('\n\n')
    if not trenner or not betreff.strip() or '\n' in betreff or not inhalt.strip():
        raise ValueError('Textdatei: Betreff, Leerzeile, Nachrichtentext erforderlich')
    if len(inhalt) > 15000:
        raise ValueError('Nachrichtentext überschreitet 15.000 Zeichen')
    if antwort_erwartet:
        if not wiedervorlage:
            raise ValueError('Bei erwarteter Antwort ist ein Wiedervorlagedatum erforderlich')
        date.fromisoformat(wiedervorlage)
    elif wiedervorlage:
        raise ValueError('Wiedervorlage ohne erwartete Antwort: Eingaben klären')
    for pfad in anlagen:
        pfad = Path(pfad)
        if pfad.suffix.lower() not in ('.pdf', '.xml') or not pfad.is_file() or not 0 < pfad.stat().st_size <= 10_000_000:
            raise ValueError('Anlage fehlt, ist leer, zu groß oder kein PDF/XML')
    return {'status': 'ENTWURF, NICHT ÜBERMITTELT', 'betreff': betreff, 'text': inhalt,
            'absender': {'firma': firma['name'], 'anschrift': firma['anschrift'],
                         **({'vorname': p['person']['vorname'], 'nachname': p['person']['nachname']}
                            if firma['rechtsform'] in ('einzelunternehmen', 'freiberufler') else {})},
            'steuernummer': firma['steuernummer'], 'finanzamt': firma['finanzamt'],
            'anlagen': [str(pfad) for pfad in anlagen], 'antwort_erwartet': antwort_erwartet,
            'wiedervorlage': wiedervorlage,
            'offen': ['Passendes Formular und Textfreigabe prüfen',
                      'Personenart und gegebenenfalls abweichende Wohnanschrift im Portal prüfen',
                      'Alte Texte und Anlagen nach Datenübernahme vollständig gegenlesen',
                      'Doppelversand ausschließen; Nutzer sendet selbst']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--fall', required=True, help='Lokaler Fallbezeichner ohne Pfadtrenner')
    parser.add_argument('--textdatei', type=Path, required=True)
    gruppe = parser.add_mutually_exclusive_group(required=True)
    gruppe.add_argument('--ohne-anlagen', action='store_true')
    gruppe.add_argument('--anlage', type=Path, action='append')
    antwort = parser.add_mutually_exclusive_group(required=True)
    antwort.add_argument('--antwort-erwartet', action='store_true')
    antwort.add_argument('--keine-antwort', action='store_true')
    parser.add_argument('--wiedervorlage')
    parser.add_argument('--ausführen', action='store_true', help='Nur lokalen Entwurf speichern')
    args = parser.parse_args(argv)
    try:
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}', args.fall):
            raise ValueError('Ungültiger Fallbezeichner')
        ergebnis = vorbereiten(args.textdatei.read_text(encoding='utf-8'), profilwerkzeug.lade(args.profil),
                               args.anlage or [], args.antwort_erwartet, args.wiedervorlage)
        if args.ausführen:
            ziel = profilwerkzeug.daten_pfad('elster-nachricht', args.fall)
            ziel.mkdir(parents=True, exist_ok=False)
            (ziel / 'entwurf.json').write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('Lokaler Entwurf gespeichert.' if args.ausführen else 'Probelauf geprüft, keine Datei geschrieben.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
