---
name: monatsabschluss
description: "Monatsabschluss, Monat abgleichen, fehlende Belege und offene DATEV-Fälle prüfen und die Übergabe an steuerpaket-de vorbereiten."
---

# Monat vollständig abgleichen

## Wann verwenden

Für einen ganzen Kalendermonat, bevor das Steuerpaket als geprüft übergeben wird.
Jede Bankbewegung betrachten, nicht nur vorhandene Belege oder ungeprüfte Umsätze.
Der Bericht ist ein Arbeitsnachweis und keine Festschreibung in DATEV.

## Voraussetzungen je Ausbaustufe

- Stufe 1 von Hand: vollständige Auszüge aller Konten und Zahlungsdienste, vollständiger
  aktueller DATEV-Belegexport, Originalbelege und dokumentierte offene Fälle.
- Stufe 2 automatisch: Python 3.12 mit Projektabhängigkeiten und installiertes Modul
  `datev-zuordnung`. Exporte in dessen Austauschformat. Aktuelle Zustände einschließlich
  Verknüpfungen, Bezahlt, Geprüft, Verbucht und Dokumentprüfung müssen bekannt sein.

## Einrichtung Schritt für Schritt

1. Firmenprofil mit dem Projektwerkzeug einrichten und prüfen. Das Skript lädt es über
   `lade` und `profil_pfad`; `--profil` ist möglich. Kein zusätzliches Monatsschema nötig:
   Prüfstände sind Laufdaten, keine dauerhaften Firmenangaben.
2. `STEUER_SKILLS_DATEN` auf eine private Ablage außerhalb des Repos setzen. Eingaben,
   Nachweise und Berichte dort speichern. Login nur durch den Nutzer. Keine weiteren
   Zugangsdaten nötig; eigene Zusatzdienste ausschließlich über Umgebungsvariablen
   oder Nutzer-Secrets einrichten.
3. Exportvollständigkeit durch die aktuellen Gesamtzahlen der Quellen belegen.
   DATEV-Footer „X von Y“ bzw. API-Pagination vollständig prüfen, Filter kontrollieren.
   Der Name „Vollexport“ ist kein Beweis. Daten aus früheren Monaten nicht als Ersatz nehmen.
4. Nachweis-JSON mit folgenden Pflichtfeldern aus den tatsächlich geprüften Quellen
   erstellen. Zahlen und Datumsangaben niemals aus Annahmen ergänzen:

| Feld | Inhalt |
|---|---|
| `monat`, `von`, `bis` | `JJJJ-MM`, erster und letzter Kalendertag als ISO-Datum |
| `stand` | Datum des verifizierten Scans, frühestens Monatsende +3 Tage und höchstens zwei Tage alt |
| `bank_anzahl` | Unabhängig abgelesene Zahl sämtlicher Bankbewegungen des Monats |
| `beleg_anzahl` | Unabhängig abgelesene Gesamtzahl des gelieferten Belegexports |
| `alle_konten` | `true` nur nach Bestandsprüfung aller Firmenkonten und Zahlungsdienste |
| `belegexport_vollständig` | `true` nur nach Zählvergleich mit DATEV |
| `quellen_geprüft` | `true` nach Prüfung von Zeitraum, Originalnachweisen und Statusfeldern |
| `summe_eingang`, `summe_ausgang` | Positive Dezimalstrings aus unabhängigem Kontoauszug, ohne Tausendertrenner |
| `auszugsquelle` | Konkreter Verweis auf den unabhängig geprüften Auszug |

Summen nicht aus denselben CSVs als vermeintliche Zweitprüfung zurückrechnen.
Der schlanke Abschluss unterstützt nur eine gemeinsame Währung je Lauf, keine Addition
von Währungen. Getrennte Konten können im Export zusammengeführt werden, IDs müssen dann
kontenübergreifend eindeutig sein. Zahlungsdienst-Auszahlungen als Umbuchung abstimmen,
nicht nochmals als Verkauf zählen. Für gemischte Währungen den Abschluss manuell prüfen.

## Ablauf

1. Posteingänge, Rechnungen und Gutschriften vollständig erfassen. Nicht erkannte
   Dokumente auflösen und fehlende Belege konkret beschaffen. Keine automatischen
   Eigenbelege und keine privaten Ausnahmen aus der Quellfirma übernehmen.
2. Bank-/Zahlungsdienststände nach Monatsende aktualisieren lassen. Auszüge und
   Belegexporte vollständig prüfen, Dokumentinhalt mit strukturierten Daten vergleichen.
3. `datev-belegdaten-nachtrag` durchführen, danach frischen Export ziehen.
4. `datev-zuordnung` ausführen. Sichere Treffer am Originalbeleg prüfen; nur mit
   `--ausführen` darf ein separater Browser-Runner tatsächlich ändern. Jeden Fall
   zurücklesen. Offene Fälle mit konkretem Grund und nächstem Schritt festhalten.
5. Vom Skill-Ordner aus den lokalen Monatsbericht erzeugen:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/abschluss.py" JJJJ-MM --profil "$STEUER_SKILLS_PROFIL" \
  --umsätze "$STEUER_SKILLS_DATEN/umsatzexport.csv" \
  --belege "$STEUER_SKILLS_DATEN/belegexport.csv" \
  --nachweis "$STEUER_SKILLS_DATEN/monatsnachweis.json"
```

Das Skript schreibt `daten_pfad('datev', 'abschluss_JJJJ-MM.json')`. Jahr und Monat
werden gemeinsam gefiltert; die Belegsuche bleibt monatsübergreifend. Ein am Monatsrand
passender Beleg darf im Nachbarmonat liegen. Vorhandene Verknüpfungen im gesamten
mitgelieferten Bankbestand verhindern Doppelverwendung. Nicht abgleichbare Belege
sperren nur, wenn ihr Datum im Monat liegt oder ihre `umsatz_id` auf eine Bewegung
des Monats zeigt. Andere Monate sperren nicht allein durch solche Belege.
Korrekt verknüpfte Bons ohne Rechnungsnummer werden regulär nach ihren Statusfeldern
gewertet. Sämtliche gelieferten Belege zählen weiterhin für `beleg_anzahl`.

| Berichtsliste | Bedeutung und nächster Schritt |
|---|---|
| `erledigt` | Exakt passender Beleg, gegenseitige Verknüpfung bestätigt, bezahlt, verbucht, Inhalt und Umsatz geprüft |
| `offen_in_datev` | Belegkandidat oder Konflikt vorhanden; Daten/Zuordnung/Verbuchung prüfen |
| `lücken` | Kein belegbarer Treffer im Export; Original beschaffen und erneut prüfen |
| `nicht_abgleichbar` | Manuelle Belegfälle mit Datum im Monat oder Umsatzverweis auf eine Monatsbewegung |
| `sonderfälle` | Dokumentierte Profilregel ohne Rechnungszuordnung und Umsatz bereits geprüft |

6. Jede Lücke und jeden offenen Fall klären, nach Änderung neue Exporte und neuen
   Nachweis erzeugen. Ein Beleg im Posteingang ist nicht automatisch verbucht.
   Einnahmen ohne Beleg werden nicht pauschal als „nicht anwendbar“ ausgeschlossen.
   Sonderfälle gelten nur nach den expliziten Profilregeln aus `datev-zuordnung`.
7. `BEREIT_ZUR_ÜBERGABE` entsteht nur ohne Sperren. Exit 0: Bericht bereit;
   Exit 2: Bericht erstellt, Abschluss gesperrt; Exit 1: Eingaben fehlen/ungültig,
   keine neue Ausgabe. Vor dem Lauf wird der bisherige Bericht in
   `abschluss_JJJJ-MM.veraltet.json` umbenannt. Vorhandene Sicherungen werden nicht
   überschrieben; weitere erhalten `.1.veraltet.json`, `.2.veraltet.json` usw.
   Dadurch bleibt bei Exit 1 kein alter Bericht unter dem aktuellen Namen zurück.
   Eingaben dürfen nicht auf dem Berichtspfad liegen. Jeder neue Bericht enthält
   `erstellt` als ISO-Zeitstempel in UTC und `nachweis.stand` als geprüftes Scandatum,
   auch bei Exit 2. Wiederholungen bewirken keinerlei externe Buchung.
8. Bei DE-Profil an `steuerpaket-de` übergeben: Monat, geprüfte Eingaben, Bericht,
   Originalnachweise, dokumentierte Sonderfälle und Summenkontrolle. Ist das Modul
   noch nicht installiert, Übergabe als offen melden, keine Ersatzberechnung erfinden.
   AT-Profil nicht ungeprüft an ein deutsches Steuerpaket weitergeben.
9. Paketprüfung und gegebenenfalls Abgabenvorbereitung im zuständigen Modul durchführen.
   Abgaben schickt immer der Nutzer selbst ab. Kein automatischer Mailversand,
   kein DATEV-Upload oder Festschreiben durch dieses Skript.

## Grenzen

Der Bericht bestätigt die Konsistenz der gelieferten Daten, nicht die Echtheit einer
frei eingegebenen Bestätigung. Quellenprüfung und Sichtprüfung obliegen der steuernden
Sitzung. Teilzahlungen, Sammelzahlungen, Umrechnung und unklare Sachverhalte bleiben
offen. Ungeklärte Fälle werden nicht über eine pauschale Restpostenfreigabe verborgen.
Keine Fristen-, Umsatzsteuer- oder Gewinnermittlungslogik in diesem Modul; einschlägige
steuerliche Regeln mit aktuellem Rechtsstand im zuständigen Fachmodul prüfen.

## Fundstellen

Arbeitslogik, Stand 29.12.2026: `buchh-monatsabschluss`, `buchh-monats-reconciliation`
und dessen `scripts/recon_month.py`: kontoauszugsgetriebener Abgleich, drei Aktionslisten,
separat klassifizierte Sonderfälle, erneute Prüfung nach Beschaffung. Scan-Frische ist
hier eine technische Arbeitsregel, keine gesetzliche Frist. Private Index-/Verifikations-
Bibliotheken, Konten, Versandwege und Finanzgedächtnis-Anbindungen nicht übernommen.
