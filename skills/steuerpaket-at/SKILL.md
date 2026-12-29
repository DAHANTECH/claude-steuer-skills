---
name: steuerpaket-at
description: "Österreichische UVA, U30, FinanzOnline, Steuerpaket AT oder österreichische Umsatzsteuer-Voranmeldung vorbereiten. Nur mit Sitz AT oder Auslandsregistrierung AT, bis Prüfansicht; Nutzer sendet selbst."
---

# Österreichische Umsatzsteuer-Voranmeldung

## Wann verwenden

Für die unten begrenzten U30-Standardfälle 2026. Aktiv nur, wenn `firma.sitzland: AT` oder
`verkauf.auslandsregistrierungen` den Eintrag `AT` enthält. Eine österreichische Lieferadresse
allein aktiviert das Modul nicht.

## Voraussetzungen je Ausbaustufe

- **Stufe 1:** Profil, geprüfte U30-Kennzahlen und Belege; FinanzOnline von Hand befüllen.
- **Stufe 2:** Python 3.12 samt Projektabhängigkeiten, `scripts/uva_at.py` für Gegenrechnung
  und lokale Eintragungsliste. Kein FinanzOnline-XML-Export und keine Portalautomatisierung.
- Vorsteuer und Umsatzabgrenzung müssen ermittelt sein; eine fehlende Eingangsseite darf
  nicht als null ausgegeben werden.

## Einrichtung Schritt für Schritt

1. Kernprofil und Registrierung prüfen, private Datenwurzel über `STEUER_SKILLS_DATEN`,
   Profil über `STEUER_SKILLS_PROFIL` oder `--profil` festlegen.
2. Bei Sitz AT stammen Steuernummer, Finanzamt und Turnus aus `firma.steuernummer`,
   `firma.finanzamt`, `steuer.ustva_turnus`. Steuernummer: neun Ziffern ohne Trennzeichen.
3. Bei Sitz DE und Registrierung AT unter `module.steuerpaket-at` die **österreichischen**
   Felder `steuernummer`, `finanzamt`, `turnus` (`monatlich` oder `vierteljährlich`) angeben.
   Nicht die deutschen Stammdaten übernehmen. `profil.schema.json` prüft die Einstellungen;
   die Musterfirma besitzt keine AT-Registrierung, deshalb enthält `beispiel.yaml` nur `{}`.
4. Nutzer richtet FinanzOnline-Zugang ein und hält Zugangsdaten im eigenen Secret-Speicher.
   Anmeldung durch den Nutzer. Keine Zugangsdaten im Profil/Repo oder Chat; spätere
   Integrationen nur über Nutzer-Secrets/Umgebungsvariablen. Das Skript braucht keinen Zugang.
5. Separate Eingabe in `daten_pfad('steuerpaket-at', <zeitraum>, 'kennzahlen.json')` erstellen.
   Deutsche Kennzahlen niemals dafür umbenennen oder wiederverwenden.

Erfundenes Beispiel:

```json
{
  "zeitraum": "2026-Q3",
  "abgrenzung_geprüft": true,
  "kennzahlen": {
    "000": "1800.00", "011": "300.00", "017": "200.00",
    "022": "1000.00", "029": "200.00", "006": "100.00",
    "060": "50.00", "095": "183.00"
  }
}
```

Alle acht Kennzahlen sind Pflicht, auch bei tatsächlicher Null. Werte als EUR-Dezimaltexte
mit zwei Stellen, führende Nullen der Kennzahlnummern erhalten. AT-Bemessungsgrundlagen
behalten Cent. `abgrenzung_geprüft` bestätigt eine belegte Prüfung, ersetzt sie aber nicht.

| Kennzahl | Inhalt im unterstützten Umfang | Fundstelle |
|---|---|---|
| 000 | Gesamtbemessungsgrundlage, hier Summe 011 + 017 + 022 + 029 + 006 | U30, § 1 Abs. 1 Z 1 und § 4 UStG 1994 |
| 011 | Steuerfreie Ausfuhr mit Nachweis | § 6 Abs. 1 Z 1 i.V.m. § 7 UStG 1994 |
| 017 | Steuerfreie innergemeinschaftliche Lieferungen mit Nachweisen | Art. 6 Abs. 1 und Art. 7 Binnenmarktregelung |
| 022 | **Bemessungsgrundlage**, nicht Steuer, zum Satz 20 % | § 10 Abs. 1 UStG 1994 |
| 029 | Bemessungsgrundlage zum Satz 10 % | § 10 Abs. 2 UStG 1994 |
| 006 | Bemessungsgrundlage zum Satz 13 % | § 10 Abs. 3 UStG 1994 |
| 060 | Abzugsfähige Vorsteuer, Steuerbetrag | § 12 UStG 1994 |
| 095 | Vorauszahlung bzw. negativer Überschuss | §§ 20, 21 UStG 1994 |

Die private Quelle bezeichnete Kz 022 teilweise als Ausgangssteuer. Diese Bezeichnung wird
nicht übernommen: Das U30-Feld enthält die Bemessungsgrundlage; die zugehörige Steuer wird
separat ausgewiesen. Im Standardfall: `095 = 022 × 20 % + 029 × 10 % + 006 × 13 % − 060`.
Je Steuersatz kaufmännisch auf Cent runden, danach addieren; unabhängigen Sollwert 095 vergleichen.

## Ablauf

1. `python "${CLAUDE_SKILL_DIR}/scripts/uva_at.py" --zeitraum 2026-Q3` prüft nur; jede fehlende Angabe führt zum
   ABBRUCH ohne neue Datei. Mit `--ausführen` entsteht ausschließlich
   `daten_pfad('steuerpaket-at', <zeitraum>, 'entwurf', 'eintragung.json')`.
   Bestehender Entwurfsordner wird nicht überschrieben.
2. Nachweise und unabhängige Zweitberechnung abgleichen. Vorsteuer aus allen berechtigten
   Rechnungen prüfen, keine Lieferantenpauschale und keine Ableitung aus unbekanntem Brutto.
   Ausfuhranmeldung allein ist kein Ausgangsnachweis. USt-IdNr. und Gelangen bei igL prüfen.
3. Lieferort und tatsächliche Versandherkunft je Position prüfen: DE nach AT an Verbraucher
   kann deutsches OSS sein, AT nach AT eine österreichische Inlandsleistung. Auslandskunden
   und AT-Versand bestimmen nicht allein alle Rechtsfolgen; Reihengeschäfte gesondert klären.
   Dieselben Positionen nicht in DE-UVA, OSS und AT-UVA doppelt erfassen.
4. Ohne ausdrücklich beauftragten Portal-Ausführungsmodus (`--ausführen`) nur Anleitung.
   Nutzer meldet sich in [FinanzOnline](https://finanzonline.bmf.gv.at/) an.
5. Steuerkonto und bereits eingereichte Voranmeldungen prüfen. Umsatzsteuervoranmeldung/U30,
   Jahr und Zeitraum wählen; aktuelle Formularfassung lesen. Werte nach Kennzahl eintragen,
   nicht anhand einer alten Zeilennummer. Zusätzliche befüllte Felder ausschließen.
6. Alle Kennzahlen, Steuer je Satz, Finanzamt, Steuernummer und Kz 095 zurücklesen und mit
   der Liste vergleichen. Prüfung/Zusammenfassung öffnen; genaue Beschriftung in der aktuellen
   Sitzung feststellen. Bei Abweichung stoppen. **Nutzer klickt selbst die endgültige Übermittlung.**
7. Bestätigung und endgültige Liste unter `daten_pfad('steuerpaket-at', <zeitraum>, 'abgabe')`
   sichern. Eingangszeit und Referenz nur aus dem Portal übernehmen. Zahlung durch Nutzer,
   getrennt vom Abgabestatus dokumentieren.

### Frist und Turnus

UVA und Zahlung grundsätzlich zum 15. des zweitfolgenden Monats (§ 21 Abs. 1 UStG 1994);
bei Quartal entsprechend Mai/August/November/Februar. `grundfrist` im Bericht enthält noch
keine Anpassung nach § 108 BAO, diese anhand des österreichischen Kalenders prüfen.
Quartal bei Vorjahresumsätzen bis 100.000 EUR nach § 21 Abs. 2, Monatswahl und Befreiungen
separat prüfen. Weder Sitz DE noch der deutsche Meldeturnus bestimmen den österreichischen Turnus.

## Grenzen

Bewusst nur die acht Kennzahlen. Eigenverbrauch, Reverse Charge, Erwerbe, besondere
Vorsteuerkorrekturen, negative Einzelkennzahlen und andere U30-Felder werden gesperrt.
Seit **1. Juli 2026** gilt außerdem 4,9 % für bestimmte Nahrungsmittel (§ 10 Abs. 1a,
§ 28 Abs. 69, BGBl. I Nr. 37/2026). Diese Fälle sind **nicht unterstützt**, einschließlich
zusätzlicher Kennzahlen wie 124/125; aktuelle U30-Zuordnung vor einer Erweiterung prüfen.
Sie dürfen niemals in 10 % oder 20 % umgerechnet werden, um den Export zu ermöglichen.

Die amtliche U30/U30a-Downloadquelle war bei der Recherche nicht direkt abrufbar. Die
Standardkennzahlen wurden mit der lokalen Quelle und indexierten Formularangaben abgeglichen;
**aktuelle Formularfassung und Portalzuordnung bleiben vor echter Abgabe zu prüfen**.
Sichtprüfung übernimmt die steuernde Sitzung. Keine Behauptung vollständiger U30-Abdeckung.

## Fundstellen

Stand: **29.12.2026**.

- [BMF: U30 2026](https://service.bmf.gv.at/service/anwend/formulare/show_det.asp?MIdVal=47086&STyp=&Typ=SD&s=U+30),
  [BMF: U30a 2026](https://service.bmf.gv.at/service/anwend/formulare/show_det.asp?MIdVal=47096&STyp=&Typ=SD&s=U+30).
- [RIS: UStG 1994](https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=10004873),
  insbesondere §§ 6, 7, 10, 12, 20, 21 und Binnenmarktregelung Art. 6/7.
- [BGBl. I Nr. 37/2026](https://www.ris.bka.gv.at/Dokumente/BgblAuth/BGBLA_2026_I_37/BGBLA_2026_I_37.html).
- [Amtliches Unternehmensserviceportal: UVA-Fristen](https://www.usp.gv.at/themen/steuern-finanzen/umsatzsteuer-ueberblick/umsatzsteuervoranmeldung-und-umsatzsteuererklaerung.html).
- Herkunft: private Vorlage `buchh-steuerpaket-at` und deren AT-Rechner, ohne Lieferantenfilter,
  produktabhängige Versandannahmen, private Daten oder Kanzleiversand.
