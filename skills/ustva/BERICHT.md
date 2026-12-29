# Schritt 5a: Abgabe-Module

Stand: 29.12.2026. Branch `feature/abgaben`, kein Commit, kein weiterer Worktree.
Änderungen ausschließlich unter den fünf beauftragten Modulordnern.

## Gebaut

| Modul | Lieferung |
|---|---|
| [ustva](SKILL.md) | XML-Generator aus der dokumentierten JSON-Übergabe, Profilstammdaten, Pflichtfelder, RC-Paare, centgenaue Kz-83-Gegenrechnung, Prüfbericht, Portalablauf bis Prüfen, Dauerfristverlängerung/Sondervorauszahlung |
| [elster-nachricht](../elster-nachricht/SKILL.md) | Unveränderter Nachrichtentext mit Absender aus Profil, Anlagen-/Wiedervorlageprüfung, lokaler Entwurf, Übergabe an Nutzer auf Prüfansicht |
| [oss](../oss/SKILL.md) | Geprüfte Länder-/Satzliste, Gruppierung und Steuerkontrolle, Nullmeldung nur ausdrücklich, Quartalsfrist, Profilaktivierung, BOP-Ablauf |
| [zm](../zm/SKILL.md) | Aggregation je UID und L/S, Rundung erst nach Summierung, fünf Quartale für Liefergrenze, Monats-/Quartalsvorbereitung, Profilaktivierung und Portalablauf |
| [steuerpaket-at](../steuerpaket-at/SKILL.md) | Registrierungsgate, getrennte AT-Stammdaten, U30-Standardkennzahlen mit Kz-095-Gegenrechnung und FinanzOnline-Ablauf |

Alle Skripte laden Profile über das gemeinsame Profilwerkzeug und speichern nur unter
`daten_pfad()`. Kein Skript enthält einen Netzwerk-, Portal-, Zahlungs- oder Versandaufruf.
Ohne `--ausführen` schreibt ausschließlich der beauftragte UStVA-Generator seine XML und
seinen Prüfbericht; die anderen vier Skripte prüfen nur. Bestehende Ausgabeordner sperren
eine Wiederholung und werden nicht überschrieben. Absenden bleibt immer beim Nutzer.

Schemas nur für tatsächlich benötigte Einstellungen: Berliner Steuernummernkonvertierung
in `ustva` und getrennte AT-Registrierungsdaten in `steuerpaket-at`. Keine `profil_regeln.py`:
Die Ausführungsbedingungen werden bei jedem Lauf geprüft; ein unbenutztes Modul soll keine
zusätzlichen Anforderungen an das Kernprofil stellen.

## Prüfungen

Aus der Worktree-Wurzel, vorhandene Projektumgebung im PATH, Bytecode und pytest-Cache
abgeschaltet, um außerhalb der Modulordner keine Laufartefakte zu erzeugen:

- `python -m pytest -q`: **163 bestanden**.
- `python scripts/profil.py --musterfirma`: **0 Fehler, 0 Warnungen**.
- `python scripts/leak_check.py`: **0 Treffer**, einschließlich 147 privater Sperrbegriffe.
- `git diff --check`: ohne Befund; zusätzlich neue Dateien auf Scope, verbotene Pfade,
  Gedankenstrich und Syntax geprüft.

Die UStVA-Tests erzeugen aus erfundenen Kennzahlen und `lade_musterfirma()` eine vollständige
Datei `voranmeldung.xml` samt Bericht in `tmp_path`, lesen sie wieder ein und prüfen
Namespace, Reihenfolge, Adressfelder, Steuernummer, Zeitraum und Kennzahlen. Weitere Tests
prüfen Nullmeldung, Erstattung, Berichtigung, RC-Centrest, fehlende Eingaben, Pfadmanipulation,
Probelauf, lokale Speicherung und Schutz bestehender Dateien. OSS-/ZM-/AT-Tests verwenden
unabhängig festgelegte Sollwerte und ausschließlich erfundene Daten.

Testlauf mit **Python 3.14.3**. Python-3.12-Syntax aller Modulskripte und Tests wurde zusätzlich
mit `ast.parse(feature_version=(3, 12))` geprüft. Ein Lauf unter Python 3.12 war lokal mangels
passender Testabhängigkeiten nicht möglich; die vorhandene native Abhängigkeit ist für 3.14
gebaut. Keine Abhängigkeiten installiert und keine gemeinsamen Dateien verändert.

## Bewusst weggelassene Quelllogik

- Private Firmen-, Lieferanten-, Produkt-, Kanzlei- und Portalidentitäten sowie lokale Pfade.
- DATEV-Monatsgate, Shop-/Gmail-/HubSpot-Abrufe, Drive-Synchronisierung, Bankzahlungen,
  Kanzleiversand und firmenspezifisches Fristenticket-System. Die Belegprüfungen stehen im Ablauf;
  aus Summenkennzahlen lassen sie sich nicht beweisen und bleiben im Bericht UNGEPRÜFT.
- OSS-/ZM-CSV-Import und Browser-Skripte. Lokale Eintragungslisten plus überprüfbarer Klickweg
  genügen für die beauftragte Vorbereitung; keine ungeprüfte Importschnittstelle behauptet.
- UStVA-Sonderkennzahlen außerhalb der dokumentierten Liste, RC mit anderen Sätzen oder negativen
  Korrekturen, automatische Umrechnung aller Landessteuernummern und komplexe Anschriften.
- OSS-Dienstleistungen, andere Versandländer, Sondergebiete und Berichtigungsautomatik;
  ZM-Dreiecksgeschäftszeilen, Zweimonats-/Jahresmeldungen und automatische UID-Abfrage.
- AT-Sonderfälle außerhalb der acht dokumentierten Kennzahlen, einschließlich der seit Juli
  2026 hinzugekommenen 4,9-%-Fälle. Diese werden nicht in andere Sätze umgedeutet.

Sachliche Korrekturen gegenüber privaten Vorlagen: AT-Kz 022 ist Bemessungsgrundlage, nicht
Steuerbetrag; igL-Perioden richten sich nach den gesetzlichen Rechnungs-/Lieferregeln;
ZM ist nicht pauschal quartalsweise; AT-Vorsteuer wird nicht auf einen Lieferanten begrenzt.
ZM-Berichtigungsfrist: ein Monat nach § 18a Abs. 10, bestätigt durch BZSt-Anleitung. Die
abweichende Dreimonatsangabe in der ELSTER-Hilfe wird ausdrücklich nicht übernommen.

## Offene Nachweise und Übergabe

- **Steuernde Sitzung:** Portal-Sichtprüfung, tatsächlicher XML-Import und Vergleich aller
  Formularwerte. Kein Liveportal wurde geöffnet oder verändert. Ein amtliches XSD lag in
  der Quelle nicht vor; Strukturtests sind kein Nachweis aktueller Portalakzeptanz.
- **Steuernde Sitzung vor AT-Abgabe:** aktuelle U30/U30a-Fassung und Feldzuordnung prüfen.
  Amtliche Downloadseiten waren nicht direkt abrufbar; die Grenze ist im AT-Skill benannt.
- **Integration/CI:** Lauf unter Python 3.12 nachweisen. Lauf unter 3.14 und Syntaxprüfung 3.12
  sind belegt, ein 3.12-Lauf wird nicht als bestanden behauptet.
- **Gemeinsames Wissen:** gbrain-Aufruf wegen Werkzeugfreigabe gesperrt. Lokale Projektvorgaben
  und alle sechs genannten privaten Skills gelesen; kein aktueller gbrain-Abgleich möglich.
- **Abschluss-Check:** ausgeführt. OFFEN betrifft die fünf uncommitteten Modulordner und ist
  durch den ausdrücklichen Auftrag „Nicht committen“ beabsichtigt. Kein Commit/Stage/Merge.
  UNGEPRÜFT: CI nicht abrufbar; lokaler Vergleichsstand `origin/main` sieben Commits voraus;
  vorhandener Fremd-Kickoff `docs/kickoff-schritt-2.md`. Diese Punkte gehören zur steuernden
  Integration. `git fetch` im Check wurde gesperrt, weil es den Git-Bestand außerhalb des
  erlaubten Schreibumfangs ändern würde; kein aktueller Remote-Abgleich behauptet.

## Wünsche an gemeinsame Dateien

Keine gemeinsame Änderung ist für die Module nötig. Die Integration muss den dokumentierten
`steuerpaket/<zeitraum>/kennzahlen.json`-Vertrag beibehalten. OSS und ZM benötigen zusätzliche
Länder-/Empfängerlisten, AT eine getrennte Kennzahlendatei; eine UStVA-Summenliste enthält
keine ausreichenden Angaben dafür. Gegebenenfalls die Module später im zentralen Einstieg
verlinken und den Python-3.12-Testlauf in der gemeinsamen CI nachweisen.
