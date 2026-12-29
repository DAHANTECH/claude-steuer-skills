---
name: datev-zuordnung
description: "Kontoumsätze zuordnen, Bankumsätze abgleichen und DATEV-Belege prüfen: strenger CSV-Abgleich und kontrollierter Klickweg in Unternehmen online."
---

# DATEV-Zuordnung

## Wann verwenden

Bei offenen Kontoumsätzen und beim Abgleich Bank ↔ Belege. Zuerst
`datev-belegdaten-nachtrag`, danach frischen Export verwenden. DATEV lernt aus
Zuordnungen: Ein falscher Treffer beeinflusst spätere Vorschläge.

## Voraussetzungen je Ausbaustufe

- Stufe 1 von Hand: Nutzer meldet sich selbst mit seinem zweiten Faktor an.
  Vollständige Umsatz- und Belegexporte, Originalbelege und eingerichtetes Firmenprofil.
- Stufe 2 automatisch: Python 3.12 mit Projektabhängigkeiten für den Offline-Abgleich;
  Playwright für den anschließend separat autorisierten Klickweg.
  Die Skripte besitzen keinen DATEV-Client und können keine Buchung ausführen.

## Einrichtung Schritt für Schritt

1. Firmenprofil über `scripts/profil.py` im Projekt einrichten und prüfen. Das Skript
   verwendet `lade`, `profil_pfad` und `daten_pfad`; `--profil` überschreibt den Profilpfad.
2. `STEUER_SKILLS_DATEN` auf einen privaten Arbeitsordner außerhalb des Repos setzen.
   Keine Exporte, Belege oder Mitschnitte ins Repo aufnehmen. Ohne Variable verwendet
   die gemeinsame Funktion `data/`; für echte Daten deshalb die Variable ausdrücklich setzen.
3. CSV-Exporte in das folgende verlustfreie Austauschformat überführen. Die nativen
   DATEV-Spalten unterscheiden sich nach Exportart. Spalten anhand der tatsächlichen
   Überschriften zuordnen, nichts aus Dateinamen oder Zeilenpositionen erfinden.
   Fehlt eine Pflichtspalte oder Eingabedatei: ABBRUCH, keine neuen Ausgabelisten.
   Vorhandene Listen werden zuvor als veraltet gesichert.
4. CSV: UTF-8, optional BOM, Semikolon, ISO-Datum `JJJJ-MM-TT`, Dezimalpunkt oder
   Dezimalkomma ohne Tausendertrenner. Betrag niemals runden. IDs als Text erhalten;
   über mehrere Konten eindeutig halten. Bei unbekanntem Status erst nachlesen.

| Export | Pflichtspalten |
|---|---|
| Kontoumsätze | `id;datum;betrag;währung;partner;verwendungszweck;beleg_id;geprüft` |
| Belege | `id;datum;betrag;währung;partner;rechnungsnummer;richtung;umsatz_id;bezahlt;verbucht;inhalt_geprüft` |

Bankbetrag: negativ bei Auszahlung, positiv bei Einzahlung. Belegbetrag: positiver
Bruttobetrag. `richtung` beschreibt die Zahlung aus Firmensicht (`eingang` oder
`ausgang`), nicht den DATEV-Belegtyp. Statusfelder enthalten `ja` oder `nein`;
Verknüpfungs-IDs bleiben leer, wenn tatsächlich keine Verknüpfung besteht.
`inhalt_geprüft=ja` nur nach Prüfung des Originaldokuments. Mehrfachzuordnungen,
Stornos und negative Belege separat klären; sie passen nicht in dieses 1:1-Format.

### Sonderfälle aus dem Profil

Optional `module.datev-zuordnung.sonderfälle` einrichten. Schema:
`profil.schema.json`; das Beispiel `beispiel.yaml` aktiviert absichtlich keine Regel.
Jede Regel enthält `art` (`bankgebühr`, `zahlungsdienst-auszahlung`, `steuerzahlung`),
`partner`, `währung`, `richtung` und `nachweis`. Dazu genau eines der Felder:

- `verwendungszweck`: vollständiger Text, verglichen ohne Unterschiede in
  Großschreibung und Leerraum.
- `verwendungszweck_muster`: optional statt des festen Textes ein gültiger regulärer
  Ausdruck mit `^` am Anfang und `$` am Ende. Er wird zusätzlich mit `re.fullmatch`
  gegen den gesamten Verwendungszweck geprüft, einschließlich Großschreibung und
  innerem Leerraum. Äußeren Leerraum entfernt bereits der CSV-Import.

Erfundene Beispiele für eng begrenzte wechselnde Bestandteile:
`'^USt [0-9]{2}/[0-9]{4}$'` für einen Zeitraum oder
`'^Auszahlung ID-[A-Z0-9]+$'` für eine Auszahlungskennung.
Partner (normalisiert), Währung und Richtung müssen auch bei Mustern exakt passen.
**Warnung:** Ein zu breites Muster kann sachfremde Zahlungen als Sonderfall einstufen.
Nur selbst geprüfte, eng begrenzte Muster verwenden; keine pauschalen `.*`-Regeln
oder verschachtelten Wiederholungen (können die Prüfung stark verzögern).
Mit passenden und bewusst unpassenden Zwecken testen. Mehrere passende Regeln
bleiben ein offener Konflikt. Keine Schlagwortregel „Steuer“ und keine pauschale
Regel für sämtliche Umsätze eines Zahlungsdienstes.

`nachweis` bezeichnet die fachlich geprüfte Grundlage, etwa Auszug und Abrechnung
oder Bescheid. Diese Einstellung ersetzt nicht die Prüfung jedes neuen Vorgangs.
Der Status `SONDERFALL` bedeutet einen dokumentierten Vorgang ohne Rechnungszuordnung,
keine Aussage über Betriebsausgabenabzug oder Vorsteuer. Ohne Regel bleibt der Fall offen.
Bei Zahlungsdienst-Auszahlungen zusätzlich Einzelumsätze, Gebühren und Auszahlung
abstimmen, um Einnahmen nicht doppelt zu erfassen. Steuerzahlungen nicht als Rechnung behandeln.

## Ablauf

### Offline-Abgleich

Vom Skill-Ordner aus, mit den eigenen Eingabepfaden:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/abgleich.py" --profil "$STEUER_SKILLS_PROFIL" \
  --umsätze "$STEUER_SKILLS_DATEN/umsatzexport.csv" \
  --belege "$STEUER_SKILLS_DATEN/belegexport.csv"
```

Für neue Vorschläge müssen alle vier Regeln gleichzeitig stimmen. Belege ohne
Rechnungsnummer bleiben dafür ausgeschlossen. Bei bestehenden Verknüpfungen
werden Betrag, Währung, Richtung, gegenseitige IDs und Mehrfachverwendung geprüft;
ein korrekt verknüpfter Kassenbon bleibt ohne Nummer zulässig und erscheint nicht
als Fehler. Nicht verknüpfbare Bons und negative Belege bleiben manuelle Prüffälle.

Regeln für neue Vorschläge:

1. Exakter Bruttobetrag als Absolutwert, gleiche Währung und passende Zahlungsrichtung.
2. Rechnungsdatum und Buchungsdatum höchstens ±3 Tage auseinander.
3. Vollständige Rechnungsnummer im Verwendungszweck, kein Teiltreffer.
4. Gleicher Geschäftspartner, nur Großschreibung und Leerraum werden normalisiert.

Nie Toleranzvorschläge, auch nicht bei einem Cent. Abkürzungen, Intermediärnamen und
Fremdwährungsumrechnung bleiben zur Dokumentprüfung offen. Keine automatische
Gebührenaddition, Teilzahlung oder Sammelzuordnung.

Ausgabe unter `daten_pfad('datev', ...)`:

- `sichere_buchungen.csv`: eindeutige Treffer, bereits bestätigte Verknüpfungen und Profil-Sonderfälle.
- `unsichere_faelle.csv`: Abweichungen, Mehrdeutigkeiten oder ungeklärte Belegzustände mit Grund.
- `fehler.csv`: ungültige Zeilen, doppelte IDs, falsche vorhandene Zuordnungen oder kein belegbarer Treffer.

Alle Listen haben `umsatz_id;beleg_id;status;grund`. Fortschritt `X/Y` erscheint auf
stderr, Zähler auf stdout. Leere Listen enthalten den Kopf. Vor jedem CLI-Lauf werden
vorhandene Listen in `*.veraltet.csv` umbenannt, auch wenn danach Eingaben fehlen
oder ungültig sind. Bereits vorhandene Sicherungen bleiben erhalten; weitere heißen
`*.1.veraltet.csv`, `*.2.veraltet.csv` usw. Nur die drei Namen ohne `veraltet` gehören
zum aktuellen Lauf. Eingaben dürfen nicht auf diesen Ausgabepfaden liegen.
Wiederholungen hängen nichts an und bewirken keine DATEV-Änderung.
Fehlerhafte Einzelzeilen werden gemeldet; ein fehlerhafter Belegbestand sperrt sichere
Zuordnungsvorschläge. Exit 0 bedeutet Auswertung erstellt, nicht Monat abgeschlossen.

### Klickweg nach Prüfung des Plans

Ohne ausdrücklichen Ausführungsmodus `--ausführen` nur lesen und den Plan zeigen.
Das Flag ist die verbindliche Schranke eines späteren Browser-Runners; das gelieferte
Offline-Skript hat absichtlich keinen Schreibmodus. Login immer durch den Nutzer.
Während seiner Anmeldung weder navigieren noch neu laden.

1. Unternehmen online → Banking → eigenes Bankkonto → „Kontoumsätze prüfen“.
   Zeitraum und Statusfilter einstellen. Alle Konten aus dem eigenen Profil berücksichtigen.
   Virtuelle Tabellen zeigen nur sichtbare Zeilen: Vollständigkeit über Export prüfen.
2. Genau den geplanten Umsatz öffnen. Datum, Betrag, Partner und Verwendungszweck
   erneut vergleichen, auch bei einer Suche mit nur einem Ergebnis. Die Umsatz-Schnellsuche
   durchsucht keine Belege. Bestehende Zuordnung zuerst lesen; falsche nicht still lösen.
3. „Zuordnungsvorschlag“ ist unverlässlich. Unter „manuelle Belegsuche“ nach vollständiger
   Nummer oder Dateiname suchen. Dynamische IDs nicht fest verdrahten. Bei fremdem
   iframe den Playwright-Frame verwenden, nicht `contentWindow.document` vom Elternfenster.
4. Beleganzeige auf 100 % / volle Breite stellen und Nummer, Betrag, Datum und Partner
   im Dokument prüfen. Lädt der Beleg nicht: Vorschlagstab öffnen und zurückwechseln.
   Ohne lesbares Dokument keine Ausführung. Das übernimmt im Projekt die steuernde Sitzung.
5. Den geprüften Beleg auswählen und „Ausführen und weiter“ verwenden. **Nie vorher
   einzeln bezahlt oder geprüft setzen.** Der kombinierte Ablauf soll Zuordnung,
   vollständige Zahlung und Prüfung setzen. Teilzahlungen nicht so bearbeiten.
6. Dialoge vollständig lesen. Bei „Belegtyp/Belegkreis abweichend“ stoppen: Zuordnung
   kann erfolgt sein, bezahlt aber fehlen. In Belege → Belegübersicht den konkreten
   Beleg prüfen und nur bei fachlich eindeutigem Typ Rechnungseingang/-ausgang den
   Typ korrigieren. Zurück im Umsatz den tatsächlichen Teilzustand lesen und gezielt
   vervollständigen. Keine pauschale Umtypisierung von „Sonstige“.
7. BEO50006 oder andere Rückfragen niemals allein nach Fehlernummer bestätigen;
   der Kontext kann eine bestehende Zuordnung oder ungespeicherte Eingaben betreffen.
   Bei unbekanntem Dialog, rotem Banner oder geändertem Ablauf stoppen und protokollieren.
8. Nach jedem Schreiben Zuordnung **nach ID**, Bezahlt-Status des Belegs und Geprüft-Status
   des Umsatzes zurücklesen. Ein grüner Haken allein genügt nicht. Zähler können verzögert
   sein; am Beleg prüfen. Bei 1/1 Suchtreffer kann die Detailansicht stehen bleiben:
   nicht nochmals ausführen, erst zurücklesen und dann zur Liste zurückkehren.
9. Sonderfall: Nachweis lesen, sachliche Notiz zum Umsatz und nur den zulässigen
   Geprüft-Status setzen; keine erfundene Rechnungszuordnung. Unklar bleibt ungeprüft.
10. Fortschritt und bestätigten Ist-Zustand privat unter `daten_pfad('datev', ...)`
    protokollieren. Nach Abbruch frisch lesen, bestätigte Fälle überspringen, bei
    unbestätigter Antwort niemals blind wiederholen. Tages-Lesemodus respektieren.

## Grenzen

Keine Kontierung, kein Versand, keine Abgabe. Bestehende Zuordnungen nicht automatisch
lösen, keine Belege löschen. Bank-Aktualisierung kann TAN oder andere externe Vorgänge
auslösen, daher nicht als einfachen Refresh benutzen. Bei Sitzungsauslauf Nutzer erneut
anmelden lassen; bei zwei erfolglosen UI-Versuchen den konkreten Klick an ihn übergeben.
Keine Session-Cookies oder XSRF-Werte speichern. Für diesen Weg werden keine API-Schlüssel
angelegt; falls ein eigener zusätzlicher Dienst Schlüssel benötigt, nur als Umgebungsvariable
oder Nutzer-Secret außerhalb des Repos anlegen.

## Fundstellen

Übernommene Arbeitslogik, Stand 29.12.2026: private Quellabschnitte „DATEV“ und
„Matching-Regeln“ aus dem Buchhaltungs-Handbuch, Skills `buchh-datev-zuordnung`,
`datev-kontoumsatz-lauf`, `datev-api`. Keine privaten Kennungen übernommen.
Die ±3-Tage-Regel ist eine konservative Arbeitsregel, keine gesetzliche Vorgabe.
Dieses Modul trifft keine steuerrechtliche Bewertung. Oberfläche und Dialoge bei
jeder Sitzung neu prüfen; ältere widersprüchliche Einzelschritte sind nicht maßgeblich.
