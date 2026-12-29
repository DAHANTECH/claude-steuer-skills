# Plan: Öffentliches Steuer-Skill-Paket

## Ziel

Jemand klont das Repo, sagt zu Claude „Richte mir das Steuer-Skill-Paket ein“, beantwortet die
Fragen des Einrichtungsgesprächs und hat danach für seine eigene Firma: Belegeingang aus Gmail,
Umbenennen und Upload an DATEV, DATEV-Zuordnung, Monatsabschluss, Steuerpaket mit Excel,
ELSTER-Vorbereitung und Steuergestaltung als Empfehlung.

**Erfolgskriterium des Gesamtpakets:** Ein frischer Claude richtet in einem leeren Ordner die
erfundene Musterfirma ohne Hilfe komplett ein, und `scripts/leak_check.py` meldet mit der privaten
Sperrliste des Herausgebers null Treffer.

## Entscheidungen (Stand 29.12.2026)

| Frage | Entscheidung |
|---|---|
| Wo veröffentlichen | GitHub-Konto DAHANTECH, neues Repo ohne alte Historie |
| Lizenz | MIT, dazu [HINWEIS.md](../HINWEIS.md) |
| Auslieferung | Claude-Code-Plugin `steuer-skills` im Marketplace `dahantech` (dieses Repo); Nutzerdaten in `~/Steuer-Skills/` |
| Steuergestaltung | rein, als Empfehlungsmodus; der Nutzer entscheidet über die Umsetzung |
| Vermögensschutz | rein, soweit er für andere Nutzer verallgemeinerbar ist |
| DATEV-Schnittstelle | Anleitung rein: Claude ermittelt Endpunkte, Version und Kennungen aus der eigenen Sitzung des Nutzers; keine Kennungen im Repo |
| Pflege | Freundespaket, öffentlich nutzbar; Änderungen gern als Issue oder Pull Request |
| Werkzeuge | Stufen 1 bis 3 (siehe README); fehlende Stufe ersetzt Claude durch Markdown-Notizen |

## Module

| Kern | Optional | Nicht übernommen |
|---|---|---|
| Belegeingang Gmail → Drive (Apps Script) | OSS-Abgabe, Zusammenfassende Meldung | lexoffice-Anbindung (beim Herausgeber gekündigt) |
| Sortieren und Umbenennen (GitHub Actions) | Steuerpaket Österreich | firmeneigene Finanzübersicht |
| Upload an DATEV per Upload-Mail | Fahrtenbuch aus Driversnote (neuer Skill) | Steuerberater-Sammelversand, OPOS-Abgleich mit Kanzlei |
| DATEV-Zuordnung, Monatsabschluss | DHL-Nachweise | große Dubletten-Prüfkette, dafür eine schlanke Fassung |
| Steuerpaket DE mit Excel | Jahresend-Rechner | |
| Umsatzsteuer-Voranmeldung als XML, ELSTER-Vorbereitung, Nachricht ans Finanzamt | Geschäftsdokumente im neutralen Design | |
| Steuergestaltung (Empfehlung) | Vermögensschutz (Empfehlung) | |

## Schritte

Jeder Schritt endet mit grüner Prüfung (`leak_check.py` mit Sperrliste, `pytest`) und einem Commit.

1. **Gerüst, Profil, Datenschutz** (erledigt 29.12.2026): README, Lizenz, Hinweis, Profil-Schema,
   Musterfirma, Prüfskript, Commit-Hook, CI.
2. **Belegeingang** (erledigt 29.12.2026): Apps Script Gmail → Drive, GitHub-Workflow zum Sortieren und Umbenennen,
   DATEV-Upload-Mail. Alles aus dem Profil, Zugangsdaten nur als Secrets des Nutzers.
   Fertig, wenn ein Testlauf mit Musterbelegen in einem Test-Drive-Ordner sortiert und benennt.
3. **Steuerpaket DE mit Excel** (erledigt 29.12.2026): Generator und Vorsteuer-Regeln aus dem Profil, Musterbelege als
   Testdaten. Fertig, wenn das Paket der Musterfirma mit festen Sollwerten übereinstimmt.
4. **DATEV** (erledigt 29.12.2026): Zuordnung, Monatsabschluss, Belegdaten-Nachtrag und die Anleitung, wie Claude die
   Schnittstelle aus der eigenen Sitzung ermittelt; Klickweg als Ausweichweg.
5. **Abgaben und Empfehlungen** (erledigt 29.12.2026): Umsatzsteuer-Voranmeldung, ELSTER, OSS, Zusammenfassende
   Meldung, Österreich, Driversnote, Steuergestaltung, Vermögensschutz.
6. **Einrichtungsgespräch und Abnahme** (erledigt 29.12.2026): Skill `einrichtung`, der das Profil im Gespräch füllt und
   Module einschaltet; Abnahme durch einen frischen Claude mit der Musterfirma; danach öffentlich.

## Datenschutz

- Private Sperrliste außerhalb des Repos: `~/.config/steuer-skills/sperrliste.txt` (Namen,
  Kennungen, IBANs, Steuernummern, Adressen und Mail-Adressen aus den Quellprojekten).
- `scripts/leak_check.py` prüft generische Muster und die Sperrliste; der Commit-Hook stoppt bei
  Treffern, die CI prüft Muster und Gitleaks.
- Öffentlich wird das Repo erst nach Schritt 6 und einem vollständigen Lauf mit Sperrliste.
