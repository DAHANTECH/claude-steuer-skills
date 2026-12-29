# Steuer-Skills für Claude

Ein Skill-Paket, mit dem Claude für Selbstständige und kleine Firmen in Deutschland und Österreich die
laufende Buchhaltung und die Steuer-Vorbereitung übernimmt: Belege aus Gmail einsammeln, umbenennen und an
DATEV senden, Kontoumsätze zuordnen, Monatsabschluss, Steuerpaket mit Excel, Umsatzsteuer-Voranmeldung für
ELSTER, OSS, Zusammenfassende Meldung, österreichische UVA, Fahrtenbuch und aktive, legale Steuergestaltung als
Empfehlung.

Claude richtet alles im Gespräch für deine eigene Firma ein. Fest eingebaute Firmendaten gibt es nicht.

## Installation

In Claude Code (Terminal oder Code-Tab der Claude-Desktop-App):

```
/plugin marketplace add DAHANTECH/claude-steuer-skills
/plugin install steuer-skills@dahantech
```

Ab Claude Code 2.1.275 geht es auch in einem Schritt:

```
/plugin install steuer-skills --marketplace DAHANTECH/claude-steuer-skills
```

Danach zu Claude sagen: **„Richte mir das Steuer-Skill-Paket ein.“**

Claude legt dann den Arbeitsordner `~/Steuer-Skills/` an, mit Profil, Daten und Python-Umgebung. Danach fragt
Claude nach deiner Situation (Rechtsform, Kleinunternehmer, Familie, Verkaufsländer, Shop, Zahlungswege, Bank,
DATEV, Fahrzeug), schreibt dein Firmenprofil und schaltet die passenden Module ein. Profil und Daten liegen nur bei
dir, nie im Paket.

Voraussetzungen: Python 3.12 oder neuer, Git. Für die Automatik zusätzlich ein Google-Konto (Gmail, Drive,
Apps Script) und ein GitHub-Konto.

## Module

| Modul | Was es macht |
|---|---|
| `einrichtung` | Einrichtungsgespräch, Firmenprofil, Modulauswahl |
| `belegeingang` | Gmail-Belege nach Drive, nach Monat sortieren, umbenennen, per Upload-Mail an DATEV |
| `datev-zuordnung` | Kontoumsätze streng mit Belegen abgleichen (exakter Betrag, ±3 Tage, Nummer, Partner), Klickweg in DATEV |
| `datev-belegdaten-nachtrag` | Leere Belegfelder in DATEV ergänzen, damit Zuordnungen vorgeschlagen werden |
| `datev-schnittstelle` | Claude ermittelt die Hintergrundaufrufe aus deiner eigenen DATEV-Sitzung (inoffiziell, siehe Hinweis) |
| `monatsabschluss` | Monat prüfen: Belege vollständig, Umsätze zugeordnet, Übergabe ans Steuerpaket |
| `steuerpaket-de` | Steuerpaket als Excel: Vorsteuer je Beleg mit Begründung, Kennzahlen der Voranmeldung, EÜR-Übersicht |
| `ustva` | Datei für die Umsatzsteuer-Voranmeldung in Mein ELSTER, Prüfliste, Dauerfristverlängerung |
| `elster-nachricht` | Sonstige Nachricht an das Finanzamt vorbereiten |
| `oss` | OSS-Meldung beim BZSt vorbereiten |
| `zm` | Zusammenfassende Meldung vorbereiten |
| `steuerpaket-at` | Österreichische UVA (U30) für FinanzOnline |
| `fahrtenbuch` | Driversnote-Export für die Steuer: Kilometer, Pauschale, Firmenwagen, Eigenbeleg |
| `steuergestaltung` | Legale Steuergestaltung als Empfehlung mit Ersparnis, Frist, Risiko und Fundstelle |
| `vermoegensschutz` | Vorbeugender legaler Vermögensschutz als Empfehlung |
| `rechner` | Grafische Rechner im Browser: Jahresendrechner (Ausgabe vor dem 31.12.?), Einzelunternehmen oder GmbH, Fixkosten und Break-Even |

## Ausbaustufen

| Stufe | Werkzeuge | Was geht |
|---|---|---|
| 1 | Claude Code, Gmail, Google Drive | Belege von Hand sammeln, Steuerpaket, Abgaben vorbereiten, Empfehlungen |
| 2 | dazu Playwright, GitHub, Google Apps Script | Automatik: Belegeingang, Umbenennen, DATEV-Upload, DATEV-Zuordnung, ELSTER-Vorbereitung |
| 3 | dazu gbrain, Obsidian-Vault, Codex | Gedächtnis über Sitzungen, zweite Prüfung durch Codex |

gbrain, Obsidian und Codex sind nie Pflicht. Ohne sie legt Claude Notizen als Markdown im Arbeitsordner ab.

## Wichtig

- **Keine Steuerberatung.** Claude gibt Empfehlungen mit Fundstelle. Ob du sie umsetzt, entscheidest du.
  Siehe [HINWEIS.md](HINWEIS.md).
- **Abgaben schickst du selbst ab.** ELSTER, BZSt und FinanzOnline bereitet Claude bis zur Prüfansicht vor; den
  Knopf zum Absenden drückst du.
- **Schreibende Abläufe laufen erst als Probelauf.** Mail an DATEV, Verschieben in Drive und Ähnliches passieren
  nur mit `--ausführen`.
- **DATEV ist der Kern.** Für andere Buchhaltungsprogramme (lexoffice, sevDesk, Buchhaltungsbutler) gibt es noch
  keine Module. Du kannst sie mit Claude selbst anpassen oder als Wunsch einreichen.

## Beitragen

Verbesserungen, neue Module und Fehlerberichte sind willkommen, als Issue oder Pull Request. Am besten reichst du
Anpassungen, die du für dich gebaut hast, gleich ein, damit alle etwas davon haben. Aufbau eines Moduls:
[docs/MODULE.md](docs/MODULE.md), Regeln: [CONTRIBUTING.md](CONTRIBUTING.md).

Lizenz: [AGPL-3.0](LICENSE). Für dich privat und in deiner Firma frei nutzbar. Wer das Paket verändert und anderen
(auch über ein Netzwerk) anbietet, muss seine Änderungen unter derselben Lizenz offenlegen. Die Rechner-Oberflächen
stammen aus [FYNESTRA](https://github.com/DAHANTECH/fynestra), ebenfalls AGPL-3.0.
