# Beitragen

Danke, dass du das Paket besser machen willst.

## Einrichten

```bash
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
git config core.hooksPath .githooks
```

Der Hook prüft vor jedem Commit, ob echte Daten (IBAN, Steuernummer, USt-IdNr, E-Mail-Adressen,
lokale Pfade, Drive-IDs) in den vorgemerkten Dateien stehen.

## Eigene Sperrliste

Namen, Kunden und Adressen, die nie ins Repo dürfen, schreibst du in eine Datei **außerhalb** des
Repos, eine Zeile je Begriff:

```bash
mkdir -p ~/.config/steuer-skills && $EDITOR ~/.config/steuer-skills/sperrliste.txt
```

`scripts/leak_check.py` liest sie automatisch. Anderer Ort: `STEUER_SKILLS_LEAK_WORDLIST=<pfad>`.

## Regeln

- **Nur erfundene Beispieldaten.** Die Musterfirma in `profil/musterfirma.yaml` ist das Vorbild.
  Erfundene Werte, die wie echte aussehen, trägst du in `.leak-allow` ein (`wert:<wert>`).
- **Keine Belege, Exporte, PDFs oder Tabellen** mit echten Inhalten.
- **Steuerregeln mit Fundstelle und Stand** (Paragraf, BMF-Schreiben, Urteil, Datum).
- **Firmenbezug nur über das Profil.** Kein Firmenname, keine Kontonummer, kein Pfad fest im Code.
- Prüfen vor dem Pull Request:

```bash
.venv/bin/python scripts/leak_check.py && .venv/bin/python -m pytest -q
```

## Neue Module

Ein anderes Buchhaltungsprogramm (zum Beispiel lexoffice, sevDesk, Buchhaltungsbutler) oder ein
anderes Land? Lege einen Ordner unter `skills/` an, beschreibe im Profil-Schema, welche Angaben das
Modul braucht, und reiche es als Pull Request ein. Ideen ohne Code gern als Issue.
