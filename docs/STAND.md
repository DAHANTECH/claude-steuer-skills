# Stand und nächster Schritt

## Stand 29.12.2026: Schritt 1 von 6 fertig

- Gerüst: README, Lizenz (MIT, DAHANTECH), Hinweis, Beitragsregeln, Anweisungen für Claude, Plan.
- Firmenprofil: `profil/profil.schema.json` (Form und erlaubte Werte), `scripts/profil.py`
  (Regeln zwischen Feldern, Fehler und Warnungen), erfundene `profil/musterfirma.yaml`.
- Datenschutz: `scripts/leak_check.py` (IBAN mit Prüfziffer, USt-IdNr, Steuernummer, E-Mail,
  lokale Pfade, Drive-IDs, gesperrte Dateitypen, private Sperrliste mit maskierter Ausgabe),
  Commit-Hook `.githooks/pre-commit`, CI `.github/workflows/datenschutz-tests.yml` mit Gitleaks.
- Prüfungen: 21 Tests grün; `leak_check.py` mit Sperrliste 0 Treffer; Positivkontrolle mit
  einem echten Begriff schlägt an.
- Repo auf GitHub privat. Öffentlich erst nach Schritt 6.

## Herausgeber-Sperrliste

Liegt nur auf dem Rechner des Herausgebers: `~/.config/steuer-skills/sperrliste.txt`, erzeugt aus
den Quellprojekten (feste Namen und Kennungen, dazu alle IBANs, USt-IdNrn., Steuernummern,
Mail-Adressen und Straßen, die dort vorkommen). Neu erzeugen, wenn neue Quellen dazukommen. In der CI
läuft die Sperrliste nur, wenn das Secret `STEUER_SKILLS_LEAK_WORDS` gesetzt ist (bewusst noch nicht
gesetzt; vor dem Öffentlichschalten läuft die volle Prüfung lokal).

## Nächster Schritt 2: Belegeingang

Quellen im privaten Buchhaltungsprojekt des Herausgebers (nur lesen, nichts übernehmen ohne
Verallgemeinerung):
- `docs/gmail_to_drive.gs`: Apps Script, Gmail-Anhänge in den Drive-Eingang
- `.github/workflows/inbox-sync.yml`, `scripts/inbox_sync.py`, `scripts/cloud_inbox_sync.py`:
  täglicher Lauf über Service-Account, sortiert und benennt in Monatsordner
- Skills `buchh-beleg-upload`, `buchh-datev-uploadmail`: Upload an DATEV per Upload-Mail

Aufgaben:
1. Profil um die Felder für den Belegeingang erweitern (Drive-Ordner, Absender-Ausschlüsse,
   DATEV-Upload-Adresse, Benennungsschema).
2. Apps Script und Sortierlauf aus dem Profil steuern; Zugangsdaten nur als Secrets des Nutzers.
3. Skill `belegeingang` mit Einrichtungsanleitung (Apps Script anlegen, Trigger, Service-Account,
   GitHub-Secret) für Stufe 2, Handweg für Stufe 1.
4. Tests mit erfundenen Musterbelegen (Text, keine echten PDFs), Sperre grün.

Fertig, wenn ein Testlauf mit Musterbelegen in einem Test-Ordner sortiert und benennt und die
Sperre mit Sperrliste 0 Treffer meldet.
