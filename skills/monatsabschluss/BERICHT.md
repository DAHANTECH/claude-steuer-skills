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

## Nachtrag: P2-Korrekturen zum Review von `2d7ceab`

Beide Befunde sind am Code bestätigt, kein Fehlbefund. Nur P2-1 und P2-2 wurden
bearbeitet; die P3-Befunde bleiben außerhalb dieses Auftrags.

- P2-1: In `abgleich.py` prüft `verletzungen` bestehende Verknüpfungen nur auf
  Betrag, Währung und Zahlungsrichtung. `abgleichen` sucht dafür ausschließlich
  den bereits verknüpften Beleg. Gegenseitige Verknüpfung und Mehrfachverwendung
  bleiben geprüft, einschließlich mehrerer Belege mit demselben Umsatzverweis.
  Neue Vorschläge müssen weiterhin sämtliche strengen Regeln erfüllen.
  `abschluss.py` kann unverändert den Status `BEREITS_ZUGEORDNET` auswerten.
- P2-2: Bei Hinweisen entscheidet die kleinste Zahl verletzter Regeln:
  eine bleibt in `unsichere_faelle`, mehrere ergeben `FEHLER` in `fehler`.
  Ohne Hinweis bleibt es bei `KEIN_TREFFER`.
- Je Befund genau ein neuer Test in `test_abgleich.py`: bestehende Zuordnung
  trotz abweichendem Datum, Partner und Verwendungszweck samt Schutzfällen;
  Listeneinteilung nach bestem Hinweis mit einer, mehreren oder ohne Fundstelle.
  Beide Tests schlugen vor der Korrektur fehl und bestehen danach.

Prüfungen mit der vorhandenen Projektumgebung, ohne Bytecode und pytest-Cache:
Modul-Gate 63 bestanden, gesamte Testsuite 91 bestanden, Musterprofil 0 Fehler
und 0 Warnungen, Leak-Check 0 Treffer. `git diff --check` ohne Befund.
Keine gemeinsamen Dateien geändert und kein Commit erstellt.

Abschluss-Check ausgeführt: OFFEN sind die beauftragten uncommitteten Änderungen
und der bereits vorhandene, nicht nach `origin/main` übernommene Commit `2d7ceab`.
Commit und Merge sind nicht Bestandteil dieses Auftrags. UNGEPRÜFT bleiben
Remote-CI und der fremde Kickoff zu Schritt 2; Fetch und Remote-Abfragen wurden
für den Check technisch gesperrt. Regelprüfung erfolgreich. gbrain ist nicht
verfügbar; lokale Vorgaben und Originalquellen wurden gelesen, eine zusätzliche
Aktualitätsprüfung über gbrain war nicht möglich. Kein Handlungsbedarf
innerhalb dieses Korrekturauftrags.

## Nachtrag: P2-Korrekturen zum Review von `2d7ceab`, `159df4d`

Beide P2-Befunde bestätigt und behoben, keine Fehlbefunde:

- P2-1: `schnittstelle.py`, `ermitteln()` wertet nur POST an `/services/Ajax`
  mit XML-Inhalt aus. GET, leere Bodies und Bin-Formular-POST bleiben unberücksichtigt.
  `xml()` übersetzt Parserfehler in `ValueError`. Der neue Test
  `test_gemischter_mitschnitt_und_ungültiges_xml` prüft den gemischten Mitschnitt
  und den kontrollierten Fehler bei beschädigtem XML. Die vorhandene HAR-Testvorlage
  enthält jetzt die HTTP-Methode POST.
- P2-2: `abgleich.py`, `validiere()` trennt erst nach den Strukturprüfungen Belege
  ohne Rechnungsnummer oder mit negativem Betrag als `NICHT_ABGLEICHBAR` ab.
  `abgleichen()` meldet sie weiterhin in `fehler.csv`, ohne andere Treffer zu sperren.
  Doppelte IDs, ungültiges Datum, Betrag oder Währung bleiben globale Sperren.
  `abschluss.py`, `abschließen()` liefert einen Bericht mit gültigen Zuordnungen
  und der zusätzlichen Liste samt Zähler `nicht_abgleichbar`, statt abzubrechen.
  Diese offenen Prüffälle verhindern weiterhin die Übergabefreigabe; alle Belege
  bleiben in der Vollständigkeitszählung. Der neue Test
  `test_nicht_abgleichbare_belege_sperren_nur_ihre_fälle` prüft beide Module,
  beide Sonderfälle und die vier genannten strukturellen Sperren.

Je Befund genau ein neuer Test; beide scheiterten vor der Codekorrektur und bestehen
danach. Mit der vorhandenen Projektumgebung unter Python 3.14.3, ohne Bytecode und
pytest-Cache: Modul-Gate 65 bestanden, gesamte Suite 93 bestanden, Musterprofil
0 Fehler und 0 Warnungen, Leak-Check 0 Treffer bei 147 privaten Sperrbegriffen.
`git diff --check` ohne Befund. Keine neue vollständige Python-3.12-Prüfung.

P3 unverändert. Keine gemeinsamen Dateien geändert, keine zusätzliche Quelllogik
übernommen und keine Wünsche an gemeinsame Dateien. Kein Commit, neuer Branch oder
Worktree. gbrain-Suche nicht verfügbar; lokale Vorgaben und Originalauftrag gelesen,
keine zusätzliche Aktualitätsprüfung über gbrain.

Abschluss-Check ausgeführt: OFFEN sind die beauftragten uncommitteten Änderungen
und die beiden vorhandenen, nicht nach `origin/main` übernommenen Feature-Commits.
Commit und Merge sind ausdrücklich nicht beauftragt. UNGEPRÜFT bleiben Remote-CI
und der fremde Kickoff zu Schritt 2; Fetch und Remote-Abfragen waren technisch
gesperrt. Regelprüfung erfolgreich. Kein Handlungsbedarf im Korrekturauftrag.


## Nachtrag: Schritt 4, Runde 2, fünf Reviewpunkte

Prüfzeit: 2026-12-29T19:25:31.756354+00:00.
Dieser Nachtrag ersetzt für die fünf beauftragten Befunde die früheren offenen
P2-/P3-Aussagen. Änderungen ausschließlich in den vier freigegebenen Modulordnern,
weiter auf `feature/datev`, kein Commit und kein weiterer Worktree.

### Behoben

- Nummernlose Bons bleiben für bestehende Verknüpfungen verfügbar. Neue Vorschläge
  bleiben ausgeschlossen. Korrekt gegenseitig verknüpfte Bons erscheinen weder als
  Fehler in der CSV noch als nicht abgleichbarer Fall im Monatsbericht. Betrag,
  Währung, Richtung, Verknüpfungskonflikte und Mehrfachverwendung bleiben geprüft.
- Nicht abgleichbare Belege sperren nur bei Belegdatum im Monat oder Umsatzverweis
  auf eine Monatsbewegung. Andere Monate bleiben ohne diese Sperre. Vollständigkeit
  wird weiterhin über den gesamten gelieferten Belegbestand geprüft.
- Vor jedem Monatslauf wird ein vorhandener Bericht als `*.veraltet.json` gesichert.
  Bei fehlenden oder ungültigen Eingaben bleibt daher kein alter aktueller Bericht.
  Neue Berichte enthalten `erstellt` mit UTC-Zeit und `nachweis.stand`, auch bei Sperre.
- Vor jedem Abgleichslauf werden alte Listen als `*.veraltet.csv` gesichert.
  Bestehende Sicherungen bleiben erhalten; zusätzliche erhalten eine laufende Nummer.
  Ausgabepfade, die zugleich Eingaben sind, werden vor dem Umbenennen abgelehnt.
- Sonderfallregeln erlauben genau einen festen Verwendungszweck oder das optionale
  `verwendungszweck_muster`. Schema und Laufzeit prüfen Form und Regex-Syntax;
  `re.fullmatch` erzwingt vollständige Treffer auch bei Regex-Alternativen.
  Partner, Währung, Richtung, Nachweis und Konfliktprüfung bleiben erforderlich.
- Alle vier SKILL.md aktualisiert, einschließlich Warnung vor zu breiten und
  aufwendig auswertbaren Mustern sowie Umgang mit alten Ausgaben.

### Prüfungen

Vor der Umsetzung zeigten die erweiterten Tests 16 Fehlschläge und 57 bestandene
Fälle. Nach der Umsetzung und ergänzenden Schutztests aus der Worktree-Wurzel,
mit dem Interpreter der vorhandenen Projektumgebung, ohne Bytecode und pytest-Cache:

- `python -m pytest -q -p no:cacheprovider`: 155 bestanden.
- `python scripts/profil.py --musterfirma`: 0 Fehler, 0 Warnungen.
- `python scripts/leak_check.py`: 0 Treffer bei 147 privaten Sperrbegriffen.
- `git diff --check`: ohne Befund.

Geprüft sind auch die tatsächliche leere Fehler-CSV für einen verknüpften Bon,
Nachbarmonate, Monatsbezug über Umsatz-ID, wechselnde Steuerzeiträume und
Auszahlungskennungen, unpassende Zwecke/Partner/Währungen/Richtungen, ungültige
Muster, mehrdeutige Regeln, wiederholte Sicherungen und Abbruch nach einem vorher
erfolgreichen Monatslauf. Testdaten sind erfunden und Dateien entstehen nur temporär.
Kein neuer vollständiger Python-3.12-Nachweis; getestet mit der vorhandenen Umgebung.

### Grenzen und Übergabe

Keine zusätzliche private Quelllogik übernommen. Toleranzabgleich, Sammelzahlungen,
Währungsumrechnung, Steuerberechnung und DATEV-Schreibtransport bleiben bewusst
außerhalb der Änderung. Keine Wünsche an gemeinsame Dateien, keine offenen
Funktionspunkte aus diesem Auftrag. Keine Browserprüfung; diese übernimmt wie
beauftragt die steuernde Sitzung. gbrain war nicht verfügbar; lokale Vorgaben und
Projektdateien bilden die Grundlage, ohne zusätzliche gbrain-Aktualitätsprüfung.

Abschluss-Check ausgeführt: OFFEN sind die beauftragten uncommitteten Änderungen
und vier bereits vorhandene Feature-Commits gegenüber `origin/main`. Commit und
Merge sind nicht beauftragt. UNGEPRÜFT sind Remote-CI und der fremde Kickoff zu
Schritt 2. Fetch und Remote-Abfragen waren beim Check technisch gesperrt, die
lokale Regelprüfung war erfolgreich. Keine fremden Dateien aufgeräumt.
