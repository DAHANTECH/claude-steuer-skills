---
name: datev-belegdaten-nachtrag
description: "Belegdaten nachtragen, leere Rechnungsbeträge oder Rechnungsnummern in DATEV ergänzen und fehlende Zuordnungsvorschläge untersuchen."
---

# Fehlende Belegdaten nachtragen

## Wann verwenden

Vor dem Kontoumsatz-Abgleich und wenn ein hochgeladener Beleg nicht vorgeschlagen wird.
DATEV kann strukturierte Felder leer lassen, obwohl das Dokument oder der Dateiname
lesbar ist. OCR-Vorschläge sind noch keine erfassten Belegdaten. Der Dateiname allein
liefert keine verlässliche Grundlage für den Zuordnungsvorschlag.

## Voraussetzungen je Ausbaustufe

- Stufe 1 von Hand: frischer Belegexport, lesbares Originaldokument, eigenes Profil
  und eigene DATEV-Sitzung. Login und zweiter Faktor durch den Nutzer.
- Stufe 2 automatisch: Playwright für Erfassungsmaske und Read-back; optional Python
  für `scripts/nachtrag.py`. Dieser Helfer plant nur und besitzt keine Netzwerkschnittstelle.

## Einrichtung Schritt für Schritt

1. Profil über `scripts/profil.py` einrichten. Private Beleg- und Planablage über
   `daten_pfad('datev', ...)`; `STEUER_SKILLS_DATEN` außerhalb des Repos setzen.
2. Belege exportieren und fehlende Felder zählen: Bruttobetrag, Währung,
   Rechnungsdatum, Rechnungsnummer, Geschäftspartner. Anzahl und Exportstand notieren.
3. Je Beleg Dokumentstelle und bestätigten Feldwert festhalten. Keine Kennungen im
   Skill speichern. Fehlendes Dokument oder fehlende Angaben: nicht schreiben, Grund nennen.
4. Keine zusätzlichen Zugangsdaten erforderlich. Falls eigene Werkzeuge Schlüssel
   benötigen, legt der Nutzer sie nur als Umgebungsvariable oder eigenes Secret an.
   Cookies und Sitzungstoken bleiben im Browser und werden nicht gespeichert.

## Ablauf

1. Originalbeleg lesen. Werte nicht aus Dateinamen, alten Lieferantenlisten oder
   einer Bankabbuchung ableiten. Die OCR-Konfidenz ist undokumentiert; OCR nur als
   Hinweis und gegen den Originalbeleg prüfen. Historische Vorschlagsgruppen können
   Werte eines anderen Belegs enthalten und sind kein Dokumentnachweis.
2. Unter Belege → Belegübersicht den konkreten Beleg über Nummer bzw. vollständigen
   Dateinamen suchen, ID und Dokument gegenprüfen → „Bearbeiten“.
3. Alle sichtbaren Felder lesen, auch vorbelegte. DATEV kann den Geschäftspartner
   des vorigen Belegs übernehmen und Währung mit EUR vorbelegen. Nur tatsächlich
   leere Felder ergänzen; vorhandene abweichende Werte separat zur Korrektur vorlegen.
   Fehlende strukturelle Felder nicht mit bloßen OCR-Vorschlägen verwechseln.
4. Fremdwährung mit Originalbetrag und Originalwährung erfassen. Nicht den gesamten
   Bankabgang einschließlich Entgelt als Rechnungsbetrag übernehmen. Die Quellen
   widersprechen sich hier; neuere Erfassungsbeobachtungen bestätigen die Originalwährung.
   Umrechnung und Entgelt bleiben separate Nachweise für den manuellen Abgleich.
5. Ohne `--ausführen` ausschließlich den Nachtragsplan zeigen. Ein späterer Browser-
   Runner muss den Schreibaufruf technisch daran binden. Bei autorisierter Ausführung
   die belegten Lücken füllen, Tab zur Feldübernahme auslösen und alle Werte vor dem
   Speichern nochmals lesen. „Speichern und weiter“, Abschlussdialog lesen und bestätigen.
   Keine Bezahlt-/Geprüft-Markierung als Nebenwirkung hinzufügen.
6. Speichern kann den Bearbeitet-Status ändern. Rechnungsposition und Gesamtbetrag
   müssen zusammenpassen. Bei automatischer Schnittstelle erst `datev-schnittstelle`
   durchführen: frisches Editierobjekt und Schreibprojektion aus beobachtetem Dialog,
   keine geratenen Feldreihenfolgen. ID, Versionsstand und genau einen Zielbeleg prüfen.
   Gebuchte, festgeschriebene oder gelöschte Belege nicht automatisch ändern.
7. Danach neu lesen: Betrag, Währung, Datum, Nummer, Partner, Rechnungsposition sowie
   unveränderte Zuordnung, Bezahlt-Status und Belegtyp. Ohne Read-back keine Erfolgsmeldung.
   Bei Widerspruch stoppen; bei Wiederholung bereits richtige Felder überspringen.
8. Frischen Export ziehen, Restlücken zählen und an `datev-zuordnung` übergeben.
   DATEV kann nach dem Nachtrag selbst eine Zuordnung erzeugen; vor dem nächsten
   Schreibschritt deshalb vorhandene Verknüpfungen erneut prüfen.

### Optionaler Offline-Helfer

`scripts/nachtrag.py`: `plane(ist, belegt)` erwartet bestätigte Werte als
`{feld: {"wert": ..., "quelle": ...}}` für `betrag`, `währung`, `datum`,
`rechnungsnummer`, `partner`. Quellen müssen bereits am Dokument geprüft sein;
freier Quelltext allein beweist nichts. Fehlende Nachweise oder Widersprüche sperren
sämtliche Änderungen am Beleg. `bestätige(vorher, nachher, plan)` prüft das Soll und
sämtliche übergebenen unveränderten Felder. Für die Statusprüfung müssen diese in
`vorher` und `nachher` enthalten sein. Der Helfer schreibt keine Dateien.

## Übergabe an den Abgleich

Bei Kassenbons ohne Rechnungsnummer keine Nummer erfinden. Eine bereits bestätigte
Verknüpfung kann `datev-zuordnung` trotzdem prüfen; neue automatische Vorschläge
bleiben ohne Nummer ausgeschlossen. Nach jedem Nachtrag neue Exporte verwenden
und den Abgleich erneut ausführen. Listen mit `.veraltet.csv` und Monatsberichte
mit `.veraltet.json` sind ausschließlich frühere Laufstände.

## Grenzen

Keine Kontierung, kein BU-Schlüssel, keine Steuerbewertung oder automatische Korrektur
bereits gefüllter Felder. Dokument nicht lesbar: offen lassen. Bei BEO50004 oder
unplausiblen Datumsfeldern nicht eigenmächtig Rechnungs-/Leistungsdatum verändern,
sondern den konkreten Konflikt melden. Dialog beim Verlassen auf ungewolltes Speichern prüfen.

## Fundstellen

Stand 29.12.2026: Quellskill `datev-belegdaten-nachtrag`, `datev-kontoumsatz-lauf`
und `DATEV-INTERNE-API.md` (Erfassungsmaske, Vorbelegung, Originalwährung, Read-back).
Historische mandantenspezifische Zahlen und Regeln sind nicht übernommen. Die Anleitung
beschreibt technische Arbeitsschritte, keine steuerrechtliche Zulässigkeitsprüfung.
