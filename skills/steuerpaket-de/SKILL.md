---
name: steuerpaket-de
description: "Deutsches Steuerpaket aus DATEV-Belegexport vorbereiten: Monatsabschluss, Quartalsabschluss, Vorsteuer, Umsatzsteuer-Voranmeldung, UStVA-Kennzahlen und EÜR-Übersicht als Excel mit Prüfprotokoll. Keine Abgabe."
---

# Wann verwenden

Für einen Monat oder ein Quartal 2026 einer Firma mit Sitz in Deutschland. Eingaben sind der
DATEV-Belegexport und das Firmenprofil. Ergebnis ist eine lokale Arbeitsunterlage zur Prüfung.
Das Modul ruft weder DATEV noch ein Behördenportal auf. Es versendet nichts.

## Voraussetzungen je Ausbaustufe

**Stufe 1, von Hand:** DATEV-Export ziehen, Rechnungen prüfen, Umsätze und Eingänge anhand der
Regeln in einer Tabelle aufteilen. Kennzahlen mit den unten genannten Fundstellen abgleichen,
ungeklärte Vorgänge in einem Markdown-Protokoll festhalten. Zahlungstage getrennt erfassen.

**Stufe 2, automatisch:** Python 3.12 und die gemeinsamen Projektabhängigkeiten (`pyyaml`,
`jsonschema`, `openpyxl`). Profil über das gemeinsame Profilwerkzeug einrichten. Netzwerk,
Browser, gbrain oder Zugangsdaten sind für diesen Lauf nicht erforderlich. Der Nutzer meldet
sich für den manuellen Export selbst bei DATEV an. Keine Zugangsdaten ins Profil schreiben;
bei späteren Integrationen ausschließlich eigene Umgebungsvariablen oder Secrets verwenden.

## Einrichtung Schritt für Schritt

1. `beispiel.yaml` als Abschnitt `module.steuerpaket-de` in das eigene Profil übernehmen.
   Die Datei enthält direkt den Abschnittsinhalt, keinen zusätzlichen `module`-Schlüssel.
2. `turnus` und `steuer.ustva_turnus` abstimmen. Bei Kleinunternehmern darf letzterer `keine`
   sein; das Modulintervall dient dann der Vorbereitung, etwa bei Reverse-Charge.
3. Export unter `daten_pfad()` ablegen, z. B. als `datev/belegexport.csv`. Den relativen Pfad
   in `belegexport` eintragen. Das gemeinsame Werkzeug verwendet `STEUER_SKILLS_DATEN`,
   sonst den Projektordner `data`. Absolute Exportpfade, `..` und Symlinks nach außen
   werden abgewiesen. Das Profil selbst kommt aus `--profil`, `STEUER_SKILLS_PROFIL`
   oder dem Standardpfad des gemeinsamen Profilwerkzeugs.
4. `vorsteuer_ausnahmen` anhand tatsächlicher Rechnungen ergänzen. `feld` ist `partner`
   oder `text` (Herkunft und Buchungstext), `muster` ein regulärer Ausdruck ohne Beachtung
   der Großschreibung. Die erste passende Regel gewinnt. Wortgrenzen `\b` und genaue
   Partnernamen vermeiden Teilworttreffer. Jede Regel braucht Begründung und Fundstelle.
   Erlaubt sind `'0'`, `'7'`, `'19'`, `reverse-charge`, `privat`.
   Bei Reverse-Charge zusätzlich `rc_fall` und `rc_satz` angeben. EU-Dienstleistungen
   verwenden Kz 46/47, Drittlandsdienstleistungen Kz 84/85; abzugsfähige RC-Vorsteuer Kz 67.
5. Unter `belegangaben` optional einzelne Werte je Beleg-ID übersteuern. Ohne Übersteuerung
   gilt das Rechnungsdatum als Steuerdatum (mit Prüfhinweis im Zeitpunktnachweis), bei
   Ausgängen `inland` mit dem Satz aus `Steuer in %`. Fehlt dieser Satz, stoppt der Lauf.
   Grenzüberschreitende Ausgänge ausdrücklich einordnen. Mögliche Ergänzungen:
   - `steuerdatum`: geprüfter Tag der steuerlichen Berücksichtigung, kein frei gewählter
     Buchungstag. Bei Soll-Ausgängen grundsätzlich Leistungsausführung, bei normalen
     Eingängen Zeitpunkt, zu dem Leistung und ordnungsgemäße Rechnung vorliegen.
     Bei EU-Lieferungen § 18b, bei EU-B2B-Dienstleistungen Leistungszeitpunkt, bei RC
     § 13b Abs. 1 bzw. 2 beachten. Bei OSS den maßgeblichen Umsatzzeitpunkt prüfen.
     Bei Gutschriften den zutreffenden Berichtigungszeitraum nach § 17 UStG verwenden.
   - `begründung`: Nachweis für diesen Zeitpunkt und die steuerliche Behandlung.
   - `zahlungen`: vollständige Liste tatsächlicher Zu-/Abflüsse, auch außerhalb des
     Auswertungszeitraums; je `datum` und `betrag` als String, z. B. `'119.00'`.
     Positive Rechnung: positive Zahlung, Gutschrift: negative Rückzahlung. `[]` bedeutet
     nachweislich unbezahlt; unbekannte Zahlungen dürfen nicht als leer bestätigt werden.
     Teilzahlungen sind zulässig; Skonto, Aufrechnung und Anzahlungsfälle sind gesondert
     aufzuklären. Vorleistungen/Anzahlungen nicht mit einer gewöhnlichen Schlussrechnung
     vermischen, insbesondere keine doppelte Erfassung einer bereits versteuerten Anzahlung.
   - Nur bei Ausgängen: `ausgangsart` (`inland`, `eu-lieferung`, `eu-dienstleistung`, `oss`)
     und `ausgangssatz`, etwa `'19'`, `'7'`, bei EU-B2B `'0'`, bei OSS der ausländische Satz.
     Steuerfreiheit einer EU-Lieferung einschließlich USt-IdNr., Transport- und ZM-Nachweisen
     vorher prüfen. Ein ausländischer Partnername allein beweist weder EU-B2B noch OSS.

**Warum Ergänzungen?** Der verwendete DATEV-Export liefert weder sichere Leistungszeitpunkte
noch tatsächliche Teilzahlungen. Ohne diese Angaben wäre Ist-Versteuerung oder eine EÜR
auf Basis des Rechnungsdatums eine unbelegte Annahme. Fehlende `zahlungen` gelten als unbekannt:
bei Ist-Versteuerung Abbruch vor dem Schreiben, bei Soll ein PRÜFEN-Hinweis je Beleg im EÜR-Blatt.
Unbekannte Zahlungen bleiben in den Belegblättern leer und fehlen in den EÜR-Summen.
Die Herkunft des Steuerdatums steht in „Zeitpunktnachweis“. Das Rechnungsdatum als Ersatz
und der Negativlisten-Standard sind ausdrücklich nur Rechenannahmen;
der tatsächliche Vorsteueranspruch ist anhand der Rechnung und Verwendung zu bestätigen.

## Ablauf

1. In DATEV Unternehmen online den Belegexport als CSV für Rechnungseingang und
   Rechnungsausgang ziehen, ohne Beträge aus Dateinamen abzuleiten. Für Ist-Versteuerung
   auch ältere Rechnungen mit Zahlungen im Zielzeitraum aufnehmen. Die Vollständigkeit des
   Exports anhand des DATEV-Bestands prüfen; das letzte Rechnungsdatum beweist keine Frische.
2. Datei im konfigurierten Datenordner ablegen. UTF-8 mit optionalem BOM, Semikolon als
   Trennzeichen. Beträge im deutschen Format (`1.234,56`), Datum `TT.MM.JJJJ` oder `JJJJ-MM-TT`.
   Pflichtspalten stehen als Konstante `SPALTEN` in `scripts/belegexport.py`:
   `Beleg-ID`, `Belegart`, `Belegtyp`, `Geschäftspartner-Name`, `Rechnungs-Nr.`,
   `Rechnungsdatum`, `Rechnungsbetrag`, `WKZ`, `Herkunft`, `Buchungstext`, `Steuer in %`.
   Die letzten drei Felder dürfen leer sein; für Ausgänge ist ein Steuersatz im Export
   oder als Übersteuerung nötig. Alle Spalten müssen existieren. Zusätzliche DATEV-Spalten
   werden ignoriert. Leeres `WKZ` gilt als EUR, andere Währungen werden abgewiesen.
   Belegart `R` oder `G`; leer nur bei negativem Betrag zulässig, dann als `G` behandelt.
3. Regeln und belegbezogene Fakten prüfen. Fehlende Pflichtfelder, ungültige Daten,
   Fremdwährungen, doppelte IDs oder gleiche Partner-/Rechnungsnummern stoppen den Lauf.
   Keine automatische Dublettenlöschung. Export-Steuersätze dürfen Regeln nicht widersprechen.
4. Aus der Repository-Wurzel ausführen:

   ```bash
   python skills/steuerpaket-de/scripts/steuerpaket.py --zeitraum 2026-11 --profil profil/profil.yaml
   # Quartalsprofil: turnus und steuer.ustva_turnus auf vierteljährlich einstellen.
   python skills/steuerpaket-de/scripts/steuerpaket.py --zeitraum 2026-Q4 --profil profil/profil.yaml
   ```

   Optional `--ziel <eigener-Ausgabeordner>`. Standard ist `daten_pfad('steuerpaket', zeitraum)`.
   Ein bestehendes Paket wird nicht überschrieben; für eine neue Fassung anderes Ziel wählen.
5. `Steuerpaket_<zeitraum>.xlsx` und `Prüfprotokoll_<zeitraum>.md` lesen. Blätter:
   Übersicht, Ausgang, Eingang-Vorsteuer, UStVA-Kennzahlen, EÜR, Hinweise.
   Excel verbietet `/` in Blattnamen, deshalb `Eingang-Vorsteuer`.
   Alle Exportzeilen bleiben sichtbar, auch private oder periodenfremde Belege. Die Spalten
   „im Zeitraum“ zeigen den Beitrag zum aktuellen Paket. Daten werden als Text, nicht als
   ausführbare Excel-Formeln gespeichert.
6. Kennzahlen gegen Belege prüfen. Kz 81/86 enthalten die summierten Nettoentgelte ohne
   Centanteile; die Steuer für Kz 83 wird daraus berechnet. Einzelrechnungssteuer bleibt
   zum Abgleich sichtbar. RC-Steuer und Vorsteuer werden je Beleg kaufmännisch auf Cent
   gerundet. Bei eigenen Kleinunternehmerumsätzen keine Vorsteuer; die RC-Schuld bleibt.
   Kz 21 betrifft EU-B2B-Dienstleistungen; OSS-Nettoumsätze stehen in Kz 45, ausländische
   OSS-Steuer geht nicht in die deutsche Kz 83 ein.

Das Erzeugen lokaler Excel-/Markdown-Arbeitsunterlagen erfolgt direkt gemäß CLI-Auftrag.
Es gibt keinen extern schreibenden Ablauf. Solche künftigen Erweiterungen müssen ohne
`--ausführen` Probeläufe bleiben. Abgaben schickt immer der Nutzer selbst ab.

## Grenzen

- Nur Vorbereitung, kein Versand, kein ELSTER-XML und keine Abgabe. Hinweise bleiben als
  `PRÜFEN` sichtbar, auch wenn rechnerische Tests erfolgreich sind.
- EÜR ist eine **unvollständige belegbezogene Zahlungsübersicht inklusive Umsatzsteuer**.
  Der Saldo ist kein endgültiger Gewinn. Finanzamtszahlungen/-erstattungen, Abschreibungen,
  Anlagevermögen, Sonderausgaben, Einlagen/Entnahmen und die Zehntagesregel fehlen.
  Bei Bilanzprofilen dient dieses Blatt ausschließlich als Zahlungsübersicht.
- Kz 83 enthält ausschließlich die unterstützten Umsätze und Vorsteuern, **vor Kz 39**.
  Eine anrechenbare Sondervorauszahlung, § 14c-Steuer und weitere Korrekturkennzahlen müssen
  vor Verwendung ergänzt werden. Besonders Dezember/Q4 mit Dauerfristverlängerung prüfen.
- Keine Einfuhrumsatzsteuer, innergemeinschaftlichen Erwerbe, Mischsteuersatz-Belege,
  anteilige Vorsteuer, Besteuerungswechsel im Zeitraum, Ausfuhrfälle oder automatischen
  Schwellenprüfungen. Nicht passende Belege vor dem Lauf fachlich klären und gesondert
  dokumentieren; das Paket ist dann keine vollständige Voranmeldung.
- RC-Regeln sind auf sonstige Leistungen beschränkt; Materialimporte sind kein pauschaler
  RC-Fall. Marken- oder Anbieternamen beweisen keine Behandlung. Kleinunternehmer im
  grenzüberschreitenden Ausgang werden ausdrücklich abgewiesen.
- Nur die beschriebenen Standardwerte bei fehlenden Belegangaben, keine OCR-/Dateinamen-Beträge, keine automatische
  Fremdwährungsumrechnung. Regeln ersetzen keine ordnungsgemäße Rechnung.
- Centanteile negativer Bemessungsgrundlagen werden zum Nullpunkt entfernt. Die verlinkte
  ELSTER-Hilfe nennt volle Euro, erläutert die Richtung bei negativen Summen aber nicht
  ausdrücklich: vor Übernahme negativer Kennzahlen **prüfen**.
- Formularstand auf 2026 begrenzt; andere Jahre werden bis zur Aktualisierung abgewiesen.

## Fundstellen

Stand der Umsetzung und Prüfung: **29.12.2026**.

- [§ 12 UStG](https://www.gesetze-im-internet.de/ustg_1980/__12.html): Steuersätze.
- [§ 13 UStG](https://www.gesetze-im-internet.de/ustg_1980/__13.html) und
  [§ 20 UStG](https://www.gesetze-im-internet.de/ustg_1980/__20.html): Soll-/Ist-Versteuerung.
- [§ 13b UStG](https://www.gesetze-im-internet.de/ustg_1980/__13b.html): RC-Steuerschuld und Zeitpunkt;
  [§ 15 UStG](https://www.gesetze-im-internet.de/ustg_1980/__15.html): Vorsteuer.
- [§ 19 UStG](https://www.gesetze-im-internet.de/ustg_1980/__19.html): Kleinunternehmer.
- [§ 4 UStG](https://www.gesetze-im-internet.de/ustg_1980/__4.html): insbesondere Nr. 8, 10, 11b.
- [§ 6a UStG](https://www.gesetze-im-internet.de/ustg_1980/__6a.html),
  [§ 18b UStG](https://www.gesetze-im-internet.de/ustg_1980/__18b.html),
  [§ 3a UStG](https://www.gesetze-im-internet.de/ustg_1980/__3a.html),
  [§ 3c UStG](https://www.gesetze-im-internet.de/ustg_1980/__3c.html),
  [§ 18j UStG](https://www.gesetze-im-internet.de/ustg_1980/__18j.html): EU und OSS.
- [§ 17 UStG](https://www.gesetze-im-internet.de/ustg_1980/__17.html): Berichtigungen.
- [§ 4 Abs. 3 EStG](https://www.gesetze-im-internet.de/estg/__4.html),
  [§ 11 EStG](https://www.gesetze-im-internet.de/estg/__11.html),
  [§ 12 EStG](https://www.gesetze-im-internet.de/estg/__12.html): EÜR und Privatbereich.
- [ELSTER-Hilfe UStVA 2026](https://www.elster.de/elsterweb/helpGlobal?themaGlobal=help_ustva_2026),
  Abschnitt „Allgemein“: Bemessungsgrundlagen in vollen Euro.
- [BMF-Vordruckmuster 2026 vom 29.12.2025](https://www.bundesfinanzministerium.de/Content/DE/Downloads/BMF_Schreiben/Steuerarten/Umsatzsteuer/2025-12-29-vordruckmuster-USt-voranmeldung-2026.pdf?__blob=publicationFile&v=7):
  Zuordnung der Kennzahlen im Vordruck USt 1 A.

## Übernommene Logik und bewusst weggelassen

Übernommen: strikte EUR-Belege, Negativliste mit begründeten Ausnahmen, mindernde Gutschriften,
belegbezogenes Prüfprotokoll. Die Bestandsentscheidung des Auftrags ist maßgeblich; keine
zusätzlichen Fremdprojekte oder Abhängigkeiten wurden eingebaut.

Weggelassen: sämtliche privaten Anbieterzuordnungen und Identifikatoren, Schätzwerte aus
Dateinamen, firmenbezogene Sonderfälle, heuristische Dublettenzusammenführung, Shop-/Bank-APIs,
E-Mail, Drive-Ablage, Belegkopien, Einfuhrumsatzsteuer-Aufteilungen, Einkommensteuerschätzung,
Homeoffice und Versandprüfungen. Für gemeinsame Dateien bestehen keine Änderungswünsche.

Prüfung: `python -m pytest -q skills/steuerpaket-de`. Die Tests erstellen Excel ausschließlich
in temporären Verzeichnissen und lesen Kennzahlen mit openpyxl zurück. Ihre Sollwerte sind
im Test mit eigenen Rechenwegen dokumentiert.
