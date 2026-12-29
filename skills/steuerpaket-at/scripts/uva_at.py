#!/usr/bin/env python3
"""U30-Standardfälle für FinanzOnline vorbereiten, niemals senden. Siehe ../SKILL.md."""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug

SATZ = {'022': Decimal('.20'), '029': Decimal('.10'), '006': Decimal('.13')}
PFLICHT = {'000', '011', '017', '022', '029', '006', '060', '095'}


def betrag(wert):
    if not isinstance(wert, str) or not re.fullmatch(r'-?[0-9]{1,12}\.[0-9]{2}', wert):
        raise ValueError('Kennzahl muss Dezimaltext mit zwei Nachkommastellen sein')
    return Decimal(wert)


def vorbereiten(daten, p):
    if not isinstance(daten, dict):
        raise ValueError("Eingabe muss ein JSON-Objekt sein")
    if set(daten) - {'zeitraum', 'kennzahlen', 'abgrenzung_geprüft'}:
        raise ValueError('Unbekannte AT-Eingabefelder; Sonderfälle zuerst prüfen')
    fehler, _ = profilwerkzeug.prüfe(p)
    if fehler:
        raise ValueError('Profil ungültig: ' + '; '.join(fehler))
    firma = p['firma']
    if firma['sitzland'] != 'AT' and 'AT' not in p['verkauf'].get('auslandsregistrierungen', []):
        raise ValueError('AT-UVA nur bei Sitz AT oder Auslandsregistrierung AT')
    einstellung = p.get('module', {}).get('steuerpaket-at', {})
    if firma['sitzland'] == 'AT':
        nummer, finanzamt = firma.get('steuernummer'), firma.get('finanzamt')
        turnus = p['steuer']['ustva_turnus']
    else:
        nummer, finanzamt = einstellung.get('steuernummer'), einstellung.get('finanzamt')
        turnus = einstellung.get('turnus')
    if not isinstance(nummer, str) or not re.fullmatch(r'[0-9]{9}', nummer) or not isinstance(finanzamt, str) or not finanzamt.strip():
        raise ValueError('Österreichische Steuernummer (neun Ziffern) und Finanzamt aus Profil erforderlich')
    match = re.fullmatch(r'([0-9]{4})-(0[1-9]|1[0-2]|Q[1-4])', daten.get('zeitraum', ''))
    if not match or int(match[1]) < 2026:
        raise ValueError('Unterstützt: U30 ab 2026, Zeitraum JJJJ-MM oder JJJJ-Q1 bis Q4')
    jahr, teil = int(match[1]), match[2]
    if turnus != ('vierteljährlich' if teil.startswith('Q') else 'monatlich'):
        raise ValueError('Zeitraum passt nicht zum österreichischen Meldeturnus')
    if daten.get('abgrenzung_geprüft') is not True:
        raise ValueError('AT/DE/OSS-Abgrenzung und Vorsteuerberechtigung erst prüfen')
    k = daten.get('kennzahlen')
    if not isinstance(k, dict) or set(k) != PFLICHT:
        raise ValueError('Alle unterstützten U30-Kennzahlen explizit angeben; zusätzliche Sonderfälle gesperrt')
    werte = {nr: betrag(wert) for nr, wert in k.items()}
    if any(w < 0 for nr, w in werte.items() if nr != '095'):
        raise ValueError('Negative Einzelkennzahlen: Berichtigungsfall gesondert prüfen')
    if werte['000'] != sum((werte[nr] for nr in ('011', '017', '022', '029', '006')), Decimal(0)):
        raise ValueError('Kz 000 stimmt nicht mit steuerpflichtigen und steuerfreien Umsätzen überein')
    steuern = {nr: (werte[nr] * satz).quantize(Decimal('.01'), rounding=ROUND_HALF_UP) for nr, satz in SATZ.items()}
    zahllast = sum(steuern.values(), Decimal(0)) - werte['060']
    if werte['095'] != zahllast:
        raise ValueError(f'Kz 095 stimmt nicht mit Gegenrechnung überein (Soll {zahllast:.2f})')
    monat = int(teil[1]) * 3 if teil.startswith('Q') else int(teil)
    frist = date(jahr + (monat > 10), (monat + 1) % 12 + 1, 15)
    return {'status': 'ENTWURF, NICHT ÜBERMITTELT', 'zeitraum': daten['zeitraum'],
            'firma': firma['name'], 'steuernummer': nummer, 'finanzamt': finanzamt,
            'kennzahlen': k, 'steuer_je_bemessungsgrundlage': {nr: f'{w:.2f}' for nr, w in steuern.items()},
            'grundfrist': frist.isoformat(), 'belegprüfung': 'UNGEPRÜFT',
            'offen': ['U30-Fassung und alle Portalwerte prüfen',
                      '§ 108 BAO: Wochenende und Feiertage prüfen',
                      'Vorsteuer aus sämtlichen berechtigten Rechnungen, keine Lieferantenpauschale',
                      'Ausfuhr- und Gelangensnachweise, OSS-Abgrenzung und Zweitberechnung',
                      'Sonderfälle einschließlich 4,9-%-Umsätzen ab Juli 2026 ausschließen']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--zeitraum', required=True)
    parser.add_argument('--ausführen', action='store_true', help='Nur lokale Eintragungsliste speichern')
    args = parser.parse_args(argv)
    try:
        match = re.fullmatch(r'([0-9]{4})-(0[1-9]|1[0-2]|Q[1-4])', args.zeitraum)
        if not match or int(match[1]) < 2026:
            raise ValueError('Ungültiger Zeitraum')
        datei = profilwerkzeug.daten_pfad('steuerpaket-at', args.zeitraum, 'kennzahlen.json')
        daten = json.loads(datei.read_text(encoding='utf-8'))
        if not isinstance(daten, dict) or daten.get('zeitraum') != args.zeitraum:
            raise ValueError('Zeitraum in Datei und Aufruf verschieden')
        ergebnis = vorbereiten(daten, profilwerkzeug.lade(args.profil))
        if args.ausführen:
            ziel = profilwerkzeug.daten_pfad('steuerpaket-at', args.zeitraum, 'entwurf')
            ziel.mkdir(parents=True, exist_ok=False)
            (ziel / 'eintragung.json').write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('Lokaler Entwurf gespeichert.' if args.ausführen else 'Probelauf geprüft, keine Datei geschrieben.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
