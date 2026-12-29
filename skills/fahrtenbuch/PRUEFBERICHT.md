# Schritt 5b: Lieferung und Prüfstand

Stand: 29.12.2026. Branch: `feature/empfehlungen`. Kein Commit, kein Merge, kein Versand.
Geändert wurden ausschließlich die drei beauftragten Modulordner.

## Gebaut

- `fahrtenbuch`: XLSX-Import der deutschen Driversnote-Spalten, Monats- und Jahressummen,
  Privatwagenpauschale, Firmenwagen-Kostenaufteilung nach Jahreskilometern, Eigenbeleg-Daten,
  Prüfhinweise, Probelauf und geschütztes Schreiben einer neuen JSON-Arbeitsunterlage.
  Ein kleines Modulschema ergänzt ausschließlich Pkw-Art und Fahrzeugkennung.
- `steuergestaltung`: Empfehlungsablauf mit Profilfreigabe, drei Risikostufen, sechs
  Gestaltungsbausteinen, Fristen, Eigenprüfung und Vergleich von Steuerersparnis und Stundung.
- `vermoegensschutz`: Empfehlungsablauf mit eigener Profilfreigabe, Risikostufen,
  Voraussetzungen, Kosten, Fundstellen und Grenzen bei Gläubigerrechten.
- Alle drei `SKILL.md` enthalten Frontmatter, Auslöser, beide Ausbaustufen, Einrichtung,
  Ablauf, Grenzen und Fundstellen. Beide Empfehlungs-Skills verlangen Faktenkennzeichnung
  sowie „Was du tun müsstest“ und „Was passiert, wenn du nichts tust“.

## Quellen und bewusste Auslassungen

Alle benannten privaten Quellen waren lesbar: Importer, drei Tests, beide Empfehlungs-Skills,
Jahresend-Skill und `szenarien.ts`. Sie wurden ausschließlich gelesen. Keine echten Geschäftsdaten,
Kennungen oder lokalen Quellenpfade übernommen. Tests enthalten nur erfundene Fahrten.
Die vorgegebene Bestandsentscheidung wurde verwendet; keine zusätzlichen Fremdprojekte eingebaut.

Übernommen wurden Spaltenvarianten, Excel-Zeiten, Summenabgleich, Monatsabdeckung,
beleggestützte Empfehlungen und der Vergleich derselben Ausgabe zwischen zwei Jahren.
Nicht übernommen: implizite Einstufung unbekannter Fahrten als betrieblich, PDF-Heuristiken,
Tankbelegzuordnung, automatische Berichtsauswahl, Belegkopien, Drive-/DATEV-Abläufe,
persönliche Finanzmodelle, Angehörigenverträge und App-/API-Abhängigkeiten.

Der optionale Jahresendrechner ist nicht enthalten. Im gemeinsamen Profil fehlt ein Steuerjahr.
Der Empfehlungsablauf verlangt deshalb den belegten Zeitraum aus dem Steuerpaket.
Keine Änderungen an gemeinsamen Dateien erforderlich. Erst für einen späteren tarifgebundenen
Rechner wäre eine gemeinsame Jahresangabe abzustimmen.

## Ausgeführte Prüfungen

Aus der Worktree-Wurzel, vorhandene Projektumgebung im Suchpfad, Bytecode und pytest-Cache
deaktiviert, um außerhalb der Modulordner keine Dateien zu erzeugen:

| Prüfung | Ergebnis |
|---|---|
| `python -m pytest -q` | 110 bestanden, davon 42 Fahrtenbuchfälle |
| `python scripts/profil.py --musterfirma` | 0 Fehler, 0 Warnungen |
| `python scripts/leak_check.py` | 0 Treffer, 147 private Begriffe geprüft |
| Python-3.12-Syntaxprüfung der neuen Python-Dateien | Bestanden |
| Pflichtabschnitte aller drei Skills | Vorhanden |
| `git diff --check` | Keine gemeldeten Fehler; neue Dateien zusätzlich direkt geprüft |

Die Laufzeittests liefen mit **Python 3.14.3**, der vorhandenen Projektumgebung.
Ein vollständiger Python-3.12-Testlauf ist **UNGEPRÜFT**: Dem vorhandenen 3.12-Interpreter
fehlen pytest und weitere passende Testabhängigkeiten. Die Syntax wurde mit dem echten
3.12-Interpreter geprüft; das ersetzt keinen Laufzeittest. Keine Abhängigkeiten installiert.

Die Tests prüfen unter anderem von Hand hergeleitete Beträge, Jahreswechsel, unterschiedliche
Excel-Epochen, Firmenwagen-Kostenaufteilung, unbekannte Zuordnungen, Arbeitswege, Dubletten,
Lücken, Zeitüberschneidungen, fehlende und beschädigte Eingaben, Formeln, Probelauf,
Überschreibschutz und Symlinks nach außen. Es wurden keine Produktivdaten verarbeitet.

## Abschluss-Check und Grenzen

Der vorgeschriebene Abschluss-Check wurde ausgeführt. Seine Meldungen sind wie folgt zugeordnet:

- **OFFEN: uncommittete Modulordner.** Absichtlich gemäß Auftrag „Nicht committen“.
- **UNGEPRÜFT: CI.** Nicht abrufbar; kein behaupteter CI-Nachweis. Lokale Tests stehen oben.
- **UNGEPRÜFT: gemeinsamer Git-Stand.** Der vorhandene Verweis auf `origin/main` liegt sechs
  Commits voraus. Kein Merge durchgeführt. Der Fetch im Abschluss-Check wurde technisch
  unterbunden, damit er keine gemeinsamen Git-Dateien schreibt; kein Aktualitätsnachweis des Remotes.
- **UNGEPRÜFT: vorhandener Kickoff für Schritt 2.** Gehört nicht zu diesem Auftrag und blieb unverändert.
- Regelprüfung bestanden; kein eigener Stash und kein Ausführungscode mit Deploymentbedarf.

gbrain-Abfrage durch die Freigabepolitik blockiert; lokale Projektunterlagen und benannte Quellen
wurden verwendet, keine Aktualitätsprüfung gegen gbrain behauptet.
Keine Browser-Sichtprüfung gemäß Auftrag. Die Module haben keine neue Benutzeroberfläche.

Rechtsquellen und ihr Prüfstand stehen direkt bei den Bausteinen. Noch zu prüfende ergänzende
Normen sind als Prüfanker gekennzeichnet. Die Skills verlangen eine erneute jahres- und
einzelfallbezogene Prüfung vor konkreten Empfehlungen. Österreichische Regeln werden nicht
aus Deutschland abgeleitet; der deutsche Fahrtenrechner weist österreichische Profile ab.
Ein Driversnote-Export allein bestätigt weder Vollständigkeit noch steuerliche Anerkennung.
