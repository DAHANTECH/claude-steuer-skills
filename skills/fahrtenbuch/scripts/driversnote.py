#!/usr/bin/env python3
"""Driversnote-XLSX als prüfbare Arbeitsunterlage, ohne Netzwerk oder Versand.

DE-Pkw, Rechtsprüfung 29.12.2026: § 9 Abs. 1 Satz 3 Nr. 4a EStG,
R 9.5 LStR / R 4.12 Abs. 2 EStR und § 5 Abs. 2 BRKG: 0,30 EUR/km.
Firmenwagen: § 6 Abs. 1 Nr. 4 Satz 3 EStG; Jahreskosten × Nutzungsanteil.
Fundstellen und Einschränkungen stehen in ../SKILL.md. Kein Vorsteuerbetrag.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, time
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.datetime import from_excel

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import profil as profilwerkzeug

SATZ = Decimal('0.30')
NULL = Decimal('0')
PRIVATWAGEN = 'privatfahrzeug_betrieblich_genutzt'
FIRMENWAGEN = 'firmenwagen_betriebsvermögen'
ARTEN = ('betrieblich', 'privat', 'arbeitsweg', 'ungeklärt')
SPALTEN = {
    'datum': ('datum',), 'start': ('start',), 'ende': ('stopp', 'stop', 'ende'),
    'von': ('von',), 'nach': ('nach', 'ziel'), 'zweck': ('zweck',),
    'aktivität': ('aktivität',), 'notiz': ('notiz',),
    'km': ('strecke', 'strecke (km)', 'km'),
    'typ': ('typ', 'klassifikation', 'klassifizierung'),
    'km_start': ('kilometerstand start',), 'km_ende': ('kilometerstand ende',),
    'fahrzeug': ('fahrzeug',),
}


def zahl(wert):
    """Keine Teiltreffer, Einheiten außer km, NaN oder negativen Werte zulassen."""
    text = str(wert).strip().removesuffix(' km').replace('\u00a0', '')
    if not re.fullmatch(r'(?:\d{1,3}(?:\.\d{3})+,\d+|\d+(?:[.,]\d+)?)', text):
        raise ValueError('Ungültige oder fehlende nichtnegative Zahl')
    if ',' in text:
        text = text.replace('.', '').replace(',', '.')
    return Decimal(text)


def datum(wert, epoche):
    if isinstance(wert, datetime):
        return wert.date()
    if isinstance(wert, date):
        return wert
    if isinstance(wert, (float, int)) and not isinstance(wert, bool):
        wert = from_excel(wert, epoche)
        if isinstance(wert, datetime):
            return wert.date()
    for muster in ('%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(str(wert).strip(), muster).date()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(str(wert)).date()
    except ValueError:
        raise ValueError('Ungültiges oder fehlendes Datum') from None


def zeitpunkt(wert, tag, epoche):
    if wert in (None, ''):
        return None
    if isinstance(wert, (int, float)) and not isinstance(wert, bool):
        wert = from_excel(wert, epoche)
    if isinstance(wert, datetime):
        return wert
    if isinstance(wert, time):
        return datetime.combine(tag, wert)
    text = str(wert).strip()
    try:
        return datetime.combine(tag, time.fromisoformat(text))
    except ValueError:
        try:
            return datetime.fromisoformat(text)
        except ValueError:
            raise ValueError('Ungültige Uhrzeit') from None


def klasse(wert):
    text = str(wert or '').strip().casefold()
    if text in ('betrieblich', 'geschäftlich', 'business'):
        return 'betrieblich'
    if text in ('privat', 'private'):
        return 'privat'
    if text in ('arbeitsweg', 'pendeln', 'wohnung-betriebsstätte', 'commute'):
        return 'arbeitsweg'
    return 'ungeklärt'


def lese_export(pfad, kennung):
    """Ein Fahrtenblatt, optional andere reine Übersichtsblätter; niemals still filtern."""
    if Path(pfad).suffix.lower() != '.xlsx':
        raise ValueError('Nur Driversnote-XLSX wird unterstützt')
    buch = load_workbook(pfad, read_only=True, data_only=False)
    fahrten, summen, tabellen = [], [], 0
    try:
        for blatt in buch:
            spalten = None
            for nr, zellen in enumerate(blatt.iter_rows(), 1):
                werte = [z.value for z in zellen]
                if all(w in (None, '') for w in werte):
                    continue
                köpfe = [str(w or '').strip().casefold() for w in werte]
                gefunden = {k: i for k, namen in SPALTEN.items()
                            for i, w in enumerate(köpfe) if w in namen}
                if 'km' in gefunden and ('datum' in gefunden or
                                         {'start', 'ende'} <= gefunden.keys()):
                    if spalten is not None:
                        raise ValueError('Mehrere Fahrtenköpfe in einem Blatt')
                    if any(sum(w in namen for w in köpfe) > 1 for namen in SPALTEN.values()):
                        raise ValueError('Mehrdeutige Spaltenüberschrift')
                    spalten = gefunden
                    tabellen += 1
                    continue
                if spalten is None:
                    continue
                if any(z.data_type == 'f' for z in zellen):
                    raise ValueError(f'Zeile {nr}: Formeln sind keine belegten Exportwerte')

                def feld(name):
                    return werte[spalten[name]] if name in spalten else None

                if köpfe[0] in ('gesamt', 'gesamtsumme', 'total'):
                    summen.append(zahl(feld('km')))
                    continue
                try:
                    tag = datum(feld('datum') if 'datum' in spalten else feld('start'), buch.epoch)
                    km = zahl(feld('km'))
                    anfang = zeitpunkt(feld('start'), tag, buch.epoch)
                    ende = zeitpunkt(feld('ende'), tag, buch.epoch)
                    if anfang and anfang.date() != tag:
                        raise ValueError('Datum und Start widersprechen sich')
                    if any(z and z.tzinfo for z in (anfang, ende)):
                        raise ValueError('Zeitzonen im Export gesondert klären')
                    if feld('fahrzeug') not in (None, '', kennung):
                        raise ValueError('Fahrzeug passt nicht zum Profil')
                    art = klasse(feld('typ') if 'typ' in spalten else feld('zweck'))
                    # Arbeitswege ausdrücklich aus der Reisekostenpauschale herausnehmen.
                    if klasse(feld('zweck')) == 'arbeitsweg':
                        art = 'arbeitsweg'
                    fahrten.append({
                        'zeile': nr, 'datum': tag, 'start': anfang, 'ende': ende,
                        'km': km, 'art': art,
                        **{k: str(feld(k) or '').strip() for k in ('von', 'nach', 'zweck', 'aktivität', 'notiz')},
                        **{k: zahl(feld(k)) if feld(k) not in (None, '') else None
                           for k in ('km_start', 'km_ende')},
                    })
                except (ValueError, OverflowError) as exc:
                    raise ValueError(f'Zeile {nr}: {exc}') from exc
    finally:
        buch.close()
    if tabellen != 1 or not fahrten:
        raise ValueError('Genau ein nichtleeres Fahrtenblatt ist erforderlich')
    if len(summen) > 1:
        raise ValueError('Mehrere Berichtssummen sind mehrdeutig')
    return fahrten, summen[0] if summen else None


def geld(wert):
    return format(wert.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP), '.2f')


def auswerten(fahrten, berichtssumme, profil, von, bis, kosten=None, vollständig=False):
    if von > bis:
        raise ValueError('Zeitraum ist umgekehrt')
    art = profil['systeme']['fahrzeug']
    if profil['firma']['sitzland'] != 'DE' or art not in (PRIVATWAGEN, FIRMENWAGEN):
        raise ValueError('Nur deutsche Profile mit Privat-Pkw oder Firmenwagen')
    if profil['systeme']['fahrtenbuch'] != 'driversnote':
        raise ValueError('Driversnote muss im Profil ausgewählt sein')
    einstellung = profil.get('module', {}).get('fahrtenbuch', {})
    if einstellung.get('fahrzeugart') != 'pkw' or not einstellung.get('fahrzeugkennung', '').strip():
        raise ValueError('Fahrzeugart und Fahrzeugkennung fehlen im Profil')
    if not fahrten or any(not von <= f['datum'] <= bis for f in fahrten):
        raise ValueError('Keine Fahrten oder Fahrt außerhalb des angegebenen Zeitraums')
    if art == FIRMENWAGEN and (not vollständig or not kosten or
                             (von.month, von.day) != (1, 1) or (bis.month, bis.day) != (12, 31)):
        raise ValueError('Firmenwagen braucht volle Kalenderjahre, Jahreskosten und --vollständig')

    hinweise = []

    def hinweis(code, text, sperrt=False):
        hinweise.append({'code': code, 'text': text, 'sperrt_beträge': sperrt})

    hinweis('NACHWEIS', 'Entwurf: Original, Änderungsverlauf, Fahrzeug und Vollständigkeit prüfen; '
            'der Export allein beweist kein ordnungsgemäßes Fahrtenbuch.')
    if berichtssumme is None:
        hinweis('SUMME_FEHLT', 'Keine unabhängige Berichtssumme; mit Original abgleichen.')
    elif abs(berichtssumme - sum(f['km'] for f in fahrten)) > Decimal('0.05'):
        hinweis('SUMME', 'Berichtssumme weicht um mehr als 0,05 km ab.', True)

    monate = {}
    jahr, monat = von.year, von.month
    while (jahr, monat) <= (bis.year, bis.month):
        monate[f'{jahr:04d}-{monat:02d}'] = {a: NULL for a in ARTEN}
        jahr, monat = (jahr + 1, 1) if monat == 12 else (jahr, monat + 1)
    gesehen, letzter_stand, letztes_ende = set(), None, None
    for f in sorted(fahrten, key=lambda x: (x['datum'], x['start'] or datetime.combine(x['datum'], time.min))):
        zeile = f['zeile']
        monate[f['datum'].strftime('%Y-%m')][f['art']] += f['km']
        schlüssel = tuple(f[k] for k in ('datum', 'start', 'ende', 'von', 'nach', 'km'))
        if schlüssel in gesehen:
            hinweis('DOPPELT', f'Zeile {zeile}: mögliche Doppelfahrt, nichts automatisch entfernt.', True)
        gesehen.add(schlüssel)
        if f['art'] in ('ungeklärt', 'arbeitsweg'):
            hinweis('ZUORDNUNG', f'Zeile {zeile}: {f["art"]}; gesonderte Behandlung erforderlich.', True)
        if f['art'] == 'betrieblich' and (not f['von'] or not f['nach'] or
                not any(f[k] and klasse(f[k]) == 'ungeklärt' for k in ('zweck', 'aktivität', 'notiz'))):
            hinweis('ZWECK', f'Zeile {zeile}: Start, Ziel oder konkreter betrieblicher Anlass fehlt.', True)
        if f['km'] == 0 or f['km'] > 1200:
            hinweis('STRECKE', f'Zeile {zeile}: Strecke außerhalb der Prüfspanne 0 < km ≤ 1200.', True)
        if f['start'] and f['ende']:
            sekunden = Decimal(str((f['ende'] - f['start']).total_seconds()))
            if sekunden <= 0 or f['km'] * 3600 > sekunden * 160:
                hinweis('ZEIT', f'Zeile {zeile}: Dauer oder Durchschnitt über 160 km/h prüfen.', True)
            if letztes_ende and f['start'] < letztes_ende:
                hinweis('ÜBERLAPPUNG', f'Zeile {zeile}: zeitlich überlappende Fahrten.', True)
            letztes_ende = max(letztes_ende or f['ende'], f['ende'])
        else:
            hinweis('ZEIT_FEHLT', f'Zeile {zeile}: Geschwindigkeit und Überlappung nicht vollständig prüfbar.')
        if f['km_start'] is not None and f['km_ende'] is not None:
            if abs(f['km_ende'] - f['km_start'] - f['km']) > Decimal('0.05'):
                hinweis('KILOMETERSTAND', f'Zeile {zeile}: Kilometerstände passen nicht zur Strecke.', True)
            if letzter_stand is not None and f['km_start'] != letzter_stand:
                hinweis('LÜCKE', f'Zeile {zeile}: Lücke oder Rücksprung im Kilometerstand.', True)
            letzter_stand = f['km_ende']
        else:
            letzter_stand = None
            hinweis('STAND_FEHLT', f'Zeile {zeile}: Kilometerstandfolge nicht prüfbar.')
    jahre = {}
    for monat, werte in monate.items():
        if not any(f['datum'].strftime('%Y-%m') == monat for f in fahrten):
            hinweis('MONAT_LEER', f'{monat}: keine Fahrten; Stillstand oder Exportlücke klären.')
        ziel = jahre.setdefault(monat[:4], {a: NULL for a in ARTEN})
        for a in ARTEN:
            ziel[a] += werte[a]
    sätze = {}
    if art == FIRMENWAGEN:
        if set(kosten) != set(jahre):
            raise ValueError('Jahreskosten müssen genau die ausgewerteten Jahre abdecken')
        for jahr, werte in jahre.items():
            eingabe = kosten[jahr]
            if not isinstance(eingabe, dict) or set(eingabe) != {'gesamtkosten', 'km_start', 'km_ende'}:
                raise ValueError('Je Jahr sind gesamtkosten, km_start und km_ende erforderlich')
            gesamt = sum(werte.values())
            differenz = zahl(eingabe['km_ende']) - zahl(eingabe['km_start'])
            if gesamt <= 0 or abs(differenz - gesamt) > Decimal('0.05'):
                raise ValueError('Jahreskilometer stimmen nicht mit den Kilometerständen überein')
            sätze[jahr] = zahl(eingabe['gesamtkosten']) / gesamt
    elif kosten is not None:
        raise ValueError('Jahreskosten dürfen nicht mit der Privatwagenpauschale kombiniert werden')
    gesperrt = any(h['sperrt_beträge'] for h in hinweise)

    def zusammenfassung(key, werte):
        satz = SATZ if art == PRIVATWAGEN else sätze[key[:4]]
        return {'kilometer': {a: str(k) for a, k in werte.items()},
                'gesamt_km': str(sum(werte.values())),
                'betrag_betrieblich': None if gesperrt else geld(werte['betrieblich'] * satz),
                'privatnutzungswert': None if gesperrt or art == PRIVATWAGEN else geld(werte['privat'] * satz)}

    ergebnis = {
        'status': 'PRÜFEN' if gesperrt else 'ENTWURF', 'stand': '2026-12-29',
        'firma': profil['firma']['name'], 'fahrzeug': einstellung['fahrzeugkennung'],
        'methode': 'Kilometerpauschale' if art == PRIVATWAGEN else 'Fahrtenbuchmethode',
        'zeitraum': {'von': von.isoformat(), 'bis': bis.isoformat()}, 'währung': 'EUR',
        'monate': {k: zusammenfassung(k, v) for k, v in monate.items()},
        'jahre': {k: zusammenfassung(k, v) for k, v in jahre.items()},
        'hinweise': hinweise, 'fahrten': fahrten, 'jahreskosten': kosten,
        'eigenbelege': [],
    }
    if not gesperrt and art == PRIVATWAGEN:
        for monat, werte in ergebnis['monate'].items():
            if Decimal(werte['kilometer']['betrieblich']) > 0:
                ergebnis['eigenbelege'].append({
                    'status': 'ENTWURF', 'monat': monat, 'aussteller': profil['firma']['name'],
                    'fahrzeug': einstellung['fahrzeugkennung'], 'anlass': 'Betriebliche Auswärtsfahrten',
                    'kilometer': werte['kilometer']['betrieblich'], 'satz': str(SATZ),
                    'betrag': werte['betrag_betrieblich'], 'währung': 'EUR',
                    'fahrtenzeilen': [f['zeile'] for f in fahrten if f['art'] == 'betrieblich'
                                     and f['datum'].strftime('%Y-%m') == monat],
                    'fundstelle': '§ 9 Abs. 1 Satz 3 Nr. 4a EStG / R 9.5 LStR / R 4.12 Abs. 2 EStR',
                    'belegdatum': None, 'bestätigung': None,
                })
    return ergebnis


def datenpfad(relativ):
    pfad = Path(relativ)
    wurzel = profilwerkzeug.daten_pfad().resolve()
    if pfad.is_absolute() or '..' in pfad.parts or not pfad.parts:
        raise ValueError('Datenpfad muss relativ ohne .. sein')
    ziel = (wurzel / pfad).resolve()
    if not ziel.is_relative_to(wurzel) or ziel == wurzel:
        raise ValueError('Datenpfad verlässt den Datenordner')
    return ziel


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', help='XLSX relativ zu daten_pfad()')
    parser.add_argument('--profil', type=Path, default=profilwerkzeug.profil_pfad())
    parser.add_argument('--von', required=True, type=date.fromisoformat)
    parser.add_argument('--bis', required=True, type=date.fromisoformat)
    parser.add_argument('--kosten', help='JSON je Jahr, relativ zu daten_pfad()')
    parser.add_argument('--vollständig', action='store_true', help='Alle Fahrten eines Fahrzeugs bestätigt')
    parser.add_argument('--ziel', required=True, help='Neue JSON-Datei relativ zu daten_pfad()')
    parser.add_argument('--ausführen', action='store_true', help='Arbeitsunterlage tatsächlich schreiben')
    args = parser.parse_args(argv)
    try:
        profil = profilwerkzeug.lade(args.profil)
        fehler, _ = profilwerkzeug.prüfe(profil)
        if fehler:
            raise ValueError('Profil ungültig; mit dem Profilwerkzeug prüfen')
        einstellung = profil.get('module', {}).get('fahrtenbuch', {})
        if not einstellung.get('fahrzeugkennung'):
            raise ValueError('module.fahrtenbuch fehlt')
        export, ziel = datenpfad(args.export), datenpfad(args.ziel)
        if ziel.suffix != '.json' or ziel.exists():
            raise ValueError('Ziel muss eine neue JSON-Datei sein')
        kosten = json.loads(datenpfad(args.kosten).read_text(encoding='utf-8')) if args.kosten else None
        fahrten, summe = lese_export(export, einstellung['fahrzeugkennung'])
        ergebnis = auswerten(fahrten, summe, profil, args.von, args.bis, kosten, args.vollständig)
        ergebnis['quelle'] = args.export
        text = json.dumps(ergebnis, ensure_ascii=False, indent=2, default=str) + '\n'
        if args.ausführen:
            ziel.parent.mkdir(parents=True, exist_ok=True)
            with ziel.open('x', encoding='utf-8') as datei:
                datei.write(text)
            print(f'Arbeitsunterlage geschrieben: {args.ziel}; Status {ergebnis["status"]}')
        else:
            print(text, end='')
            print('PROBELAUF: keine Datei geschrieben', file=sys.stderr)
        return 2 if ergebnis['status'] == 'PRÜFEN' else 0
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        print(f'ABBRUCH: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
