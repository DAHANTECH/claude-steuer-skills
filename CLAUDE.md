# Anweisungen für Claude

## Wenn ein Nutzer das Paket einrichten will

Sagt der Nutzer „richte mir das ein“ oder Ähnliches: Lies `docs/PLAN.md` und `profil/profil.schema.json`.
Gibt es das Profil noch nicht (Standard `~/Steuer-Skills/profil.yaml`, sonst `STEUER_SKILLS_PROFIL`), führe das Einrichtungsgespräch: frag die Felder des Schemas
in Blöcken ab (Person, Firma, Steuer, Verkauf, Systeme, Werkzeuge, Empfehlungen), erkläre jede Frage
in einem Satz Alltagssprache und schreibe die Antworten in dieses Profil. Danach prüfen:

```bash
.venv/bin/python scripts/profil.py
```

Fehler beheben, Warnungen mit dem Nutzer klären.

## Feste Regeln

- **Firmenbezug nur aus dem Profil.** Nie Namen, Kontonummern, Steuernummern oder Pfade fest in Code
  oder Skills schreiben.
- **Abgaben schickt der Nutzer selbst ab.** Vorbereiten bis zur Prüfansicht, dann übergeben.
- **Zugangsdaten** nur in `.env` oder als Secrets des Nutzers, nie im Repo, nie im Chat ausgeben.
- **Steuerempfehlungen** mit Fundstelle und Stand; Fakten, Einschätzungen und offene Punkte trennen.
- Vor jedem Commit: `.venv/bin/python scripts/leak_check.py` und `.venv/bin/python -m pytest -q`.
