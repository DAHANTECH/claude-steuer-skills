#!/usr/bin/env python3
"""Datenschutz-Sperre: findet echte Personen-, Konto- und Steuerdaten in Repo-Dateien.

Aufruf: python3 scripts/leak_check.py [DATEI ...]
Ohne Argumente: alle getrackten und nicht ignorierten Dateien. Exit 1 bei Treffern.

Generische Muster stehen hier. Private Begriffe (Namen, Kunden, Adressen, echte Kennungen) gehören
in eine Sperrliste AUSSERHALB des Repos, eine Zeile je Begriff:
  - Datei ~/.config/steuer-skills/sperrliste.txt (Standard) oder Pfad in STEUER_SKILLS_LEAK_WORDLIST
  - oder Inhalt in STEUER_SKILLS_LEAK_WORDS (zeilengetrennt, z.B. als CI-Secret)
Ausnahmen für erfundene Werte: .leak-allow (Zeilen "pfad:<glob>" oder "wert:<exakter Treffer>").
Treffer der Sperrliste werden maskiert ausgegeben, damit die Ausgabe selbst nichts verrät.
"""
import fnmatch
import os
import re
import subprocess
import sys

BINÄR_VERBOTEN = ('.pdf', '.xlsx', '.xls', '.csv', '.db', '.sqlite', '.sqlite3', '.eml', '.msg',
                  '.docx', '.zip', '.p12', '.pem', '.key')
MUSTER = {
    'iban': re.compile(r'\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b'),
    'ust-idnr': re.compile(r'\b(?:DE\d{9}|ATU\d{8})\b'),
    'steuernummer': re.compile(r'\b\d{2,3}/\d{3,4}/\d{4,5}\b'),
    'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
    'lokaler-pfad': re.compile(r'(?:/Users/[a-z][\w.-]*|/home/[a-z][\w.-]*|[A-Z]:\\\\Users\\\\\w+)'),
    'drive-id': re.compile(r'(?<![\w-])1[A-Za-z0-9_-]{32}(?![\w-])'),
}
EMAIL_ERLAUBT = re.compile(
    r'@(?:[\w.-]+\.)?(?:example\.(?:com|org|net|de)|example|test|invalid|localhost|'
    r'users\.noreply\.github\.com|anthropic\.com)$', re.I)
STANDARD_SPERRLISTE = os.path.expanduser('~/.config/steuer-skills/sperrliste.txt')


def repo_wurzel():
    return subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True,
                          check=True).stdout.strip()


def iban_gültig(text):
    s = text.replace(' ', '')
    if not 15 <= len(s) <= 34:
        return False
    try:
        return int(''.join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1
    except ValueError:
        return False


def lade_allow(root):
    pfade, werte = [], set()
    p = os.path.join(root, '.leak-allow')
    if os.path.exists(p):
        for zeile in open(p, encoding='utf-8'):
            zeile = zeile.rstrip('\n')
            if zeile.startswith('pfad:'):
                pfade.append(zeile[5:].strip())
            elif zeile.startswith('wert:'):
                werte.add(zeile[5:].strip())
    return pfade, werte


def kompiliere_wörter(text):
    wörter = [w.strip() for w in text.splitlines() if w.strip() and not w.lstrip().startswith('#')]
    return [re.compile(r'(?<![^\W_])' + re.escape(w) + r'(?![^\W_])', re.I) for w in wörter]


def lade_wörter():
    text = os.environ.get('STEUER_SKILLS_LEAK_WORDS', '')
    pfad = os.environ.get('STEUER_SKILLS_LEAK_WORDLIST', STANDARD_SPERRLISTE)
    if pfad and os.path.exists(pfad):
        text += '\n' + open(pfad, encoding='utf-8').read()
    return kompiliere_wörter(text)


def maskiere(wert):
    return wert[:2] + '*' * max(len(wert) - 2, 1)


def scanne_text(text, wörter, allow_werte):
    """Liefert (zeilennummer, art, anzeige) je Treffer."""
    funde = []
    for nr, zeile in enumerate(text.splitlines(), 1):
        for art, rx in MUSTER.items():
            for m in rx.finditer(zeile):
                wert = m.group(0)
                if wert in allow_werte or wert.replace(' ', '') in allow_werte:
                    continue
                if art == 'iban' and not iban_gültig(wert):
                    continue
                if art == 'email' and EMAIL_ERLAUBT.search(wert):
                    continue
                if art == 'drive-id' and not (re.search('[A-Z]', wert) and re.search('[a-z]', wert)):
                    continue
                funde.append((nr, art, wert))
        for rx in wörter:
            m = rx.search(zeile)
            if m and m.group(0) not in allow_werte:
                funde.append((nr, 'privater-begriff', maskiere(m.group(0))))
    return funde


def prüfe_datei(root, rel, allow_pfade, allow_werte, wörter):
    if any(fnmatch.fnmatch(rel, g) for g in allow_pfade):
        return []
    pfad = os.path.join(root, rel)
    if not os.path.isfile(pfad):
        return []
    funde = []
    if any(rx.search(rel) for rx in wörter):
        funde.append((rel, 0, 'privater-begriff', 'im Dateinamen'))
    if rel.lower().endswith(BINÄR_VERBOTEN):
        return funde + [(rel, 0, 'dateityp', 'nicht erlaubt (erfundene Beispiele in .leak-allow freigeben)')]
    roh = open(pfad, 'rb').read()
    if b'\0' in roh[:4096]:
        return funde
    return funde + [(rel, nr, art, wert)
                    for nr, art, wert in scanne_text(roh.decode('utf-8', 'replace'), wörter, allow_werte)]


def dateien(root, args):
    rel = [os.path.relpath(os.path.abspath(a), root) for a in args] or ['.']
    out = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', '--', *rel], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def main(argv):
    root = repo_wurzel()
    allow_pfade, allow_werte = lade_allow(root)
    wörter = lade_wörter()
    funde = []
    for rel in dateien(root, argv):
        funde += prüfe_datei(root, rel, allow_pfade, allow_werte, wörter)
    for rel, nr, art, wert in funde:
        print(f'{rel}:{nr}: {art}: {wert}')
    hinweis = f' ({len(wörter)} private Begriffe geprüft)' if wörter else ' (OHNE private Sperrliste)'
    print(f'leak_check: {len(funde)} Treffer{hinweis}', file=sys.stderr)
    return 1 if funde else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
