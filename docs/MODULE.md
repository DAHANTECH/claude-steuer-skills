# Aufbau eines Moduls

Jedes Modul liegt vollständig in einem eigenen Ordner `skills/<modul>/` und ändert keine Dateien
außerhalb davon. So lassen sich Module unabhängig voneinander bauen, prüfen und einreichen.

```
skills/<modul>/
  SKILL.md               Skill für Claude: wann verwenden, Ablauf, Grenzen, Einrichtung
  profil.schema.json     optional: JSON-Schema des Abschnitts module.<modul> im Firmenprofil
  beispiel.yaml          Pflicht bei Schema: Abschnitt module.<modul> der erfundenen Musterfirma
  profil_regeln.py       optional: regeln(profil) -> (fehler, warnungen), Querprüfungen
  scripts/               Programme des Moduls (Python 3.12, nur Standardbibliothek plus requirements.txt)
  tests/                 pytest-Tests, laufen mit `python -m pytest -q` aus der Repo-Wurzel
  tests/daten/           erfundene Testdaten als Text (keine PDFs, Tabellen oder echten Belege)
  vorlagen/              optional: Apps Script, GitHub-Workflow-Vorlagen, Excel-Vorlagen als Code
```

## Regeln

- **Ordnername** = Modulname, klein, mit Bindestrich, z.B. `belegeingang`.
- **Firmenbezug nur aus dem Profil.** Programme lesen das Profil über `scripts/profil.py`
  (`lade`, `lade_musterfirma`, `prüfe`). Nie Firmennamen, Konten, Steuernummern, Mail-Adressen,
  Drive-IDs oder Pfade fest im Code.
- **Speicherorte:** Profil über `profil.profil_pfad()`, Belege, Exporte und Zustände nur unter
  `profil.daten_pfad(...)`. Programme nehmen `--profil` als Argument, Standard `profil_pfad()`.
- **Aufrufe in `SKILL.md`:** eigene Skripte als `python "${CLAUDE_SKILL_DIR}/scripts/x.py"`, gemeinsame als
  `python "${CLAUDE_PLUGIN_ROOT}/scripts/profil.py"`. `python` meint den Interpreter aus der Einrichtung
  (`~/Steuer-Skills/.venv`). Claude Code ersetzt die beiden Variablen beim Laden des Skills.
- **Kernfelder** (person, firma, steuer, verkauf, systeme, werkzeuge, empfehlungen) liest ein Modul
  nur. Eigene Einstellungen gehören in `module.<modul>`.
- **Gemeinsame Dateien nicht ändern:** `profil/`, `scripts/`, `README.md`, `CLAUDE.md`, `docs/PLAN.md`,
  `docs/STAND.md`, `requirements.txt`. Braucht ein Modul dort etwas, steht es im Bericht.
- **Tests der Musterfirma** mit `profil.lade_musterfirma()`; sie muss nach dem Einbau weiter
  `0 Fehler, 0 Warnungen` melden (`python scripts/profil.py --musterfirma`).
- **Steuerregeln** mit Fundstelle (Paragraf, BMF-Schreiben, Urteil) und Stand-Datum im Code oder
  in `SKILL.md`.
- **Schreibende Abläufe** (Mail senden, an DATEV schicken, Dateien verschieben, Behördenportale)
  laufen ohne `--ausführen` nur als Probelauf. Abgaben schickt immer der Nutzer selbst ab.
- **Zugangsdaten** nur aus Umgebungsvariablen oder Secrets des Nutzers; im Skill beschreiben, wie
  er sie anlegt.
- **Ausbaustufen:** `SKILL.md` sagt, was in Stufe 1 (ohne Claude Code) von Hand geht und was ab Stufe 2
  automatisch läuft. gbrain, Obsidian und Codex sind nie Pflicht.
- **Datenschutz:** `python scripts/leak_check.py` muss 0 Treffer melden.
