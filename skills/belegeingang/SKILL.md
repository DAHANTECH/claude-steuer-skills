---
name: belegeingang
description: "Belegeingang einrichten und prüfen: Gmail-Belege nach Drive übernehmen, nach Monat sortieren, Rechnungen umbenennen und per DATEV-Upload-Mail versenden. Auslöser: Belegeingang, Gmail zu Drive, Belege sortieren, DATEV-Upload, Rechnungen automatisch ablegen."
---

# Belegeingang

## Wann verwenden

Für einen wiederholbaren Eingang von PDF- und TIFF-Belegen aus Gmail, eine Monatsablage
nach Belegdatum und den ausdrücklich freigegebenen Versand an DATEV Unternehmen online.
**Stufe 2 liest fehlende Belegdaten aus lesbaren PDFs mit `pypdf`.**
Datum, Bruttobetrag und Rechnungsnummer werden aus beschrifteten Textzeilen ergänzt.
Partner kommen vorrangig aus vorhandenen Metadaten oder dem Absendernamen in der
Drive-Beschreibung, sonst aus dem PDF-Kopf vor dem Empfängerblock.
Unsichere Belege bleiben mit Hinweis zur Prüfung im Eingang. Prüfbedarf allein ergibt
Exit 0 und einen erfolgreichen Laufmonitor-Ping; echte Fehler ergeben Exit 1.

Upload bedeutet Übermittlung, weder bestätigten DATEV-Eingang noch Buchung oder Abgabe.

Die Skripte laden das Firmenprofil über `scripts/profil.py` im Paket. Alle Einstellungen
gehören nach `module.belegeingang`. `beispiel.yaml` enthält nur den Inhalt dieses Abschnitts.
Keine Zugänge oder Firmendaten in diese öffentliche Vorlage schreiben.

## Voraussetzungen je Ausbaustufe

**Stufe 1, von Hand:** Gmail, Google Drive, Firmenprofil und geprüfte Rechnungen.
Optional DATEV Unternehmen online mit eingerichteter Upload-Mail-Adresse.

**Stufe 2, automatisch:** Python 3.12 mit den Paketabhängigkeiten, Apps Script mit erweitertem
Drive-Dienst v3, Google-Cloud-Projekt mit aktivierter Drive API und Service-Account,
GitHub Actions. Die Drive-Umsetzung benötigt zusätzlich `google-api-python-client` und
`google-auth`. Lokal und in Tests sind diese Bibliotheken nicht erforderlich.

Service-Accounts besitzen keinen eigenen Drive-Speicher. Für das automatische Anlegen von
Monatsordnern eine **geteilte Ablage** verwenden und dem Service-Account ausreichende Rechte
zum Erstellen und Verschieben geben. Bei „Meine Ablage“ die Eingangs-, Ablage- und benötigten
Monatsordner vorab als Nutzer erstellen und für den Service-Account freigeben. Ein fehlender
Monatsordner kann dort zum Fehler führen. Berechtigungen zuerst mit getrennten Testordnern prüfen.
Kein stiller Wechsel auf andere Zugangsdaten.

## Einrichtung Schritt für Schritt

### 1. Profil und Ordner, Stufe 1

1. `beispiel.yaml` unter `module.belegeingang` in das eigene, nicht versionierte Firmenprofil
   übernehmen. `eingang` und `monatsablage` sind unterschiedliche einfache Ordnernamen unter
   derselben Wurzel. Monatsunterordner heißen `JJJJ-MM`.
2. In Drive den eigenen Buchhaltungsordner sowie die beiden Unterordner anlegen. Die Wurzel-ID
   nur beim Nutzer hinterlegen, nie in der Vorlage.
3. In Gmail einen Filter für die eigenen Belegabsender und Anhänge erstellen. Als Aktion das
   Label aus `gmail.label` zuweisen. Ausschlussdomains sowie unerwünschte Betreff- und
   Anhangtexte im Profil pflegen. Die Muster sind **Teilzeichenfolgen ohne Groß-/Kleinschreibung**,
   keine regulären Ausdrücke. Domains schließen auch ihre Subdomains aus, keine ähnlich benannten Domains.
4. Anhänge von Hand in den Eingang speichern. Belegdatum, Partner, Betrag einschließlich
   Währung und Rechnungsnummer am Dokument prüfen. Dann nach dem Belegmonat ablegen.
5. Benennung gemäß `benennung`; jedes der vier Felder muss genau einmal vorkommen.
   Betrag mit zwei Nachkommastellen und dreistelliger Währung, z.B. im **erfundenen** Namen
   `2026-02-14_Musterbüro_42,37EUR_R-8.pdf`. Negative Beträge bleiben negativ.

Für die lokale Umsetzung `ablage: lokal` setzen. Der Eingang liegt unter
`daten_pfad('belegeingang') / eingang`, die Ablage daneben. `STEUER_SKILLS_DATEN` bestimmt den
Datenstamm; ohne diese Variable gilt der gemeinsame Paketstandard. `STEUER_SKILLS_PROFIL`
oder `--profil` bestimmt das Firmenprofil. In Stufe 1 bleiben diese Schritte auch vollständig
von Hand möglich.

### 2. Belegmetadaten bereitstellen

Die schlanke Fassung liest keine beliebigen PDFs aus. Sie übernimmt verlässliche Metadaten
oder das eindeutige Eingangsformat `{datum}_{partner}_{betrag}_{nummer}` wie oben. Auch das
im Profil konfigurierte Ausgabeformat wird eingelesen, damit ein abgebrochener Lauf nach dem
Umbenennen fortgesetzt werden kann. Umlaute bleiben erhalten; Pfad- und Steuerzeichen werden ersetzt.

Bei anderen Originalnamen die vier Angaben am Beleg prüfen und bereitstellen:

- **Lokal:** `metadaten.json` unter `daten_pfad('belegeingang')`, ein Objekt mit SHA-256 des
  unveränderten Dateiinhalts als Schlüssel. Der Wert enthält `datum`, `partner`, `betrag`,
  `nummer`; optional `absender` und `betreff`. Die Inhaltskennung lässt sich mit
  `hashlib.sha256(datei.read_bytes()).hexdigest()` ermitteln. Die Datei bleibt im privaten Datenordner.
- **Drive:** In der Dateibeschreibung ein JSON-Objekt `{"belegeingang": {...}}` mit denselben
  Feldern pflegen. Apps Script trägt dort zunächst nur `absender` und `betreff` ein.
  Diese Felder beim Ergänzen erhalten, damit Ausschlüsse weiter wirken.

Datum als `JJJJ-MM-TT`, Betrag als Zeichenfolge einschließlich Währung schreiben. Beispielinhalt
für einen Metadateneintrag, ausschließlich erfunden:

```json
{"datum":"2026-02-14","partner":"Musterbüro","betrag":"42,37EUR","nummer":"R-8"}
```

Fehlende Felder ergänzt die PDF-Erkennung, ohne vorhandene Angaben zu überschreiben.
Rechnungsdaten werden als `TT.MM.JJJJ`, `JJJJ-MM-TT` oder mit englischem Monatskürzel
(z.B. `14 Feb 2026`) erkannt. Für Beträge funktionieren deutsche und englische Trennzeichen
(`1.234,56` bzw. `1,234.56`). Nur beschriftete Gesamt-/Summe-/Total-Zeilen mit eindeutiger
Währung (EUR/€, USD, GBP oder CHF) liefern einen Bruttobetrag; Netto- und Zwischensummen
werden ausgeschlossen. Widersprüchliche Treffer bleiben offen. Es gibt keinen EUR-Standardwert,
keine Größtwertschätzung und keinen Ersatz des Rechnungsdatums durch das Maildatum.
Der Absendername muss in der Beschreibung als `absender` mit Mail-Adresse vorliegen;
aus einer bloßen Mail-Adresse wird kein Firmenname geraten.

Unvollständige, ungültige oder nicht lesbare Belege bleiben als „prüfen“ im Eingang.
Die Ausgabe nennt den Prüfbedarf, der Lauf endet mit Exit 0. Bei `--ausführen` wird zusätzlich
`daten_pfad('belegeingang', 'prüfen.json')` aktualisiert: eine private Liste mit Dateiname,
Status und Bereich (`sortieren` oder `datev`). Jeder Bereich ersetzt nur seine eigenen Einträge;
erledigte Einträge verschwinden beim nächsten erfolgreichen Lauf dieses Bereichs.
Ohne `--ausführen` bleibt es bei der Ausgabe, es wird keine Liste geschrieben.
Schreibfehler der Liste sind echte Fehler und führen zu Exit 1.

### 3. Apps Script, Stufe 2

1. Auf `script.google.com` ein eigenes Projekt anlegen und `vorlagen/gmail_zu_drive.gs` einfügen.
2. Unter „Dienste“ die **Drive API v3** hinzufügen. Die Drive API auch im zugehörigen Cloud-Projekt
   aktivieren, falls das Projekt einen eigenen Cloud-Zugang nutzt.
3. Unter Projekteinstellungen die folgenden Script Properties setzen:

   | Eigenschaft | Wert |
   |---|---|
   | `BELEGEINGANG_JSON` | JSON des vollständigen Profilabschnitts `module.belegeingang` |
   | `DRIVE_WURZEL_ID` | ID des Ordners mit Eingang und Monatsablage |
   | `AUSFÜHREN` | zuerst `nein`; erst nach geprüftem Probelauf `ja` |

   JSON kann lokal aus dem YAML-Profil erzeugt werden. Geheimnisse gehören weder in den
   Quellcode noch in Git. Nach Profiländerungen die Property erneut übertragen.
4. `gmailZuDrive` manuell starten, die Google-Berechtigungen prüfen und erteilen.
   Mit `AUSFÜHREN=nein` liest das Script nur und meldet die Anzahl geeigneter neuer Anhänge.
5. Nach Freigabe `AUSFÜHREN=ja` setzen, erneut starten und den Eingang prüfen.
6. `triggerEinrichten` einmal ausführen. Der tägliche Trigger verwendet
   `zeitplan.gmail_stunde_utc` in UTC. Apps Script führt innerhalb eines Zeitfensters aus,
   nicht minutengenau. Vorhandene Trigger werden nicht doppelt angelegt. Eine geänderte Stunde
   im Trigger-Menü aktualisieren und doppelte Trigger vermeiden.
7. Script-Ausführungen und Google-Fehlermeldungen beobachten. Das Suchfenster umfasst
   `suchzeitraum_tage + puffer_tage`. Nach längerem Ausfall das Fenster vorübergehend vergrößern.

Anhänge bekommen eine stabile Quellenkennung in privaten Drive-Dateieigenschaften. Sie bleibt
beim Umbenennen und Verschieben erhalten. Zusätzlich merken Script Properties die letzten
400 übernommenen Quellenkennungen, damit auch endgültig gelöschte Anhänge nicht erneut erscheinen.
Ältere Kennungen werden verdrängt; bei mehr als 400 Übernahmen im Suchfenster können endgültig
gelöschte Altanhänge erneut erscheinen. Dateien im Papierkorb werden weiterhin erkannt. Ein Abbruch beim zweiten Anhang wiederholt den ersten
nicht. Das gleiche Apps-Script-Projekt weiterverwenden: Bei einem neuen Projekt sind private
Dateieigenschaften möglicherweise nicht sichtbar. Inhalte, die in verschiedenen Nachrichten
erneut eintreffen, erkennt anschließend die Sortierung als Dubletten.

### 4. Service-Account und GitHub-Workflow

1. In einem eigenen Google-Cloud-Projekt die Drive API aktivieren, einen Service-Account anlegen
   und dessen JSON-Schlüssel sicher herunterladen. Eingang und Monatsablage bzw. die geteilte
   Ablage für seine Mail-Adresse freigeben. Für Produktionsdaten nur die erforderlichen Ordner freigeben.
2. In den GitHub-Repository-Einstellungen unter Secrets and variables → Actions anlegen:
   `GOOGLE_SERVICE_ACCOUNT_JSON` (vollständiges Schlüssel-JSON), `DRIVE_WURZEL_ID` und
   `FIRMENPROFIL_YAML` (vollständiges privates Firmenprofil, darin `ablage: drive`).
3. `vorlagen/belegeingang-sync.yml` nach `.github/workflows/belegeingang-sync.yml` im eigenen
   Klon kopieren. Die tägliche `cron`-Zeile aus `zeitplan.cron_utc` übernehmen.
   GitHub kann den Zeitplan nicht aus dem Profil-Secret dynamisch lesen; die Vorlage prüft
   deshalb die Übereinstimmung bei jedem Lauf. Bei Änderungen beide Stellen aktualisieren.
4. Zunächst manuell unter Actions starten und „Belege tatsächlich umbenennen und verschieben“
   ausgeschaltet lassen. Den Plan prüfen. Danach einen manuellen Schreibtest mit isolierten,
   erfundenen Testbelegen freigeben. Für täglichen Schreibbetrieb die Repository-Variable
   `BELEGEINGANG_AUTOMATIK` auf `ja` setzen. Ohne sie bleibt auch der tägliche Lauf ein Probelauf.
5. Die Workflow-Datei muss auf dem Standardbranch liegen. Forks können deaktivierte Zeitpläne
   haben; unter Actions kontrollieren. Bei öffentlichen Repositories kann GitHub Zeitpläne nach
   60 Tagen ohne Repository-Aktivität deaktivieren. Die Vorlage erzeugt keine Heartbeat-Commits.
6. Optional einen täglichen Monitor mit angemessener Toleranz anlegen und dessen Ping-URL als
   Secret `HEALTHCHECKS_URL` setzen. Prüfbedarf erscheint als Warnhinweis im Laufprotokoll,
   der Monitor erhält dabei einen Erfolgsping. Echte Fehler erhalten `/fail`; auch das vollständige
   Ausbleiben eines Laufs muss der Monitor alarmieren. Der Ping beweist keinen DATEV-Eingang.
   Die Prüfliste liegt auf dem flüchtigen Runner nur während dieses Laufs vor. Die Ausgabe
   im privaten Laufprotokoll prüfen; Belegdaten nicht als öffentliches Artifact hochladen.

Nur ein schreibender Sortierer je Ablage: Die Workflow-Vorlage verhindert überlappende eigene
Läufe. Keine zweite Workflow-Kopie oder gleichzeitige lokale Drive-Sortierung betreiben.
Die lokale Laufsperre koordiniert keine getrennten Rechner. Drive bietet hier keine gemeinsame
Transaktion für Inhaltsprüfung, Umbenennen und Verschieben.

### 5. DATEV-Upload-Adresse und SMTP

1. In DATEV Unternehmen online den richtigen Bestand öffnen. Unter Belege → Einstellungen →
   Upload Mail die Konfiguration aufrufen; je nach Oberfläche den Menüpunkt suchen.
   Für den Belegtyp Rechnungseingang die Zieladresse nachsehen und den eigenen Versandabsender
   freischalten bzw. bestätigen. Aktuellen Klickweg im unten verlinkten DATEV-Tutorial prüfen.
2. Die kopierte Zieladresse als `datev_upload_adresse` ins private Profil eintragen.
   Ohne dieses Feld bleibt der Upload ausgeschaltet. Schema und Skript prüfen eine einzelne
   Adresse mit der Domain `uploadmail.datev.de`; damit sind weder Bestand noch Berechtigung verifiziert.
3. SMTP-Zugang ausschließlich über Umgebungsvariablen bereitstellen:
   `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_ABSENDER`.
   Erlaubt sind Port 465 mit direktem TLS und Port 587 mit STARTTLS. Beim Mailanbieter den
   passenden SMTP-Zugang bzw. ein App-Passwort anlegen. Keine Passwörter anzeigen oder in Profil,
   Quellcode, Logs und Versionsverwaltung schreiben.
4. Vor Versand Inhalt und Empfänger prüfen und den Versand freigeben. Beim ersten Lauf mit
   `--ausführen` ist `--ab JJJJ-MM` Pflicht. Ohne Statusdatei und ohne diesen Monat bricht der
   Versand verständlich ab. Der Monat wird vor dem Versand als `ab_monat` in `gesendet.json`
   dauerhaft gespeichert, auch bei leerem Bestand. Spätere Läufe wenden ihn ohne erneutes
   Argument an. Ein späteres `--ab` kann den aktuellen Lauf weiter einschränken, aber die
   gespeicherte Untergrenze weder absenken noch ändern. Ältere Belege werden weder versendet
   noch als gesendet markiert. Im ersten Probelauf ebenfalls `--ab` verwenden, damit die
   Vorschau denselben Bestand zeigt. Ohne Status und ohne `--ab` zeigt der Probelauf alle Monate.
   Die lokale `.txt`-Testform wird nie versendet. Ausschlüsse anhand vorhandener Metadaten gelten weiter.
5. Den Probelauf ausführen. Erst danach ausdrücklich mit `--ausführen` senden.
   Je Beleg wird eine Mail gesendet. Anschließend die DATEV-Quittung und den Eingang im richtigen
   Bestand prüfen; fehlende Quittung ist kein Beweis, dass die Mail nicht angekommen ist.

Der Versandstatus liegt ausschließlich in `daten_pfad('belegeingang', 'gesendet.json')`.
Dieser Ordner muss dauerhaft, privat, gesichert und für alle Versandläufe derselbe sein.
Der mitgelieferte Workflow **sortiert nur**: Auf flüchtigen GitHub-Runnern würde eine lokale
Statusdatei beim nächsten Lauf fehlen. DATEV-Versand daher bei Bedarf separat vom Rechner mit
dauerhaftem Datenordner starten; für Drive reicht dabei Lesezugriff mit dem Service-Account.
Kein täglicher Versand per flüchtigem Cache, kein Status in einem öffentlichen Artifact.

## Ablauf

Aus der Paketwurzel, Pfade relativ zu diesem Skill:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/belegeingang/scripts/sortieren.py"
python "${CLAUDE_PLUGIN_ROOT}/skills/belegeingang/scripts/sortieren.py" --ausführen
python "${CLAUDE_PLUGIN_ROOT}/skills/belegeingang/scripts/datev_upload.py" --ab JJJJ-MM
python "${CLAUDE_PLUGIN_ROOT}/skills/belegeingang/scripts/datev_upload.py" --ab JJJJ-MM --ausführen
```

`JJJJ-MM` durch den geprüften Startmonat ersetzen. Nach der ersten Ausführung kann `--ab` entfallen.

Innerhalb dieses Skill-Ordners lauten die Skripte `scripts/sortieren.py` und
`scripts/datev_upload.py`. `--profil` wählt bei beiden eine andere Profildatei.
Ohne `--ausführen` werden weder Ordner noch Statusdateien geschrieben, Dateien verschoben
oder Mails gesendet. Die Ablageadapter erzwingen diesen Schreibschutz zusätzlich selbst.

Die Sortierung vergleicht SHA-256 über den vollständigen Inhalt, auch mit der gesamten
Monatsablage. Gleicher Inhalt unter anderem Namen wird nicht erneut abgelegt. Dubletten bleiben
zur manuellen Prüfung im Eingang. Unterschiedliche Inhalte mit gleichem Zielnamen erhalten eine
Inhaltskennung am Dateinamen; bestehende Belege werden nicht überschrieben. Eine bloße
Änderung der Endung von `.PDF` zu `.pdf` erzeugt keine zusätzliche Inhaltskennung.

Der Versandstatus (Version 2) verwendet ausschließlich den Inhalts-Hash als Belegkennung.
Ein Wechsel der DATEV-Adresse löst keinen Neuversand aus; auch begonnene Versände bleiben gesperrt.
Der Probelauf weist deutlich auf die gegenüber dem letzten Schreibbetrieb geänderte Adresse hin.
Statusdateien aus Version 1 enthalten adressabhängige Kennungen und werden ausdrücklich blockiert.
Vor deren weiterer Nutzung die Einträge anhand der bisherigen Versandbelege auf Inhalts-Hashes
übertragen und Startmonat sowie bisherige Adresse prüfen. Kein automatischer Migrationsversuch,
kein Löschen des alten Status und kein Zurücksetzen als vermeintlich neuer Bestand.

Bei Versandfehlern bleibt der Status `begonnen` erhalten. Eine erneute Ausführung sendet diesen
Beleg **nicht erneut**, sondern verlangt Prüfung. SMTP kann keine garantierte Genau-einmal-Zustellung
zusammen mit einer lokalen Statusdatei bieten. Zuerst DATEV-Quittung, Gesendet-Ordner und Empfänger
prüfen. Nach gesichertem Empfang den betreffenden Status im privaten JSON auf `gesendet` setzen.
Nur bei sicher ausgeschlossenem Versand und erneuter Freigabe den einzelnen Eintrag für einen
neuen Versuch entfernen; vorher den Status sichern. Niemals pauschal `gesendet.json` zurücksetzen.
Eine nach Absturz verbleibende `.lock`-Datei erst nach Ausschluss eines laufenden Prozesses entfernen.

## Grenzen

- PDF-Text ist keine OCR: Bildscans, unlesbare oder verschlüsselte PDFs bleiben zur Prüfung.
  Keine KI-Dokumentauswertung, Betragsraten oder steuerliche Klassifizierung. Falsche,
  aber formal gültige Metadaten lassen sich ohne Dokumentprüfung nicht erkennen.
- Kein Lieferantenkatalog, firmeneigenes Routing, Fahrtenbuch, Lexoffice, Ausgangsbeleg- oder
  Sonstige-Routing, DATEV-Kontozuordnung oder automatischer Belegdaten-Nachtrag aus den Quellen.
- Bytegleiche Dateien werden erkannt; unterschiedliche Scans derselben Rechnung nicht.
- Keine Löschung von Dubletten und keine Behördenabgabe. Größen- und Formatgrenzen des
  eingerichteten Mailanbieters und DATEV vor dem Einsatz prüfen; Fehler führen nicht zu blindem Neuversand.
- Vollständige Dateiinhalte werden für den Vergleich gelesen. Für sehr große Bestände ist diese
  schlanke Umsetzung entsprechend langsam und speicherintensiv.
- Lokale Umbenennungen verwenden Hardlinks zum Schutz vor Überschreiben. Eingang und Monatsablage
  müssen auf demselben Dateisystem liegen; Symlinks werden abgewiesen.
- Die Tests nutzen erfundene Daten und Dienstattrappen. Sie belegen keine produktiven Zugriffsrechte,
  Google-Freigaben, SMTP-Zustellung oder DATEV-Verarbeitung.

## Fundstellen

Technischer Dokumentationsstand: 29.12.2026. Dieses Modul enthält keine Steuerregeln oder
steuerliche Beurteilung von Belegen.

- [DATEV: Upload Mail einrichten](https://tour.datev.de/belege/belege-digitalisieren/belegupload-einrichten/datev-upload-mail)
- [Google: GmailApp und paginierte Suche](https://developers.google.com/apps-script/reference/gmail/gmail-app)
- [Google: Drive-Ordner und Service-Account-Grenzen](https://developers.google.com/workspace/drive/api/guides/folder)
- [GitHub: zeitgesteuerte Workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [GitHub: deaktivierte Workflows wieder aktivieren](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)

Bestandsentscheidung: Die im Auftrag genannten privaten Eingangsskripte und Upload-Skills wurden
nur gelesen. Übernommen wurden Verfahren für paginierte Gmail-Suche, Ausschlüsse, Rohablage,
Monatssortierung und Inhaltsvergleich. Aus dem PDF-Extraktor wurden die Ergänzung fehlender
Felder, beschriftete Rechnungsdaten, Summenzeilen und der PDF-Kopf als Verfahren übernommen.
Bewusst weggelassen: Anbieterlisten, OCR/API-Aufrufe, frühestes beliebiges Datum, größter
beliebiger Betrag, Zahlungsbeträge als Ersatz für Brutto und eine pauschale EUR-Annahme.
Keine privaten Daten, Anbieterlisten oder Kennungen übernommen.

Prüfung aus der Paketwurzel:

```bash
python -m pytest -q skills/belegeingang && node --test skills/belegeingang/vorlagen/
python -m pytest -q
python "${CLAUDE_PLUGIN_ROOT}/scripts/profil.py" --musterfirma
python "${CLAUDE_PLUGIN_ROOT}/scripts/leak_check.py"
```

`vorlagen/package.json` dient ausschließlich als Einstieg für den vorgegebenen Node-Verzeichnisaufruf.
