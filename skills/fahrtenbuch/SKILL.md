---
name: fahrtenbuch
description: "Driversnote-Export und Fahrtenbuch für die Steuer aufbereiten: betriebliche und private Fahrten, Kilometerpauschale, Firmenwagen, Monatskilometer, Jahreskilometer, Eigenbeleg und Lücken prüfen."
---

# Wann verwenden

Wenn ein Nutzer einen Driversnote-Fahrtenbericht für die deutsche Steuer aufbereiten möchte.
`scripts/driversnote.py` erzeugt eine JSON-Arbeitsunterlage mit Fahrten, Monats- und Jahressummen,
Prüfhinweisen und bei Privatwagen Eigenbeleg-Entwürfen. Es versendet und bucht nichts.
Firmen- und Fahrzeugbezug kommen ausschließlich aus dem Profil. Nur Pkw werden unterstützt.

## Voraussetzungen je Ausbaustufe

**Stufe 1, von Hand:** Driversnote-Export, Firmenprofil und Originalaufzeichnungen bereithalten.
Fahrten nach Zweck zuordnen und je Monat sowie Jahr summieren. Beim Privat-Pkw betriebliche
Auswärtskilometer mit 0,30 EUR multiplizieren. Arbeitswege separat behandeln. Beim Firmenwagen
belegte Jahreskosten anhand aller Jahreskilometer aufteilen. Unklare Angaben zuerst klären.

**Stufe 2, automatisch:** Python 3.12, Projektabhängigkeiten pyyaml, jsonschema und openpyxl.
Ein XLSX-Export mit genau einem Fahrtenblatt für genau ein Fahrzeug, im Datenordner des Nutzers.
Keine Zugangsdaten nötig. Der Nutzer exportiert selbst aus Driversnote. Für spätere Integrationen
eigene Zugangsdaten nur als Umgebungsvariable oder Secret anlegen, niemals im Profil oder Repository.

## Einrichtung Schritt für Schritt

1. Eigenes Profil mit dem gemeinsamen Profilwerkzeug einrichten. `firma.sitzland: DE`,
   `systeme.fahrtenbuch: driversnote` und den tatsächlichen Wert von `systeme.fahrzeug` prüfen.
   Ein als privat bezeichnetes Fahrzeug kann steuerlich Betriebsvermögen sein; Zuordnung vorab
   anhand der Nutzung und des Anlagenverzeichnisses prüfen, nicht vom Skript ableiten lassen.
2. Inhalt von `beispiel.yaml` unter `module.fahrtenbuch` übernehmen, Fahrzeugkennung ersetzen.
   `fahrzeugart: pkw` ist verpflichtend, weil die Pauschale nicht für alle Verkehrsmittel gilt.
3. Driversnote-XLSX unter `daten_pfad()` ablegen, etwa `fahrten/export.xlsx`.
   `STEUER_SKILLS_DATEN` legt den Datenordner fest, sonst gilt `data` im Projekt.
   Der Profilpfad kommt aus `--profil`, `STEUER_SKILLS_PROFIL` oder `profil_pfad()`.
   Absolute Datenpfade, `..` und Symlinks nach außen werden abgewiesen.
4. Exportzeitraum ausdrücklich aus dem Bericht übernehmen, nicht aus vorhandenen Fahrten schätzen.
   Export auf das im Profil benannte Fahrzeug begrenzen. Falls eine Spalte `Fahrzeug` vorliegt,
   muss deren Inhalt zur Profilkennung passen. Ohne diese Spalte ist die Zuordnung manuell zu prüfen.
5. Bei Firmenwagen zusätzlich Kosten-JSON anlegen: je ausgewertetem Jahr die Schlüssel
   `gesamtkosten`, `km_start`, `km_ende`, als nichtnegative Dezimalwerte. Formbeispiel:
   `{"2026": {"gesamtkosten": "1200.00", "km_start": "10000", "km_ende": "14000"}}`.
   Diese Werte sind erfunden, durch belegte Werte ersetzen. Kosten müssen für die Fahrtenbuchmethode
   steuerlich aufbereitet sein, einschließlich zutreffender AfA und Behandlung der Umsatzsteuer.
   Kaufpreis ist keine Jahres-AfA. Sonderregeln etwa für Elektrofahrzeuge gesondert prüfen.
   Der Lauf verlangt volle Kalenderjahre und `--vollständig` als Bestätigung sämtlicher Fahrten
   einschließlich Privatfahrten. Jahreskilometer müssen zur Differenz der Kilometerstände passen.

## Ablauf

1. Unterstützte Exportköpfe sind `Datum`, `Von`, `Nach` (auch `Ziel`), `Zweck`, `Strecke`
   (auch `Strecke (km)` oder `km`), `Typ` (auch `Klassifikation` oder `Klassifizierung`).
   Alternativ `Start`, `Stopp` (auch `Stop` oder `Ende`), `Von`, `Nach`, `Zweck`, `Aktivität`,
   `Notiz`, `Strecke`. Im zweiten Format trägt `Start` das Datum. Excel-Datumszahlen und echte
   Datumszellen werden unterstützt, ebenso ISO-Daten, `TT.MM.JJJJ` und `TT/MM/JJJJ`.
   Textzeiten sind ISO oder `HH:MM`; eine Nachtfahrt braucht ein ausdrückliches Enddatum.
   Optional: `Kilometerstand Start`, `Kilometerstand Ende`, `Fahrzeug`.
   Leere Zeilen und Vorspann vor dem Kopf sind erlaubt; unbekannte Zeilen danach führen zum Abbruch.
   Eine Summenzeile beginnt in der ersten Spalte mit `Gesamt`, `Gesamtsumme` oder `Total`.
   Formelzellen, mehrere Fahrtenblätter und mehrdeutige Köpfe werden abgewiesen.
2. `Typ` bestimmt die Zuordnung; ohne diese Spalte gilt `Zweck`. Erkannt werden `betrieblich`,
   `geschäftlich`, `business`, `privat`, `private` sowie `Arbeitsweg`, `Pendeln`,
   `Wohnung-Betriebsstätte`, `commute`. Alles andere bleibt ungeklärt. Ein Arbeitsweg im Zweck
   überschreibt eine betriebliche Klassifikation. Freitext wird nicht als Rechtsbeweis interpretiert.
   Jede betriebliche Fahrt braucht Start, Ziel und einen konkreten Anlass in Zweck, Aktivität oder Notiz.
3. Vom Skill-Ordner aus zuerst Probelauf, mit eigenen Zeiträumen und Dateinamen:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/driversnote.py" fahrten/export.xlsx --von 2026-01-01 --bis 2026-12-31 --ziel fahrten/auswertung.json
   ```

   Bei Firmenwagen ergänzen: `--kosten fahrten/jahreskosten.json --vollständig`.
   Erst mit `--ausführen` wird dieselbe Arbeitsunterlage als Datei gespeichert.
   Ein vorhandenes Ziel wird nie überschrieben. Ohne gültige Pflichtangaben entsteht keine Datei.
   Exit 0: Entwurf erzeugt/geprüft, Exit 1: Eingabefehler, Exit 2: Prüfprobleme mit gesperrten Beträgen.
4. Hinweise prüfen: fehlende Monate sind mögliche Lücken, keine bewiesenen Fehlfahrten.
   Kilometerstandsprünge, Abweichungen zur Berichtssumme über 0,05 km, überlappende Zeiten,
   mögliche Doppelfahrten, ungeklärte Zuordnung und Arbeitswege sperren **alle** Beträge.
   Rohkilometer bleiben einschließlich möglicher Dubletten sichtbar; keine automatische Entfernung.
   Nullstrecken, mehr als 1200 km je Fahrt oder mehr als 160 km/h Durchschnitt lösen ebenfalls eine
   Sperre aus. Diese Grenzen sind Prüfschwellwerte, keine gesetzlichen Grenzwerte.
5. Eigenbelege erst nach Abgleich mit Originalen fertigstellen: Anlass, Fahrtenzeilen, Zeitraum,
   Aussteller, Fahrzeug, Kilometer, Satz und Betrag sind enthalten; tatsächliches Belegdatum und
   Bestätigung bleiben absichtlich leer. Kein Vorsteuerabzug aus der Kilometerpauschale.
   Fehlende Originalfahrten nicht nachträglich erfinden. Neue Exportfassung unter neuem Ziel auswerten.
6. Je Monat wird auf Cent kaufmännisch gerundet, das Jahr separat aus ungerundeten Kilometern.
   Eine Centdifferenz zur Summe gerundeter Monate ist möglich und manuell abzugleichen.
   Beim Firmenwagen gilt für jeden Monat der **Jahreskostensatz**, nicht der jeweilige Monatsanteil.
   `betrag_betrieblich` und `privatnutzungswert` sind Kostenaufteilungen. Sie sind keine zusätzlichen
   Betriebsausgaben neben bereits gebuchten Fahrzeugkosten. Firmenwagen erzeugen deshalb keinen
   Kilometerpauschalen-Eigenbeleg. Privatnutzungswert und etwaige Umsatzsteuer getrennt behandeln.

## Grenzen

- Ein Export ersetzt kein zeitnahes, vollständiges, geschlossenes und gegen unbemerkte Änderungen
  gesichertes Fahrtenbuch. Änderungsverlauf, Originalbelege und Jahresrandstände manuell prüfen.
  Fehlende Zeiten oder Kilometerstände erzeugen Hinweise; ihre Abwesenheit beweist keine Lückenfreiheit.
- Bei Firmenwagen sind unterjährige Fahrzeugwechsel, Arbeitswege, Familienheimfahrten und
  Arbeitnehmerüberlassung nicht abschließend abgedeckt. Bei Arbeitnehmern gilt zusätzlich § 8 Abs. 2 EStG.
  Keine automatische Buchung oder Erklärung aus dieser Kostenaufteilung erstellen.
- Privatwagenpauschale gilt für betriebliche Auswärtsfahrten. Wege Wohnung-Betriebsstätte unterliegen
  § 4 Abs. 5 Satz 1 Nr. 6 EStG; sie werden hier nicht mit 0,30 EUR je gefahrenem Kilometer abgerechnet.
  Doppelte Erstattung, gleichzeitiger Ansatz tatsächlicher laufender Pkw-Kosten und Pauschale vermeiden.
- Keine PDF-/OCR-Analyse, keine Tankbelegzuordnung, keine Drive-/DATEV-Automatik und keine Erkennung
  mehrerer Fahrzeuge aus Freitext. Ein Fahrzeug je Lauf. Österreichische Profile werden abgewiesen:
  österreichisches Kilometergeld ist eine eigene Regel, kein deutscher Pauschalensatz.
- Stand ist keine Freigabe für beliebige Jahre: für den tatsächlichen Zeitraum Fundstellen und
  historische Anwendungsregeln vor Benutzung prüfen. Das Skript berechnet keine Steuerersparnis.

## Fundstellen

Prüfstand **29.12.2026**, deutsche Regeln; Links auf amtliche Quellen. Vor Verwendung für ein anderes
Jahr dessen Fassung und Anwendungsregeln prüfen.

- [§ 9 Abs. 1 Satz 3 Nr. 4a EStG](https://www.gesetze-im-internet.de/estg/__9.html)
  und [R 9.5 LStR, LStH 2026](https://gewsth.bundesfinanzministerium.de/lsth/2026/A-Einkommensteuergesetz/II-Einkommen-2-24b/4-Ueberschuss-d-Einnahmen-ueber-die-Werbungsk-8-9a/Paragraf-9/paragraf-9.html): Reisefahrtkosten.
- [§ 5 Abs. 2 BRKG](https://www.gesetze-im-internet.de/brkg_2005/__5.html): höchster Pkw-Kilometersatz.
  Für Betriebsausgaben Verweis in R 4.12 Abs. 2 EStR und
  [§ 4 Abs. 4 und Abs. 5 Satz 1 Nr. 6 EStG](https://www.gesetze-im-internet.de/estg/__4.html).
  R 4.12 im für das Jahr geltenden amtlichen EStH nochmals prüfen.
- [§ 6 Abs. 1 Nr. 4 Satz 3 EStG](https://www.gesetze-im-internet.de/estg/__6.html):
  tatsächliche Kosten, Belege und ordnungsgemäßes Fahrtenbuch für Privatnutzung.
- [§ 8 Abs. 2 EStG](https://www.gesetze-im-internet.de/estg/__8.html): Arbeitnehmerüberlassung,
  hier keine Lohnabrechnung.

## Übernommene Logik und Prüfung

Übernommen: deutsche Spaltenvarianten, Excel-Zeitwerte, Dezimalkilometer, Berichtssummenabgleich,
Monatsabdeckung. Bewusst weggelassen: PDF-Heuristiken, private Verzeichnisstrukturen, Belegkopien,
automatische Berichtsauswahl und Tankbeleg-Matching. Fehlende Zuordnung wird nicht als betrieblich angenommen.
Tests mit ausschließlich erfundenen Daten liegen in `tests/test_driversnote.py`; Excel entsteht nur
zur Laufzeit im temporären Testordner. Kein Änderungsbedarf an gemeinsamen Dateien.
