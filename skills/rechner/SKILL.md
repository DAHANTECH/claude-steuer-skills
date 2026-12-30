---
name: rechner
description: "Jahresendrechner, Ausgabe vor Jahresende vorziehen, lohnt sich der Kauf, GmbH oder Einzelunternehmen, Rechtsform wechseln, Fixkosten, Break-Even und Finanzrechner. Drei lokale Rechner mit belegter Vorbelegung."
---

# Rechner

## Wann verwenden

Wenn der Nutzer einen Kauf vor dem Jahresende, seine freie Liquidität, steuerliche Rücklagen,
einen Rechtsformwechsel oder den notwendigen Umsatz für seine Firmen- und Privatkosten vergleichen will.
Erst Eingaben und Zeitraum klären, dann Szenarien vergleichen. Die Rechnung ist eine Schätzung.

## Voraussetzungen je Ausbaustufe

- **Stufe 1, von Hand:** Python 3 und ein Browser. Der fertige Build liegt unter `app/`; Node ist nicht nötig.
  Werte auf Grundlage eigener Unterlagen eintragen. JSON-Exporte sichern die Browserdaten.
- **Stufe 2, automatisch:** eingerichtetes Firmenprofil und die Python-Umgebung des Plugins
  mit dessen bestehenden Abhängigkeiten. `scripts/vorbelegung.py` liest das Profil über
  `profil.lade` und `profil.profil_pfad`. Übergaben liegen unter `profil.daten_pfad('steuerpaket')`.
- Keine Anmeldung, Datenbank, API-Schlüssel oder kostenpflichtigen Dienste erforderlich.
  Der lokale HTTP-Server liefert nur Dateien aus; die Berechnungen laufen vollständig im Browser.

## Einrichtung Schritt für Schritt

1. Profil und Unterlagen prüfen. Für Österreich diese deutschen Rechenmodelle nicht verwenden.
2. Optional belegte Rechnerangaben als `rechner-uebergabe.json` im Steuerpaket-Ordner ablegen.
   Es gilt exakt das unten beschriebene Format. Keine Beträge aus Umsatzsteuer-Kennzahlen als Gewinn ausgeben.
3. Vorbelegung erzeugen:
   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/vorbelegung.py"
   ```
   Ein anderes Profil wird mit `--profil PFAD` gelesen. Fehlende Angaben bleiben weg. Eine ältere
   Vorbelegung wird als `vorbelegung.json.bak` gesichert und ersetzt.
   Widersprüchliche Übergaben stoppen den Lauf. Eine abweichende bestehende Vorbelegung wird nicht überschrieben.
4. App starten:
   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/start.py" --öffnen
   ```
   Die Adresse wird ausgegeben. Der Server bindet ausschließlich an `127.0.0.1` und endet mit Strg+C.
   Standardport ist 8765, bei Belegung wird ein freier Port gewählt. `--port 0` wählt immer einen freien Port.
   Ohne `--öffnen` bleibt der Browser geschlossen. Der Starter braucht nur die Standardbibliothek.
5. Derselbe Browser und Port verwenden denselben Speicher. Ein anderer Port oder Browser hat eigene Daten.
   Vor einem Wechsel über „Daten exportieren“ sichern und danach „Daten importieren“ benutzen.

## Import mit einem KI-Agenten

1. In der App „Mit KI-Agent importieren“ wählen und den Auftragstext kopieren.
2. Den Auftrag einem beliebigen KI-Agenten geben. Er liest Profil, Steuerpaket-Übergabe und,
   falls vorhanden, Bankexport. Unbekannte Angaben lässt er weg.
3. Der Agent prüft und schreibt seine JSON-Datei mit
   `python skills/rechner/scripts/agent_import.py --eingabe <datei.json>`.
   Ohne `--eingabe` liest das Skript von stdin. `--prüfen` prüft nur und schreibt nichts.
   Das Format entspricht der Vorbelegung unten. Das Ergebnis liegt unter
   `daten_pfad('rechner', 'import.json')`; eine vorhandene Datei wird als `import.json.bak` gesichert.
4. In der App „Neu laden“ wählen, die angebotenen Werte ansehen und die Übernahme bestätigen.
   Erst danach werden die enthaltenen Felder und Kostenlisten ersetzt.

## Format der Vorbelegung

Die Datei liegt unter `daten_pfad('rechner', 'vorbelegung.json')` und wird als `./vorbelegung.json` ausgeliefert.
Alle Felder sind optional. Zahlen sind JSON-Zahlen mit Dezimalpunkt; fehlend bedeutet unbekannt, nicht null.
Eine vorhandene Datei wird vor dem Rendern geprüft. Ohne Datei startet die App ohne Kosten oder Gewinnangaben.
Bei vorhandenen Browserdaten erscheint „Vorbelegung verfügbar“ mit einem Übernahmeknopf.
Die bestätigte Übernahme ersetzt nur enthaltene Felder und die enthaltenen Kostenlisten.

| Feld | Bedeutung |
|---|---|
| `jahr` | Planjahr 2024 bis 2027; ohne Angabe Modelljahr 2026 |
| `gewinn_vorjahr` | Belegter Vorjahresgewinn; als Referenz gespeichert, keine automatische Hochrechnung |
| `gewinn_bisher` | Belegter Gewinn bisher; Jahresend-Grundlage und Finanzrechner-Eingabe, kein Jahresergebnis |
| `familienstand` | Profilwert, beispielsweise `ledig` oder `verheiratet` |
| `zusammenveranlagung` | Boolean; steuert Splitting im Finanz- und Fixkostenrechner, nicht allein der Familienstand |
| `kinder` | Ganze nicht negative Anzahl |
| `kirchensteuer` | Boolean; bei true ist `bundesland` erforderlich |
| `bundesland` | Vollständiger Name; Bayern/Baden-Württemberg ergeben 8 %, übrige deutsche Länder 9 % |
| `gewerbesteuer_hebesatz` | Optionaler Hebesatz in Prozent; kommunalen Wert belegen |
| `fixkosten_firma`, `fixkosten_privat` | Listen aus `name`, `betrag`, `turnus`, `vorsteuer` |

`turnus`: `monatlich`, `vierteljährlich`, `jährlich`, `einmalig`. `betrag` bezeichnet die Zahlung je Turnus.
Jährlich wird durch 12, vierteljährlich durch 3 geteilt. `vorsteuer` ist ein Boolean, kein Steuerbetrag.
Bei Firma gilt der eingegebene Betrag als Nettokostenansatz; Vorsteuer wird separat modelliert.
Einmalige Firmenpositionen sind gekennzeichnet; einmalige Privatpositionen werden mit Monatslast 0 gespeichert.
Deren ursprünglicher Betrag bleibt im Export erhalten und muss im Jahresendrechner als Zahlung geplant werden.

Vollständig erfundenes Formatbeispiel für Sonnenfeld Naturwaren, keine vorgeschlagenen Startwerte:

```json
{
  "jahr": 2026,
  "familienstand": "ledig",
  "kirchensteuer": false,
  "fixkosten_firma": [
    {"name": "Software-Abo", "betrag": 37, "turnus": "monatlich", "vorsteuer": true}
  ]
}
```

Das aktuelle Steuerpaket liefert `kennzahlen.json` mit Umsatzsteuer-Kennzahlen. Aus deren eindeutigem `zeitraum` wird ausschließlich das Jahr übernommen. Die Kennzahlen enthalten keinen
belegten Gewinn und werden deshalb nicht umgedeutet. Gewinn und Kosten kommen nur aus ausdrücklich
bereitgestellten `rechner-uebergabe.json`. Mehrere Dateien dürfen sich nicht widersprechen. Keine personenbezogenen Daten ins Paket schreiben.

## Ablauf

1. Belegte Eingaben, fehlende Angaben und Modellannahmen getrennt benennen.
2. **Jahresendrechner:** Kontostand, Gewinn bisher, Vorauszahlungen, offenen Steuerbedarf und Hebesatz prüfen.
   Frei benennbare Zahlungen mit „jetzt / Folgejahr“ vergleichen. Rücklagen aktivieren und Liquiditätsverlauf prüfen.
   Eine Vergütung kann frei benannt werden; Empfängerbesteuerung ist nur ein gesondertes Modell.
3. **Finanzrechner / Rechtsform:** Einzelunternehmen und GmbH mit demselben Gewinn vergleichen.
   Geschäftsführergehalt, Splitting, Kirchensteuer, Gewerbesteuer und Budget bewusst einstellen.
   Vorjahresgewinn nur als Vergleich heranziehen; Gewinn bisher nicht ungeprüft auf zwölf Monate hochrechnen.
4. **Fixkosten / Break-Even:** Firmen- und Privatkosten prüfen, Deckungsmarge eintragen, Monatsmatrix und
   Kostensprünge ansehen. Ohne Deckungsmarge ist kein belastbarer Break-Even bestimmbar.
5. **Bankimport:** CSV im Fixkosten-Importdialog auswählen. Bankdateien brauchen Buchungsdatum/Buchungstag,
   Empfänger/Auftraggeber, Verwendungszweck und Betrag mit Vorzeichen. Kostenlisten brauchen `Name;Betrag`
   (Monatsbetrag), optional `Kategorie`. UTF-8 verwenden. Kommata und Semikolons werden unterstützt.
   Die Analyse trennt Einzahlungen, Steuertermine, Kartensammelbuchungen und wiederkehrende Ausgaben.
   Eigene Konten selbst erkennen; keine Kontoinhaberliste ist voreingestellt. Nur geprüfte wiederkehrende
   Positionen übernehmen. Firma/Privat, Vorsteuer und Monatsbetrag bleiben Nutzerentscheidungen.
   Vorschau schreibt nichts. Wiederholter Import aktualisiert gleiche Namen/Kategorien statt sie zu verdoppeln.
6. **Ist-Daten als JSON:** Die serverseitige Beleg-/Bank-/Steuerkalender-Auswertung entfällt. Belegte Ist-Werte
   können manuell eingegeben oder in einem vollständigen App-Export importiert werden. Exportformat:
   `{"format":"steuer-rechner","version":1,"werte":{...}}`, wobei jeder Schlüssel mit `steuer-rechner:` beginnt
   und jeder Wert ein serialisierter String ist. Der Schlüssel `steuer-rechner:daten` enthält das lokale
   API-Abbild. Unter `/jahresendrechner/2026/ist` stehen `kontostand`, `gewinnBisher`, `vorauszahlungenEst`,
   `vorauszahlungenGewst`, `hebesatz`, `ueberschussRuhigMonat`, `vorauszahlungenFolgejahr`.
   Jeder Ist-Wert hat `wert` (Zahl oder null), `quelle` und `stand` (Datum oder null).
   `vorauszahlungenFolgejahr.wert` ist null oder ein Objekt aus `gewstQuartal`, `estQuartal`,
   `ustSondervorauszahlung` mit Zahl oder null. Ausgangspunkt immer ein exportierter Stand, keine Struktur raten.
7. Ergebnisse exportieren. Mit den Skills `steuergestaltung` und `vermoegensschutz` im Umfang der jeweiligen Profilfreigaben verbinden:
   mögliche Gestaltung, Liquiditätswirkung, Bindungsdauer und offene Nachweise besprechen, nichts automatisch umsetzen.

## Grenzen

Keine Steuerberatung. Modellstand 2026 aus der übernommenen Implementierung, keine neue fachliche Freigabe.
Der Jahresendrechner verwendet das ursprüngliche Einzelveranlagungsmodell ohne Kirchensteuer und Kinderfreibetragsprüfung.
Für Splitting und Kirchensteuer den Finanzrechner benutzen. Jedes Jahr rechnet mit seinem Tarif (`TARIFE`);
für 2027 ist die Einkommensteuer noch nicht amtlich (Einkommensteuerreformgesetz 2027 bis 29.12.2026 nicht
verabschiedet), daher Werte 2026; Kranken- und Pflegeversicherung mit den amtlichen Werten 2027. Die App zeigt das an.
Für Planjahr 2027 übernimmt der Fixkostenrechner die Monatswerte 2026 als Kostenbasis.
Der Rechtsformvergleich ersetzt keine Gründungs-/Umwandlungsberatung und keine vollständige Sozialversicherungsprüfung.
Die Übernahme von Zahlungsterminen, Bilanz/AfA, IAB und Sonderabschreibung muss fachlich geprüft werden.

Schritt 3 „Tipps & Videos“ im Fixkostenrechner verweist auf öffentliche YouTube-Videos. Vor einem Klick lädt die
App nichts von YouTube, auch keine Vorschaubilder; erst der Klick spielt das Video über youtube-nocookie.com ab
(einziger in der CSP erlaubter Frame-Host). Die persönlichen Tipps erscheinen, sobald Deckungsmarge und
Wunsch-Netto in Schritt 2 eingetragen sind.

Entfallen: Login, Tarifstufen, Mandantenwahl, App-Navigation, Drive, DATEV-Abgleich, Server-Belegaggregation,
KI-/PDF-/Excel-Import. CSV und JSON bleiben lokal. Keine automatische Klassifizierung
als Betriebsausgabe. Bankanalyse berücksichtigt maximal 8.000 Bewegungen und 400 Empfängergruppen pro Datei.

## Fundstellen

Tarifstände 2026 und 2027, recherchiert am 29.12.2026. Alle Werte stehen mit Fundstelle in `TARIFE` in
`apps/rechner/src/lib/tax/estimate2026.ts`; ein neues Jahr bekommt dort einen eigenen Eintrag. Rechtsstand vor einer Entscheidung erneut prüfen:

- Einkommensteuer/Splitting: § 32a EStG; Gewerbesteueranrechnung: § 35 EStG.
- Gewerbesteuer: §§ 11 und 16 GewStG, kommunaler Hebesatz individuell.
- Solidaritätszuschlag: §§ 3 und 4 SolzG 1995.
- Körperschaftsteuer: § 23 KStG; Ausschüttung: § 32d EStG (Modellannahmen prüfen).
- Zahlungstag bei EÜR: § 4 Abs. 3 und § 11 EStG; Zehntagesregel im Einzelfall prüfen.
- Investitionsabzugsbetrag/Sonderabschreibung: § 7g EStG; Abschreibung/GWG: §§ 7 und 6 Abs. 2 EStG.
- Vorsteuer: § 15 UStG. Kirchensteuer: jeweiliges Landesrecht, persönlichen Satz prüfen.
- Kranken- und Pflegeversicherung: §§ 240, 241, 243 SGB V, § 55 SGB XI; Rechengrößen 2027: BGBl. 2026 I Nr. 387;
  durchschnittlicher Zusatzbeitrag 2027: BAnz AT 30.10.2026 B5.

## Herkunft und Lizenz

Oberflächen, Rechenkerne und zugehörige Tests stammen aus FYNESTRA, Lizenz AGPL-3.0, gleicher Urheber.
Anpassungen: lokale Datenadapter, neutrale Startzustände, Bankanalyse in TypeScript und lokale Auslieferung.
Der Lizenztext liegt in `LICENSE`; dieser Rechner einschließlich Anpassungen wird unter AGPL-3.0 bereitgestellt.
Quelltext: github.com/DAHANTECH/claude-steuer-skills, Verzeichnisse `apps/rechner` und `skills/rechner`.
