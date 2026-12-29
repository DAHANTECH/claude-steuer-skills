# Stand

## 29.12.2026: Paket vollständig, Repo noch privat

- 15 Module unter `skills/` (siehe README), ausgeliefert als Claude-Code-Plugin `steuer-skills` im Marketplace
  `dahantech` (`.claude-plugin/`). `claude plugin validate ./` besteht (Hinweise: kein Icon, `CLAUDE.md` ist nur
  für Beitragende).
- Nutzerdaten standardmäßig in `~/Steuer-Skills/` (Profil, Daten, Python-Umgebung), abweichend über
  `STEUER_SKILLS_PROFIL` und `STEUER_SKILLS_DATEN`.
- Prüfungen: 454 Python-Tests und 11 Node-Tests grün; Musterfirma 0 Fehler, 0 Warnungen; Datenschutz-Sperre mit
  privater Sperrliste 0 Treffer; CI mit Gitleaks grün. Zusammenspiel Steuerpaket → `kennzahlen.json` →
  ELSTER-Datei getestet (`tests/test_zusammenspiel.py`).
- Abnahme: Ein frischer Claude (Subagent, nur Paketwissen) hat eine erfundene Firma eingerichtet. Profil gültig;
  die Einrichtung meldete korrekt einen offenen Punkt (Fahrzeugkennung nicht angegeben). Seine Hinweise sind
  eingearbeitet: Steuernummer-Umrechnung für alle 16 Bundesländer (vorher nur Berlin), Hinweis auf vorhandene
  Python-Umgebung, Fragenkatalog und Musterfirma als Vorlage, Verhalten bei fehlenden Pflichtangaben, Wortlaut
  „passende Module“ statt „eingeschaltet“.

## 29.12.2026 (Abend): Rechner-App und Lizenz

- Lizenz jetzt AGPL-3.0 wie FYNESTRA (Herausgeber ist alleiniger Urheber beider Projekte).
- Neues Modul `rechner`: Jahresendrechner, Finanzrechner mit Rechtsform-Vergleich und Fixkosten/Break-Even mit
  der originalen FYNESTRA-Oberfläche als eigenständige Browser-App (`apps/rechner`, Build in
  `skills/rechner/app`), ohne Server, Daten nur im Browser, Vorbelegung aus Profil und Steuerpaket.
- Gefunden und behoben: Bei Verheirateten zeigte der Rechtsform-Rechner Tarifzone und Grenzsteuersatz am
  gemeinsamen statt am halben Gewinn (Steuerbetrag selbst war richtig). Der Fehler stammt aus FYNESTRA und
  steckt dort noch.
- Prüfungen: 462 Python-Tests, 517 Vitest-Tests, Node-Tests, Build, Datenschutz-Sperre 0 Treffer; Sichtprüfung
  aller drei Rechner im Browser ohne Konsolenfehler. Tarifstand 2026; Planjahre 2024 bis 2026.

## Vor dem Öffentlichschalten

1. Repo-Sichtbarkeit auf öffentlich stellen (Entscheidung und Klick beim Herausgeber).
2. Danach einmal in einer frischen Claude-Code-Sitzung installieren:
   `/plugin marketplace add DAHANTECH/claude-steuer-skills` und `/plugin install steuer-skills@dahantech`.

## Bekannte Grenzen

- Belegerkennung aus PDFs ist heuristisch; Unklares bleibt „prüfen“.
- DATEV-Schnittstelle ist inoffiziell (siehe `HINWEIS.md`); Klickweg als Ausweichweg.
- Kein Modul für andere Buchhaltungsprogramme; OSS/ZM für Sitz AT nicht abgedeckt.
- Rechner rechnen mit Tarifstand 2026 (Planjahre 2024 bis 2026); für 2027 müssen die Tarife nachgezogen werden.
- Bekannter Anzeigefehler in FYNESTRA selbst (Splitting-Zone) ist nur hier behoben.
