# Kickoff: Schritt 2 Belegeingang

Repo: `~/Desktop/Claude Code/Buchhaltung/claude-steuer-skills` (GitHub DAHANTECH/claude-steuer-skills, privat).
Zuerst lesen: `CLAUDE.md`, `docs/PLAN.md`, `docs/STAND.md` (Abschnitt „Nächster Schritt 2“).

/goal Belegeingang als verallgemeinertes Modul: Apps Script Gmail → Drive, GitHub-Workflow zum
Sortieren und Umbenennen, DATEV-Upload-Mail; alles aus `profil/profil.yaml` gesteuert, Profil-Schema
erweitert, Skill `skills/belegeingang/SKILL.md` mit Einrichtungsanleitung für Stufe 1 und 2,
Tests mit erfundenen Musterbelegen. Fertig, wenn `pytest` grün ist, ein Testlauf mit Musterbelegen
in einem Test-Ordner sortiert und benennt, `scripts/leak_check.py` mit Sperrliste 0 Treffer meldet
und die CI grün ist.

Regeln:
- Quellen im privaten Buchhaltungsprojekt nur lesen; nichts 1:1 kopieren, jede Firmenangabe ins Profil.
- Keine echten Belege, PDFs oder Tabellen; Musterbelege als Text erzeugen.
- Auf `main` arbeiten (Solo-Projekt), bei grünen Prüfungen committen und pushen; Repo bleibt privat.
- Am Ende `docs/STAND.md` fortschreiben und den Kickoff für Schritt 3 anlegen.
