# Lieferung Schritt 4: DATEV-Module

Stand: 29.12.2026. Branch `feature/datev`, kein Commit, kein zusätzlicher Worktree.
Nur die vier beauftragten Modulordner wurden angelegt. Keine Änderung an gemeinsamen
Projektdateien und keine schreibenden oder netzwerkgestützten Zugriffe auf das private Quellprojekt.

## Gebaut

- `datev-zuordnung`: SKILL, Profil-Schema mit deaktiviertem Beispiel, CSV-Abgleich,
  Zähler, Fortschritt, drei Ergebnislisten. Vier strenge Regeln plus Währung,
  Zahlungsrichtung, Eindeutigkeit und Schutz gegen doppelte bzw. widersprüchliche
  Verknüpfungen. Sonderfälle nur aus expliziten Profilregeln. Klickweg mit Dialogen,
  kombinierter Ausführung und Read-back.
- `datev-schnittstelle`: Anleitung für die eigene angemeldete Playwright-Sitzung,
  Versions-/Kontext-Ermittlung, Leseprüfung, private Metadatenablage, Nutzungsbedingungen
  und Ausweichweg. Reine HAR-Auswertung und XML-Hülle ohne Netzwerktransport.
- `datev-belegdaten-nachtrag`: SKILL sowie reiner Nachtragsplan mit Dokumentquellen,
  Konfliktsperre, Wiederholbarkeit und Vergleich nach dem Schreiben.
- `monatsabschluss`: Monat/Jahr-Filter, Nachweis von Vollständigkeit und Frische,
  unabhängige Auszugssummen, offene Fälle und Übergabe an `steuerpaket-de`.
  Kein eigenes Profilschema nötig.

## Prüfungen

Aus der Worktree-Wurzel mit dem Interpreter der vorhandenen Projektumgebung;
Bytecode und pytest-Cache ausgeschaltet, damit keine gemeinsamen Projektdateien entstehen:

| Prüfung | Ergebnis |
|---|---|
| `python -m pytest -q` | 89 bestanden, Python 3.14.3 |
| `python -m pytest -q skills/datev-zuordnung skills/datev-schnittstelle skills/monatsabschluss` | 61 bestanden |
| `python scripts/profil.py --musterfirma` | 0 Fehler, 0 Warnungen |
| `python scripts/leak_check.py` | 0 Treffer, 147 private Sperrbegriffe geprüft |
| Python 3.12, Schnittstellen- und Nachtragstests | 10 bestanden |
| Python 3.12, Syntax aller acht Python-Dateien | gültig |

Der CLI-Test des Abgleichs erzeugt aus erfundenen CSV-Inhalten genau einen sicheren,
einen unsicheren und einen fehlerhaften Fall. Alle drei Laufzeit-CSV-Dateien haben den
korrekten Kopf und Inhalt. Wiederholung liefert dieselben Bytes ohne zusätzliche Zeilen.
Der Monats-CLI-Test prüft erfolgreichen Bericht, Wiederholung und Sperre nach geändertem
Vollständigkeitsnachweis. Testartefakte entstehen ausschließlich in pytest-Temporärordnern.

Der vollständige Lauf unter Python 3.12 wurde versucht, scheitert aber schon beim Import
des gemeinsamen Profilmoduls: Die bestehende Umgebung enthält eine für Python 3.14
gebaute `rpds`-Erweiterung. Deshalb kein vollständiger funktionaler 3.12-Testnachweis.
Es wurden weder Systempakete installiert noch gemeinsame Abhängigkeiten geändert.

## Bewusst nicht übernommen

- Private Namen, Kennungen, GUIDs, Nummern, Belegbeträge, Konten, Feed-Startdaten,
  feste Client-Versionen und lokale Quellpfade.
- Fuzzy-Partnervergleich, großzügigere Kartendatumsfenster, Gebührenaddition,
  Währungsumrechnung, Sammel-/Teilzahlungen und automatische Korrektur von Stornos.
  Diese Fälle bleiben offen und sind nicht als Toleranzvorschlag implementiert.
- Widersprüchliche ältere Quellhinweise zum Vorabsetzen einzelner Statusfelder.
  Maßgeblich ist der beauftragte kombinierte Ablauf mit anschließender Zustandsprüfung.
- Ältere Empfehlung, Fremdwährungsrechnungen mit Bankabgang einschließlich Entgelt
  zu erfassen. Der Nachtrag erhält Originalbetrag und Originalwährung gemäß neueren
  Erfassungsbeobachtungen; Umrechnung ist ein gesonderter Prüffall.
- Private Belegsuchmaschinen, PDF-/OCR-Pipelines, Mail-/Drive-/CRM-Anbindungen,
  Finanzgedächtnis, automatische Eigenbelege und Versandabläufe.
- DATEV-Schreibtransport. Die Skripte besitzen keine Netzwerkfunktion; die Skills
  erklären den separat autorisierten Browserweg mit `--ausführen`-Schranke.
- Gesetzliche Fristen- oder Steuerberechnung. Die enthaltenen Frische- und
  Matchingregeln sind technische Arbeitsregeln, keine steuerrechtlichen Aussagen.

## Offene Punkte und gemeinsame Dateien

- Keine Änderung an gemeinsamen Dateien erforderlich. Für vollständige 3.12-Abnahme
  wird eine passende Testumgebung mit den bestehenden Projektabhängigkeiten benötigt.
- Browser-Sichtprüfung und echte Sitzungstests ausdrücklich nicht ausgeführt;
  zuständig ist die steuernde Sitzung. Die Dienstbeispiele sind keine aktuelle API-Zusage.
- Der aktuelle Worktree enthält noch kein `steuerpaket-de`. Das Modul dokumentiert
  dessen spätere Übergabe; es simuliert keinen erfolgreichen Paketbau.
- Keine privaten Eingabedateien oder fehlenden Fallwerte erfunden. Alle Testfälle sind
  ausdrücklich künstlich. Sämtliche genannten Quellarten waren vorhanden.
- gbrain war in dieser Sitzung nicht verfügbar; lokale Vorgaben und die benannten
  Quelldateien wurden verwendet, keine zusätzliche Aktualitätsprüfung des Wissensspeichers.

Der vorgeschriebene Abschluss-Check wurde ausgeführt. OFFEN: die vier uncommitteten
Modulordner, ausdrücklich so beauftragt. UNGEPRÜFT: CI/Remote-Status und ein bestehender
Kickoff zu Schritt 2 außerhalb dieses Auftrags. Fetch und Remote-Abfragen waren beim
Check technisch gesperrt. Kein Commit, Merge, Aufräumen fremder Arbeit oder Änderung
der zentralen Regeln vorgenommen. Die lokale Regelprüfung war erfolgreich.
