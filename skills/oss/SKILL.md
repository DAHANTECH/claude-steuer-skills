---
name: oss
description: "OSS-Meldung, One-Stop-Shop, BZSt-Quartalsmeldung oder OSS abgeben: Länder, Sätze und Steuerbeträge vorbereiten und bis Prüfen im BOP führen. Nur bei verkauf.oss; Absenden durch den Nutzer."
---

# OSS-Meldung vorbereiten

## Wann verwenden

Für deutsche OSS-Teilnehmer und geprüfte B2C-Warenlieferungen ab DE in andere EU-Staaten.
Das Skript erstellt eine Eintragungsliste für das Portal. Keine Registrierung und kein Versand.

## Voraussetzungen je Ausbaustufe

- **Stufe 1:** Geprüfte Länder-/Satzliste, Profil und Nutzerzugang zum BZSt-Portal; manuell übertragen.
- **Stufe 2:** Python 3.12 samt Projektabhängigkeiten und `scripts/oss.py` für Gruppierung und Prüfung.
- `verkauf.oss: true`, B2C, Sitz DE, deutsche USt-IdNr. und die Verbrauchsländer im Profil.
  Der Profilhaken ersetzt keinen Nachweis einer wirksamen OSS-Registrierung.

## Einrichtung Schritt für Schritt

1. Gemeinsames Profil prüfen; eigene Pfade über `STEUER_SKILLS_PROFIL` und `STEUER_SKILLS_DATEN`
   setzen. `--profil` überschreibt den Standard aus `profil_pfad()`.
2. Nutzer richtet BOP-Zugang ein, hält Zertifikat und Passwort im eigenen Secret-Speicher und
   meldet sich selbst an. Kein Secret in Profil, Code, Berichte oder Chat. Das Skript benötigt
   keine Zugangsdaten; künftige Integrationen dürfen sie nur aus Nutzer-Secrets/Umgebung beziehen.
3. Registrierung, Lieferorte, Leistungszeitraum, Sondergebiete und Steuersätze anhand der Belege
   prüfen. Satzrecht des jeweiligen Verbrauchslands mit datierter amtlicher Fundstelle nachweisen.
4. Eigene JSON-Länderliste erstellen oder den Abschnitt `oss` in
   `daten_pfad('steuerpaket', <zeitraum>, 'kennzahlen.json')` bereitstellen. DE-Summenkennzahlen
   allein reichen nicht. Aus ihnen niemals eine Länderaufteilung schätzen.

Erfundenes Eingabebeispiel:

```json
{
  "zeitraum": "2026-Q3",
  "abgrenzung_geprüft": true,
  "oss": [{
    "land": "AT", "versandland": "DE", "kundenart": "b2c", "sondergebiet": false,
    "satzart": "STANDARD", "satz": "20.00", "netto": "100.00", "steuer": "20.00",
    "satz_fundstelle": "§ 10 Abs. 1 UStG 1994, Stand 29.12.2026"
  }]
}
```

`abgrenzung_geprüft` bestätigt die zuvor dokumentierte Zuordnung; das Skript kann sie aus
Summen nicht beweisen. `STANDARD` oder `REDUCED`, ISO-Ländercodes, EUR als Dezimaltexte mit
zwei Stellen. Steuer muss je Eingabezeile gleich Netto × Satz, kaufmännisch auf Cent gerundet,
sein. Gruppierung nach Land, Satzart und Satz; Steuerwerte werden summiert. Eine Differenz
zur Steuer auf die Gruppensumme wird separat ausgewiesen und vor Portalübernahme geklärt.
Eine echte Nullmeldung verlangt ausdrücklich `"oss": [], "nullmeldung": true`; niemals eine
fehlende Quelle so ersetzen. Erstattungen/Berichtigungen gehören nicht in diese Standardliste.

## Ablauf

1. `python "${CLAUDE_SKILL_DIR}/scripts/oss.py" --zeitraum 2026-Q3` prüft nur. Mit `--datei eigene-laenderliste.json`
   die eigene Datei verwenden. Fehlende Angaben führen zu ABBRUCH ohne Ausgabe.
2. Nach Prüfung denselben Aufruf mit `--ausführen`: nur lokale Datei
   `daten_pfad('oss', <zeitraum>, 'eintragung.json')`. Bestehender Zielordner wird nicht überschrieben.
3. Belege unabhängig nachrechnen. DE nach AT darf OSS sein; AT nach AT ist kein solcher OSS-Fall.
   B2B, Drittlandsgebiete, unklare Versandherkunft und gemischte Lieferungen zuerst klären.
4. Ohne ausdrücklich beauftragten Portal-Ausführungsmodus (`--ausführen`) nur Anleitung liefern,
   denn auch Entwürfe sind externe Schreibvorgänge. Nutzer meldet sich im BOP an. Übermittelte
   Formulare prüfen, keine doppelte Quartalsmeldung und keine fremden Entwürfe verändern.
5. Über die [amtliche BZSt-Formularweiterleitung](https://online.portal.bzst.de/SharedDocs/ExterneLinks/DE/Leistungsbeschreibung/elster_osseust.html)
   die „Steuererklärung OSS EU-Regelung“ öffnen. Portal und Weiterleitung können sich ändern.
6. Eigene USt-IdNr., Jahr und Quartal eintragen. Im Feld „ohne DE“ nur den Nummernteil aus dem
   Profil verwenden, niemals persönliche Steuer-ID oder Steuernummer. Umsatzmeldung oder
   belegte Nullmeldung bewusst auswählen. Abgabe erst nach Quartalsende.
7. Länder und Sätze aus der Eintragungsliste übertragen. Alle Seiten zurücklesen: Netto,
   Steuer, Satzart, Satz und Gesamtsumme. Kenntnisnahme bestätigen, „Prüfen der Eingaben“.
8. Auf der Prüfansicht stoppen. **Der Nutzer liest und klickt Absenden.**
9. Bestätigung, Ticket, Zeitpunkt und endgültige Eintragungsliste unter
   `daten_pfad('oss', <zeitraum>, 'abgabe')` sichern. Zahlung separat dokumentieren und durch
   den Nutzer ausführen lassen; Kontodaten und Referenz ausschließlich aus aktuellem Portalbeleg.

### Frist

Quartalsmeldung und Zahlung bis zum letzten Tag des Folgemonats (§ 18j Abs. 4 UStG).
Keine Dauerfristverlängerung; Wochenende/Feiertag verschieben die OSS-Frist nicht. Die Liste
nennt Frist und frühesten Abgabetag. Eine gebuchte Belastung beim Nutzer beweist allein keine
fristgerechte Gutschrift beim Empfänger. Registrierung bedeutet auch Nullerklärungen für
umsatzlose Zeiträume. Bereits gemeldete Fehler grundsätzlich in einer späteren Erklärung
berichtigen; den amtlichen Berichtigungsweg gesondert prüfen.

## Grenzen

Keine Shopsuche, keine automatische Klassifizierung, keine feste Steuersatztabelle, keine
CSV-Importbehauptung: Ausgabe ist eine lokale JSON-Eintragungsliste. Dienstleistungen,
Lieferungen aus anderen Abgangsländern, Marktplatzfiktionen, Sondergebiete und Berichtigungen
werden nicht berechnet. Das ist eine begrenzte Vorbereitung, keine vollständige OSS-Engine.
Keine eigenen Moduleinstellungen und keine zusätzliche Profilregel nötig: Zulässigkeit wird
bei jedem Lauf direkt aus dem Kernprofil geprüft. Portal-Sichtprüfung durch die steuernde Sitzung.

## Fundstellen

Stand: **29.12.2026**.

- [§ 18j UStG](https://www.gesetze-im-internet.de/ustg_1980/__18j.html),
  [§ 16 Abs. 1d UStG](https://www.gesetze-im-internet.de/ustg_1980/__16.html).
- [BZSt: Teilnahme, Meldung und Berichtigung](https://online.portal.bzst.de/SharedDocs/Leistungsbeschreibung/DE/besteuerungsverfahren_one-stop-shop_fuer_EU_unternehmen.html?nn=25056).
- [AT-Satzrecht, § 10 UStG 1994](https://www.ris.bka.gv.at/NormDokument.wxe?Abfrage=Bundesnormen&Gesetzesnummer=10004873&Paragraf=10).
- Herkunft: private Vorlage `buchh-bzst-oss-abgabe` und deren Meldungsrechner; übernommen
  wurden Ländergruppierung, Rechenprüfung, Herkunftstrennung und Portalübergabe, keine Daten.
