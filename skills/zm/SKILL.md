---
name: zm
description: "ZM, Zusammenfassende Meldung, EU-B2B, innergemeinschaftliche Lieferung oder EU-Dienstleistungen melden: Zeilen je USt-IdNr. vorbereiten und bis Prüfen in ELSTER/BOP führen. Absenden durch den Nutzer."
---

# Zusammenfassende Meldung vorbereiten

## Wann verwenden

Für deutsche Unternehmer mit EU-B2B im Profil: Lieferungen (L) und sonstige Leistungen (S)
je ausländischer USt-IdNr. aufbereiten. Eine deutsche UStVA ersetzt die ZM nicht.

## Voraussetzungen je Ausbaustufe

- **Stufe 1:** Geprüfte Empfänger-/Positionsliste und Profil, manuelle Eingabe im Portal.
- **Stufe 2:** Python 3.12 mit Projektabhängigkeiten und `scripts/zm.py`.
- Sitz DE, deutsche USt-IdNr., `b2b` unter `verkauf.kunden`, mindestens ein anderes EU-Land
  unter `verkauf.verkaufsländer`. Fehlende Angaben sperren den Lauf.
- Dokumentierte USt-IdNr.-Prüfungen und bei Lieferungen Gelangensnachweise. Das Skript prüft
  nur die grobe Syntax, keine Prüfziffern und keine tatsächliche Registrierung.

## Einrichtung Schritt für Schritt

1. Profil mit dem gemeinsamen Profilwerkzeug prüfen. `STEUER_SKILLS_PROFIL` bzw. `--profil`
   und `STEUER_SKILLS_DATEN` für private Dateien setzen.
2. Nutzer richtet Mein ELSTER oder BOP ein. Zertifikat und Passwort im eigenen Secret-Speicher
   belassen; Anmeldung durch den Nutzer. Keine Zugangsdaten ins Profil, Repo oder Chat.
   Die lokale Vorbereitung braucht keine Secrets; spätere Werkzeuge nur über Umgebung/Nutzer-Secrets.
3. Meldeturnus nach § 18a UStG feststellen, nicht aus `steuer.ustva_turnus` übernehmen.
4. JSON-Positionsliste anlegen, ausschließlich geprüfte EUR-Werte. Bei fehlenden Angaben
   ABBRUCH ohne neue Datei, keine Nullwerte schätzen.

Erfundenes Beispiel für den Aufbau:

```json
{
  "zeitraum": "2026-Q3",
  "periodenzuordnung_geprüft": true,
  "quartalsmeldung_zulässig": true,
  "quartalssummen": {
    "2026-Q3": "100.99", "2026-Q2": "0.00", "2026-Q1": "0.00",
    "2025-Q4": "0.00", "2025-Q3": "0.00"
  },
  "zm": [{
    "ust_idnr": "ATU12345678", "art": "L", "betrag": "100.99",
    "uid_geprüft": true, "nachweis": "Erfundener Testnachweis",
    "versandland": "DE", "gelangen_geprüft": true
  }]
}
```

Die Beispiel-UID ist erfunden und nicht als gültig nachgewiesen. `betrag` ist immer
Dezimaltext mit zwei Stellen. `L` und `S` werden je UID getrennt summiert, erst dann Richtung
null auf volle Euro abgeschnitten. Rohbetrag und Rundungsrest bleiben sichtbar. Negative
Entgeltänderungen sind möglich, ihre Periode muss geprüft sein. Länder müssen im Profil stehen;
für Griechenland lautet das UID-Präfix `EL`, der Profil-Ländercode `GR`.

Bei L im Quartal sind genau das laufende und die vier vorangegangenen Quartale nötig:
`quartalssummen` enthält die gesamten nach § 18a Abs. 1 relevanten Lieferungen einschließlich
Dreiecksgeschäften, nicht nur die gerade importierten Zeilen. `quartalsmeldung_zulässig`
bestätigt zudem, dass kein Verzicht auf die Quartalsmeldung entgegensteht. Der Rechner prüft
alle fünf Summen gegen 50.000 EUR. Fehlende Historie sperrt die Quartalsaufbereitung.

Reine S-Quartalsmeldungen brauchen diese Lieferhistorie nicht. Für monatliche S-Einträge
ist `leistungen_monatlich: true` nach Prüfung des § 18a Abs. 3 erforderlich.

## Ablauf

1. `python "${CLAUDE_SKILL_DIR}/scripts/zm.py" --zeitraum 2026-Q3 --datei positionen.json`: nur prüfen.
2. Mit `--ausführen` wird nur `daten_pfad('zm', <zeitraum>, 'eintragung.json')` gespeichert.
   Bestehende Ausgabeordner bleiben unangetastet. Keine Portalfunktion im Skript.
3. L-Beträge gegen deutsche Kz 41 und S-Beträge gegen Kz 21 **vor Rundung** abstimmen.
   Unterschiede aus monatlicher UStVA-Rundung versus ZM-Empfängerrundung dokumentieren.
   Zweitberechnung anhand unabhängiger Belege. Ein fremdes Kundenland reicht als Beweis nicht.
4. Perioden nach § 18a Abs. 8 bestimmen: Lieferungen im Rechnungsmonat, spätestens Folgemonat
   der Lieferung; sonstige Leistungen im Leistungszeitraum. Vorabrechnungen und abweichende
   Versand-/Rechnungsmonate gesondert klären. Zahlungsdatum ist kein allgemeiner Ersatz.
5. Portal nur im ausdrücklich beauftragten Ausführungsmodus (`--ausführen`) befüllen, sonst
   Klickanleitung liefern. Nutzer meldet sich an. Übermittelte Formulare auf Doppelabgabe prüfen;
   wiederhergestellte oder fremde Entwürfe weder übernehmen noch löschen.
6. [Zusammenfassende Meldung](https://www.elster.de/eportal/formulare-leistungen/alleformulare/zmdo)
   öffnen, „Ohne Datenübernahme“ wählen. Sonst könnten alte Zeilen und Beträge erhalten bleiben.
   Jahr, Zeitraum, eigene USt-IdNr. aus dem Profil und Meldeart kontrollieren. Die Anzeige zum
   Wechsel des Meldeturnus niemals beiläufig aktivieren.
7. Alle Zeilen mit Länderkennung, UID, Betrag und Art eintragen. Im Portal bezeichnet L die
   gewöhnliche Warenlieferung, S die sonstige Leistung. Fehlende und zusätzliche Zeilen prüfen.
8. „Prüfen der Eingaben“, Ergebnis und Kontrollsummen zurücklesen, auf Prüfansicht stoppen.
   **Absenden ausschließlich durch den Nutzer.**
9. Bestätigung, Ticket, Zeitpunkt und endgültige Liste unter
   `daten_pfad('zm', <zeitraum>, 'abgabe')` ablegen. Ein lokaler Entwurf ist kein Abgabenachweis.

### Turnus, Frist und Berichtigungen

Lieferungen grundsätzlich monatlich, bei Erfüllung der 50.000-EUR-Grenze im laufenden und
allen vier Vorquartalen quartalsweise (§ 18a Abs. 1). Sonstige Leistungen grundsätzlich
quartalsweise (§ 18a Abs. 2), Kombination/Monatswahl nach Abs. 3 prüfen. Bei unterjährigem
Überschreiten die Übergangsregeln beachten; Zweimonats- und Jahresmeldungen nicht automatisch
mit diesem Skript erstellen. Die UStVA-Dauerfristverlängerung gilt nicht für die ZM.

Abgabe grundsätzlich am 25. Tag nach dem Meldezeitraum. `grundfrist` ist ausdrücklich noch
nicht um örtliche Feiertage/Wochenenden nach § 108 Abs. 3 AO verschoben. Keine Nullmeldung
ohne meldepflichtige Vorgänge; eine leere Eingabeliste erzeugt nur den Hinweis „KEINE MELDUNG“.

Ursprüngliche Fehler **innerhalb eines Monats ab Erkenntnis** berichtigen (§ 18a Abs. 10
UStG; bestätigt durch die BZSt-Ausfüllanleitung). Die am 29.12.2026 erreichbare ELSTER-Hilfe
nennt abweichend drei Monate; diese veraltete Frist nicht übernehmen.
Das Skript sperrt `berichtigung: true`. Im gesonderten Portalablauf nur fehlerhafte Kombinationen
UID/Art korrigieren, richtige Zeilen nicht wiederholen. Falsche UID/Art: alte Kombination auf
null, richtige mit vollständigem Betrag. Spätere Entgeltänderungen sind von ursprünglichen
Fehlern zu unterscheiden und gehören grundsätzlich in den Änderungszeitraum.

## Grenzen

Keine eVatR-/VIES-Abfrage, keine automatische Belegklassifizierung, keine ZM-CSV-Schnittstelle,
keine Dreiecksgeschäftszeilen oder Berichtigungsautomatik. Das Flag `uid_geprüft` ersetzt nicht
den Nachweis. Keine eigenen Einstellungen oder zusätzlichen Profilregeln: EU-B2B-Prüfung bei
jedem Lauf. Portal-Sichtprüfung durch die steuernde Sitzung.

## Fundstellen

Stand: **29.12.2026**.

- [§ 18a UStG](https://www.gesetze-im-internet.de/ustg_1980/__18a.html),
  [§ 18b UStG](https://www.gesetze-im-internet.de/ustg_1980/__18b.html),
  [§ 108 AO](https://www.gesetze-im-internet.de/ao_1977/__108.html).
- [Amtliche ELSTER-ZM-Hilfe](https://www.elster.de/elsterweb/helpGlobal?themaGlobal=help_zm_bop)
  für Eintragung und Berichtigungsmechanik; Fristwiderspruch siehe oben.
- [BZSt-Ausfüllanleitung, Abschnitt Berichtigung](https://www.bzst.de/SharedDocs/Downloads/DE/ZM/zm_ausfuellanleitung.pdf?__blob=publicationFile&v=4).
- Herkunft: private Vorlage `buchh-bzst-zm-abgabe`; keine privaten Empfänger, Protokolle oder Pfade.
