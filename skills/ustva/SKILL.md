---
name: ustva
description: "UStVA, Umsatzsteuer-Voranmeldung, ELSTER-XML, Voranmeldung berichtigen, Dauerfristverlängerung oder Sondervorauszahlung vorbereiten. Erzeugt eine lokale Importdatei aus Steuerpaket-Kennzahlen und führt bis Prüfen in Mein ELSTER; der Nutzer sendet selbst."
---

# UStVA vorbereiten

## Wann verwenden

Für deutsche Voranmeldungen ab 2026 mit den unten aufgeführten Kennzahlen. Die XML übersetzt
geprüfte Steuerpaket-Summen; sie ersetzt weder Buchführung noch Belegprüfung.
Bei fehlenden Eingaben: ABBRUCH mit Grund, keine Ersatzwerte und keine Ausgabedatei.

## Voraussetzungen je Ausbaustufe

- **Stufe 1, von Hand:** Profil, geprüfte Kennzahlen und Belege; Werte im Formular eintragen.
- **Stufe 2, automatisch:** Python 3.12 und Projektabhängigkeiten; `scripts/ustva_xml.py`
  erzeugt XML und Bericht. Portalbedienung erfolgt anschließend nach dem untenstehenden Ablauf.
- Monatsabschluss, Bankabgleich, unabhängige Zweitberechnung und Nachweise müssen vor dem
  Portalimport abgeschlossen sein. Ein grüner Rechentest ist dafür kein Nachweis.

## Einrichtung Schritt für Schritt

1. Profil über das gemeinsame `scripts/profil.py` einrichten und prüfen. Benötigt werden
   `firma.name`, `finanzamt`, `steuernummer`, vollständige `anschrift`, `rechtsform` und bei
   natürlichen Personen `person.vorname/nachname`. `steuer.ustva_turnus` muss passen.
2. `firma.steuernummer` so eintragen, wie sie auf Bescheiden steht, und in `module.ustva.bundesland`
   das Bundesland des zuständigen Finanzamts setzen; das Skript rechnet für alle 16 Länder in die
   13-stellige ELSTER-Form um. Alternativ direkt die 13-stellige Form eintragen. Das Bundesland des
   Finanzamts beim Nutzer erfragen, nie aus dem Wohnsitz raten.
3. `STEUER_SKILLS_PROFIL` auf die eigene Profildatei und `STEUER_SKILLS_DATEN` auf den privaten
   Datenordner setzen, alternativ `--profil` verwenden. Pfade kommen aus `profil_pfad()` und
   `daten_pfad()`, keine privaten Arbeitsordner in Code eintragen.
4. Nutzer richtet sein Mein-ELSTER-Konto ein und bewahrt Zertifikat/Passwort im eigenen
   Secret-Speicher auf. Skript braucht keine Zugangsdaten. Anmeldung durch den Nutzer;
   Zugangsdaten niemals ins Profil, Repo, Chat oder Protokoll übernehmen. Falls spätere
   Werkzeuge Secrets benötigen, nur aus Nutzer-Secrets oder Umgebungsvariablen laden.

### Schmale Übergabe aus steuerpaket-de

Eingabe ist genau `daten_pfad('steuerpaket', <zeitraum>, 'kennzahlen.json')`, UTF-8-JSON:

```json
{
  "zeitraum": "2026-09",
  "kennzahlen": {
    "81": "1000.00", "86": "200.00",
    "46": "100.00", "47": "19.00",
    "84": "200.00", "85": "38.00",
    "66": "50.00", "67": "57.00", "83": "154.00"
  }
}
```

Alle Beispielwerte sind erfunden. Zeitraum `JJJJ-MM` oder `JJJJ-Q1` bis `JJJJ-Q4`, Jahre
ab 2026. Kennzahlschlüssel sind Texte ohne `Kz`; Beträge ebenfalls Texte, Dezimalpunkt und
exakt zwei Nachkommastellen, keine Tausendertrennzeichen. Bemessungsgrundlagen bereits
**nach Summierung je Kennzahl auf volle Euro abgeschnitten**, daher `.00`. Steuerbeträge
behalten Cent. Keine Rundung einzelner Belege im XML-Modul.

Pflicht: Kz 81, 66 und 83, auch bei Null jeweils ausdrücklich `"0.00"`. Optional sind
10, 21, 39, 41, 43, 45, 46/47, 48, 62, 67, 84/85, 86. Weglassen bedeutet ausdrücklich
„nicht einschlägig“, niemals „unbekannt“. Unbekannte Kennzahlen werden abgewiesen.
Kz 10 ist ein Ankreuzfeld, im Vertrag `"1.00"`, im XML `1`; dazu ist ein nichtleerer
`berichtigungsgrund` neben `kennzahlen` erforderlich. Kz 39 verlangt zusätzlich
`letzter_zeitraum_dauerfrist: true` und Dauerfristverlängerung im Profil. Dieser Belegstatus
ist vom Bearbeiter zu prüfen und kein automatisch ermittelter Fakt.

Das Modul importiert keinen Code aus `steuerpaket-de`. JSON ist der einzige Übergabevertrag.

## Ablauf

1. Kennzahlen erzeugen, Positionslisten und Belege nach der Prüfliste unten abgleichen.
2. Aus dem Skill-Ordner aufrufen:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/ustva_xml.py" --zeitraum 2026-09
   ```

   Ohne `--ausführen` entstehen ausschließlich
   `daten_pfad('ustva', <zeitraum>, 'fassung-<n>', 'voranmeldung.xml')` und `pruefbericht.json` daneben.
   `--ausführen` hat hier keine zusätzliche Wirkung: auch dann keinerlei Portalzugriff,
   Versand oder Statusänderung. Jeder Lauf legt exklusiv einen freien Fassungsordner ab
   `fassung-1` an; vorhandene Fassungen und Abgaben bleiben erhalten. Mit `--eingabe <pfad>`
   eine korrigierte Kennzahlen-JSON einlesen, sonst gilt der bisherige Steuerpaketpfad.
   Bei Berichtigungen Kz 10 und Grund angeben; Vergleich zur bisherigen Fassung dokumentieren.
3. Format: `Anmeldungssteuern`, Jahresnamespace, `Erstellungsdatum` vor `DatenLieferant`,
   Unternehmeranschrift, Jahr, Zeitraum, Bundessteuernummer, Kennzahlen in Schemareihenfolge;
   ISO-8859-15, kein ERiC-Transferumschlag. Der Finanzamtsname steht im Bericht, die Zuordnung
   im XML erfolgt über die Steuernummer. Beides im Portal gegen das Profil prüfen.
4. Portalaktionen sind schreibend, weil bereits Formulare automatisch gespeichert werden.
   Ohne ausdrücklich beauftragten Ausführungsmodus (`--ausführen` im Portalauftrag) nur
   Klickanleitung liefern. Kein Skript dieses Moduls automatisiert den Browser.
5. Nutzer meldet sich in [Mein ELSTER](https://www.elster.de/eportal/login/softpse) an.
   „Meine Formulare → Übermittelte Formulare“ prüfen: bereits gemeldeter Zeitraum erfordert
   Berichtigung mit dokumentiertem Grund und Vergleich zum letzten Protokoll. Gleiche Werte
   nicht erneut melden. Wiederhergestellte und fremde Entwürfe nicht verändern oder löschen.
6. „Formulare und Leistungen → Umsatzsteuer-Voranmeldung“, Jahr auswählen, „XML-Import“ und
   „XML-Daten hochladen“. [Formulareinstieg](https://www.elster.de/eportal/formulare-leistungen/alleformulare/ustvaeru).
7. Jahr, Zeitraum, Steuernummer, Finanzamt, Unternehmeranschrift und **jede** Kennzahl gegen
   XML und Bericht zurücklesen. Auch zusätzliche befüllte Felder ausschließen. Teilseiten
   über Navigation aufrufen. Bei neuem Import einen neuen eigenen Entwurf verwenden.
8. „Prüfen der Eingaben“. Fehler beheben, Hinweise inhaltlich bewerten. Auf der Prüfansicht
   stoppen und Soll/Ist-Abgleich sowie offene Punkte zeigen. **Absenden klickt immer der Nutzer.**
9. Erst nach tatsächlicher Nutzerübermittlung: Übertragungsbestätigung, Formular-PDF,
   übermittelte XML und Prüfbericht unter `daten_pfad('ustva', <zeitraum>, 'abgabe')` ablegen.
   Ticket und Eingangszeit aus dem Portal übernehmen, nichts erfinden. Abgabe und Zahlung
   getrennt dokumentieren; Zahlungen führt der Nutzer aus. Keine automatische Drive-Ablage.

### Pflicht-Prüfliste vor dem Portalimport

Der Bericht bleibt bei „Belegprüfung: UNGEPRÜFT“, solange nur Summen vorliegen. Je Punkt
Belegquelle, Prüfergebnis und offene Abweichungen separat im privaten Datenordner dokumentieren.

- Monatsabschluss: alle Kontoumsätze geprüft oder dokumentiert geklärt; keine bloße Annahme
  aus einem vorhandenen Export. Zweitberechnung aus unabhängigen Belegen, nicht derselben JSON.
- Perioden: Soll-/Istversteuerung, Leistungszeitpunkt, Anzahlungen und Teilsendungen prüfen.
  Für igL Rechnungsausstellung, spätestens Folgemonat der Lieferung nach § 18b UStG beachten;
  abweichende Rechnungs-/Liefermonate vor dem Import klären. Ausfuhrnachweis je Sendung.
- Vorsteuer: Leistung und ordnungsgemäße Rechnung; bei bezahlten Vorschüssen Sonderregel
  des § 15 Abs. 1 Satz 1 Nr. 1 Satz 3 UStG. Rechnungsdatum allein beweist keinen Zugang.
  Ausländische Umsatzsteuer, Privatanteile und Kleinunternehmerrechnungen sind keine Kz 66.
- EU-Reverse-Charge nach Leistungszeitraum, Drittland nach § 13b Abs. 2; Rechnungsbezeichnung
  „Privatkunde“ schließt betrieblichen Leistungsbezug nicht automatisch aus. Anbieter-Sitz
  prüfen, eine OSS-Nummer genügt nicht. Fremdwährung nach § 16 Abs. 6 UStG prüfen.
- Kz 46/47 und 84/85 paarweise; hier nur positive 19-%-Standardfälle. Kz 67 höchstens die
  §-13b-Steuer und nur im tatsächlich abzugsfähigen Umfang. Kleine Restbeträge erst nach
  Summierung kürzen. Abweichungen von der 19-%-Summenrechnung erscheinen als Prüfhinweise
  im Bericht, da belegweise Rundungen möglich sind. Hinweise vor Abgabe anhand der Belege
  klären; abweichende Sätze nicht ungeprüft übernehmen. Negative RC-Korrekturen bleiben gesperrt.
- Lieferort und Versandherkunft je Position prüfen: DE-/AT-UVA und OSS nicht doppelt melden.
  EU-B2B-Lieferungen und Leistungen gegen Kz 41/21 und ZM abstimmen; USt-IdNr.- und
  Gelangensnachweise prüfen. Kundenland allein entscheidet nicht über Steuerzuständigkeit.
- Rechnerisch gilt im unterstützten Umfang:
  `83 = 81 × 19 % + 86 × 7 % + 47 + 85 − 66 − 67 − 62 − 39`.
  Schon ein Cent Differenz stoppt den Export. Gegenrechnung ersetzt keine Vollständigkeitsprüfung.

### Dauerfristverlängerung und Sondervorauszahlung

Regulär Voranmeldung und Zahlung bis zum 10. Tag nach dem Voranmeldungszeitraum (§ 18 Abs. 1
UStG), Wochenende/Feiertag nach § 108 Abs. 3 AO prüfen. Dauerfristverlängerung verschiebt
beides um einen Monat (§ 46 UStDV). Ein Profilhaken allein ist kein Nachweis des Antragsstands.

Monatsmelder melden grundsätzlich eine Sondervorauszahlung von einem Elftel der
Vorjahresvorauszahlungen an (§ 47 Abs. 1 UStDV); bei unterjährigem Beginn bzw. Neugründung
Abs. 2/3 berücksichtigen. Keine Berechnung aus einem einzelnen Monat ableiten.
Quartalsmelder benötigen dafür keine Sondervorauszahlung nach § 47 Abs. 1.

Das gesonderte ELSTER-Formular „Dauerfristverlängerung/Sondervorauszahlung“ verwenden,
Vorjahreswerte und Antragsfrist nach § 48 Abs. 1/2 UStDV prüfen, bis „Prüfen“ vorbereiten,
Nutzer sendet. Die Anrechnung in Kz 39 gehört zum letzten Zeitraum, für den die Verlängerung
gilt (§ 48 Abs. 4), nicht automatisch immer Dezember. Antrag und Zahlung getrennt nachweisen.

## Grenzen

Keine eigenen Portalskripte, keine Übermittlung, keine Bankzahlung, keine Belegabrufe.
Jahre ab 2026 und die genannten Kennzahlen; für spätere Jahre enthält der Bericht den Hinweis
„Kennzahlen und Schema des Jahres prüfen“. Kleinunternehmer-Sonderanmeldungen, komplexe
Anschriften/Hausnummernzusätze und weitere Sonderfälle werden gesperrt. Die Quelle enthält
kein amtliches XSD; Strukturtests ersetzen keinen Importtest im aktuellen Portal. Die
steuernde Sitzung übernimmt die Sichtprüfung. Nicht belegte Importvarianten erst prüfen.

## Fundstellen

Stand der fachlichen Prüfung: **29.12.2026**.

- [ELSTER-Ausfüllhilfe UStVA 2026](https://www.elster.de/elsterweb/helpGlobal?themaGlobal=help_ustva_2026).
- [§ 13b UStG](https://www.gesetze-im-internet.de/ustg_1980/__13b.html),
  [§ 15 UStG](https://www.gesetze-im-internet.de/ustg_1980/__15.html),
  [§ 16 UStG](https://www.gesetze-im-internet.de/ustg_1980/__16.html),
  [§ 18 UStG](https://www.gesetze-im-internet.de/ustg_1980/__18.html),
  [§ 18b UStG](https://www.gesetze-im-internet.de/ustg_1980/__18b.html).
- [§ 46](https://www.gesetze-im-internet.de/ustdv_1980/__46.html),
  [§ 47](https://www.gesetze-im-internet.de/ustdv_1980/__47.html),
  [§ 48 UStDV](https://www.gesetze-im-internet.de/ustdv_1980/__48.html),
  [§ 108 AO](https://www.gesetze-im-internet.de/ao_1977/__108.html).
- Herkunft der Formatlogik: private Vorlagen `buchh-ustva-xml` mit Prüfliste und
  `buchh-ustva-elster-upload`, nur strukturell übernommen, ohne Daten oder private Pfade.
