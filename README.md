# Claude Steuer-Skills

Ein Skill-Paket, mit dem Claude für Selbstständige und kleine Firmen in Deutschland und Österreich
die laufende Buchhaltung und die Steuer-Vorbereitung übernimmt: Belege aus Gmail einsammeln,
umbenennen und an DATEV senden, Kontoumsätze zuordnen, Monatsabschluss, Steuerpaket mit
Excel-Tabellen, Umsatzsteuer-Voranmeldung für ELSTER vorbereiten, OSS und Zusammenfassende
Meldung, Fahrtenbuch und aktive, legale Steuergestaltung als Empfehlung.

> **Stand:** im Aufbau, Schritt 1 von 6 (Gerüst, Firmenprofil, Datenschutz-Prüfung).
> Die Skills selbst folgen in den nächsten Schritten. Siehe [docs/PLAN.md](docs/PLAN.md).

## So funktioniert es

1. Repo klonen und den Ordner in Claude Code öffnen.
2. Zu Claude sagen: **„Richte mir das Steuer-Skill-Paket ein.“**
3. Claude stellt Fragen zu deiner Situation (Rechtsform, Kleinunternehmer, Familie,
   Verkaufsländer, Shop, Zahlungswege, Bank, DATEV, Fahrzeug) und schreibt daraus
   `profil/profil.yaml`. Diese Datei bleibt bei dir und wird nie committet.
4. Aus dem Profil schaltet Claude die passenden Module ein und richtet Gmail, Google Drive,
   Apps Script und GitHub Actions mit dir zusammen ein.

Ein ausgefülltes Beispiel einer erfundenen Firma liegt in
[profil/musterfirma.yaml](profil/musterfirma.yaml), die Regeln dazu in
[profil/profil.schema.json](profil/profil.schema.json).

## Ausbaustufen

| Stufe | Werkzeuge | Was geht |
|---|---|---|
| 1 | Claude Desktop, Gmail, Google Drive | Belege sammeln, Steuerpaket, Empfehlungen |
| 2 | dazu Claude Code, Playwright, GitHub, Google Apps Script | Automatik: Belegeingang, Umbenennen, DATEV-Upload, DATEV-Zuordnung, ELSTER-Vorbereitung |
| 3 | dazu gbrain, Obsidian-Vault, Codex | Gedächtnis über Sitzungen, zweite Prüfung durch Codex |

Fehlt eine Stufe, legt Claude Notizen als einfache Markdown-Dateien im Projekt ab.

## Wichtig

- **Keine Steuerberatung.** Claude gibt Empfehlungen mit Fundstelle. Ob du sie umsetzt,
  entscheidest du. Siehe [HINWEIS.md](HINWEIS.md).
- **Abgaben schickst du selbst ab.** ELSTER und Behördenportale bereitet Claude bis zur
  Prüfansicht vor; den Knopf zum Absenden drückst du.
- **Deine Daten bleiben bei dir.** Profil, Belege und Exporte liegen in ignorierten Ordnern.

## Beitragen

Verbesserungen, neue Module (andere Buchhaltungsprogramme, andere Länder) und Fehlerberichte
sind willkommen. Siehe [CONTRIBUTING.md](CONTRIBUTING.md).

Lizenz: [MIT](LICENSE).
