---
name: einrichtung
description: "Steuer-Skill-Paket einrichten, Steuer-Skills installieren, Profil anlegen, Profil ändern oder ein neues Modul einschalten: Gespräch, private Speicherorte, Profilprüfung und nächste Einrichtungsschritte."
---

# Einrichtung des Steuer-Skill-Pakets

## Wann verwenden

Bei „Richte mir das Steuer-Skill-Paket ein“, „Steuer-Skills installieren“, „Profil anlegen“,
„Profil ändern“ und „neues Modul einschalten“. Ergebnis sind ein geprüftes eigenes Firmenprofil,
eine begründete Modulauswahl und konkrete nächste Schritte. Eine Auswahl ist noch keine
funktionsfähige Anbindung oder Erlaubnis zum Versenden, Buchen oder Abgeben.

## Voraussetzungen je Ausbaustufe

- **Stufe 1, von Hand:** Claude Desktop und ein privater Arbeitsordner; für Belege Gmail und
  Google Drive. Das Gespräch und die Modulschritte funktionieren manuell. Der Nutzer speichert
  YAML lokal; zur technischen Prüfung braucht er Python mit den Paketabhängigkeiten oder
  eine eigene lokale Claude-Code-Sitzung. Ohne tatsächlichen Prüflauf nicht „geprüft“ melden.
- **Stufe 2, automatisch unterstützt:** Claude Code, Python 3.12 und die Paketabhängigkeiten;
  Playwright, GitHub und Apps Script erst für Module, die sie benötigen. Automatik niemals
  allein durch Wahl der Stufe starten, zuerst getrennte Testdaten und Probelauf.
- **Stufe 3:** Zusätzliches Gedächtnis und Zweitprüfung sind optional. Markdown reicht aus;
  Obsidian, gbrain und Codex sind keine Voraussetzung für das Paket.

## Einrichtung Schritt für Schritt

### 1. Speicherort und vorhandenes Profil klären

Vor persönlichen Fragen den privaten Arbeitsordner klären und einen Ort **außerhalb jedes
Repos** empfehlen. Eine Datei je Firma. Profil und Daten niemals ins Repo schreiben, auch
nicht in ignorierte Ordner. Der bisherige Hinweis auf `profil/profil.yaml` in gemeinsamen
Dateien ist für echte Nutzerdaten durch diese externe Ablage zu ersetzen.

Die gemeinsamen Funktionen aus `../../scripts/profil.py` verwenden:
`profil_pfad()` für das Profil und `daten_pfad(...)` für Belege, Exporte und Notizen.
Ohne Variablen zeigen diese Funktionen ins Repo. Deshalb beide Variablen ausdrücklich setzen.
Vor Schreiben den tatsächlich aufgelösten Pfad einschließlich Symlinks prüfen; ein äußerer
Ordnername genügt nicht, wenn ein Link zurück ins Repo zeigt. Bestehende fremde Dateien nicht
überschreiben. Bei Profiländerungen zuerst eine private Sicherung erstellen und nur besprochene
Felder ändern; vorhandene Modulabschnitte erhalten. Keine echte Profilkopie im Chat ausgeben.

**macOS (übliche zsh) und Linux (bash oder zsh):** Folgende Beispielpfade nach Wahl des Nutzers
anpassen, dann im aktuellen Terminal setzen:

```bash
export STEUER_SKILLS_PROFIL="$HOME/Steuer-Skills-Privat/profil.yaml"
export STEUER_SKILLS_DATEN="$HOME/Steuer-Skills-Privat/daten"
```

Für dauerhafte Nutzung die beiden Zeilen genau einmal in die tatsächlich verwendete
Shell-Konfiguration aufnehmen: zsh auf macOS/Linux `~/.zshrc`, interaktive bash unter Linux
`~/.bashrc`, bash als Login-Shell auf macOS `~/.bash_profile`. Vorher bestehende Einträge lesen,
keine zweite widersprüchliche Definition anhängen. Terminal neu öffnen und Claude Code daraus
starten. Andere Shells benötigen ihre eigene Syntax. Grafisch gestartetes Claude Desktop erbt
Shell-Dateien nicht zuverlässig: Variablen in der jeweiligen lokalen Werkzeugkonfiguration
setzen oder das Werkzeug aus der konfigurierten Shell starten und die wirksamen Pfade prüfen.

**Windows (PowerShell):** Beispielpfade nach Wahl des Nutzers anpassen:

```powershell
$env:STEUER_SKILLS_PROFIL = Join-Path $HOME 'Steuer-Skills-Privat\profil.yaml'
$env:STEUER_SKILLS_DATEN = Join-Path $HOME 'Steuer-Skills-Privat\daten'
[Environment]::SetEnvironmentVariable('STEUER_SKILLS_PROFIL', $env:STEUER_SKILLS_PROFIL, 'User')
[Environment]::SetEnvironmentVariable('STEUER_SKILLS_DATEN', $env:STEUER_SKILLS_DATEN, 'User')
```

Die ersten beiden Zeilen gelten sofort für diese Sitzung; die letzten beiden dauerhaft für
neu gestartete Programme des Nutzers. Terminal und Claude vollständig neu starten. Keine
Administratorrechte nötig. Profil-Elternordner und Datenordner erst nach Pfadprüfung anlegen.
Bei jedem Betriebssystem in der tatsächlich verwendeten Sitzung `profil_pfad()` und
`daten_pfad()` prüfen. Die Variablen enthalten nur Pfade, keine Zugangsdaten.

### 2. Gespräch in sieben Blöcken führen

[fragen.yaml](fragen.yaml) enthält Feldpfad, Frage, Erklärung, Bedingung und gegebenenfalls
erlaubte Schemawerte. Kernschema ist `../../profil/profil.schema.json`.
In der Reihenfolge **Person, Firma, Steuer, Verkauf, Systeme, Werkzeuge, Empfehlungen** arbeiten.
Je Runde **höchstens vier Fragen**, auch wenn ein Block länger ist. Zu jeder gestellten Frage
den einen Erklärungssatz in Alltagssprache nennen. Mehrfachauswahl verständlich erklären;
technische Schemawerte intern zuordnen. Strukturzeilen im Katalog sind keine zusätzlichen Fragen.

Bereits bekannte Antworten wiederverwenden. Sichere Ableitungen kurz erklären, nicht erneut
abfragen: bestätigte GmbH/UG/AT-GmbH → Bilanz; kein Fahrzeug → kein Fahrtenbuch;
DATEV-Zugang über Steuerberater → Steuerberater vorhanden; Profilversion → Schemakonstante.
Bei der GmbH & Co. KG die konkrete Haftungsstruktur beachten; der Kernprüfer verlangt derzeit
Bilanz. Widersprüche nicht still überschreiben, sondern klären. Aus Kleinunternehmerstatus
keinen Voranmeldeturnus raten; Bescheide und Sonderfälle können entscheidend sein. Rechtsform
und Sitzland müssen zusammenpassen (`at_gmbh` für österreichische GmbH).

„Weiß ich nicht“ bedeutet **offen**, weder `false`, `0`, leere Liste noch `null` als erfundene
Antwort einsetzen. Offene Feldpfade, benötigte Nachweise und nächsten Klärschritt in einer
privaten Markdown-Notiz unter `daten_pfad('einrichtung')` festhalten, nicht als zusätzliche
Kernfelder ins Profil schreiben. Fehlende Pflichtangaben verhindern den Abschluss; bekannte
Angaben dürfen als ausdrücklich unvollständiger Entwurf extern gespeichert werden. Optionale
unbekannte Angaben weglassen. Bei Pflichtfeldern, deren Auswahl den Fall nicht abbildet (etwa
Versicherungsarten in Österreich), keinen ähnlichen Wert erfinden: Schema-Lücke melden.
Schema-Defaults nicht als Nutzerzustimmung behandeln, insbesondere bei Empfehlungen.

### 3. Profil schreiben und Module ergänzen

1. Bestätigte Antworten als UTF-8-YAML in den gewählten privaten Profilpfad schreiben.
   Datumsangaben und Postleitzahlen als Strings erhalten. Keine Musterperson übernehmen.
2. Mit dem gemeinsamen Werkzeug prüfen, aus diesem Skill-Ordner:

   ```bash
   python ../../scripts/profil.py "$STEUER_SKILLS_PROFIL"
   python scripts/einrichtung.py --profil "$STEUER_SKILLS_PROFIL"
   ```

   Unter PowerShell statt `"$STEUER_SKILLS_PROFIL"` den Ausdruck `$env:STEUER_SKILLS_PROFIL`
   verwenden. Falls Python als `python3` installiert ist, entsprechend aufrufen.
3. Fehler anhand der tatsächlichen Antworten beheben. Warnungen einzeln erklären und mit dem
   Nutzer klären, Entscheidung und Nachweis privat notieren. Keine Werte ändern, nur damit
   eine Warnung verschwindet. Bei noch offenem Pflichtfeld bleibt die Einrichtung unvollständig.
4. `module_für(profil)` aus `scripts/einrichtung.py` liefert Modulname → Begründung.
   „Eingeschaltet“ bedeutet aus Kernangaben ausgewählt; es gibt im Kernschema keinen
   zusätzlichen Aktivierungsschalter. Modulwechsel durch tatsächliche Profiländerung erneut
   auswerten, vorher/nachher zeigen. Alte Abschnitte bleiben erhalten und aktivieren allein nichts.
5. Für jedes ausgewählte Modul dessen `SKILL.md` lesen. Hat es ein `profil.schema.json`,
   den **Inhalt** von `beispiel.yaml` unter `module.<modulname>` übernehmen, ohne zusätzliche
   `module`-Verschachtelung. `vorlage(modul)` liefert dafür Text mit Musterhinweis.
   **Alle Werte sind Musterwerte:** Kennungen, Exportpfade, Turnus, Ausschlüsse und Zeitpläne
   mit dem Nutzer anpassen, keine erfundenen Nachweise einschalten. Vorhandene Abschnitte
   gezielt ergänzen, nicht durch das Beispiel ersetzen. Ohne Schema keinen Abschnitt erfinden.
6. `fehlende_abschnitte(profil)` meldet ausgewählte Module mit vorhandenem Schema ohne
   Profilabschnitt. Ein vorhandener ungültiger Abschnitt wird durch die Profilprüfung erkannt.
   Nach dem Ergänzen beide Prüfungen wiederholen. Keine eigenen Einstellungen des
   Einrichtungsmoduls erforderlich, daher kein eigenes Schema oder Beispiel.

### 4. Auswahl und Voraussetzungen unterscheiden

- `belegeingang` ab Stufe 1; Automatik erst ab Stufe 2 nach Einrichtung. DATEV-Upload innerhalb
  dieses Moduls nur bei `systeme.buchhaltung: datev_unternehmen_online`, eigenem Ziel und Freigabe.
- `datev-schnittstelle`, `datev-belegdaten-nachtrag`, `datev-zuordnung`, `monatsabschluss` nur bei
  DATEV Unternehmen online. Stufe 1 bleibt der manuelle Weg.
- `steuerpaket-de` bei Sitz DE und `systeme.buchhaltung: datev_unternehmen_online`,
  `elster-nachricht` bei Sitz DE für deutsche Behördenkommunikation;
  `ustva` zusätzlich bei eingetragenem monatlichem oder vierteljährlichem Turnus.
  Das deutsche Steuerpaket benötigt derzeit einen passenden DATEV-Export. Ohne diesen die
  Formatklärung als offen melden, keine automatische Anbindung an andere Programme versprechen.
- `steuerpaket-at` nur bei Sitz AT oder eigener Registrierung AT; Verkauf nach AT allein reicht nicht.
- `oss` nur bei Sitz DE und ausdrücklich eingetragenem `verkauf.oss: true`.
- `zm` nur bei Sitz DE, Geschäftskunden und Verkauf ins EU-Ausland als **Prüfmodul** auswählen. Das Schema
  verknüpft Länder nicht mit Kundentypen: deshalb vor Nutzung nachweisen, welche Auslandsumsätze
  tatsächlich B2B sind. Auswahl ist keine Aussage über Meldepflicht oder zuständiges Portal;
  auch bei Kleinunternehmern im Fachmodul prüfen. Bei Sitz AT beide Module nicht einschalten:
  **OFFEN: OSS/ZM in AT über FinanzOnline nicht abgedeckt.**
- `fahrtenbuch` nur bei betrieblicher Fahrzeugnutzung. Der vorhandene Rechner ist auf DE,
  Driversnote und einen Pkw begrenzt. Bei AT, Papier oder anderer App nur den Klärschritt nennen;
  keine Berechnung mit deutschen Sätzen starten und keine Kennung erfinden.
- `steuergestaltung` und `vermoegensschutz` gemäß jeweiligem Empfehlungsmodus.
  `auf_nachfrage` schaltet die Möglichkeit ein, erlaubt aber keine ungefragten Tipps.
  `aus` schaltet aus; fehlender Vermögensschutzmodus bedeutet gemäß bestehendem Skill nur
  `auf_nachfrage`. Bei Neueinrichtung den gewünschten Modus ausdrücklich erfragen.

Die bekannten Namen `ustva`, `elster-nachricht`, `oss`, `zm`, `steuerpaket-at` können noch fehlen.
Sie bleiben in der Auswahl sichtbar. Als nächsten Schritt „Modulpaket bereitstellen und dessen
SKILL.md lesen“ nennen; fehlende Schemas, Vorlagen oder Programmbefehle niemals rekonstruieren.
Nach Installation erneut prüfen, damit neu hinzugekommene Pflichtabschnitte erkannt werden.

## Ablauf und Abschluss

Die CLI ist rein lesend: `python scripts/einrichtung.py [--profil PFAD]` aus diesem Ordner
oder `python skills/einrichtung/scripts/einrichtung.py [--profil PFAD]` aus der Paketwurzel.
Ohne Argument gilt `profil_pfad()`. Sie schreibt kein Profil und aktiviert keine Dienste.
Exit 0 bedeutet **gültiges Profil und keine fehlenden Abschnitte der vorhandenen Schemas**,
Exit 1 bedeutet fehlende/ungültige Eingabe oder fehlende Abschnitte. Warnungen und fehlende
Modulpakete werden ausdrücklich angezeigt, ändern diesen eng definierten Exitcode aber nicht.
Ein Exit 0 ist deshalb keine Meldung „alles eingerichtet“.

Zum Abschluss eine kompakte Liste oder Tabelle ausgeben: je ausgewähltem Modul ein Satz,
was es tut, Begründung, Modus (manuell bzw. Automatik nach Einrichtung) und genau der nächste
Einrichtungsschritt mit Link `../<modul>/SKILL.md`. Die CLI enthält passende Schritttexte.
Zuerst Belegeingang einrichten; bei DATEV danach Zugang, Belegdaten-Nachtrag, Zuordnung,
Monatsabschluss und Steuerpaket. Behördenvorbereitung folgt geprüften Unterlagen.
Empfehlungen nur im gewählten Modus. Fehlende Pakete und ungeklärte Warnungen getrennt nennen.
Profilpfad, Datenordner und tatsächliches Prüfergebnis festhalten. Nur bei geklärten Pflichtangaben
und vorhandenen nötigen Vorlagen das Profil als fertig eingerichtet bezeichnen; externe Dienste
bleiben bis zu ihren eigenen Prüfungen offen.

## Grenzen und Datenschutz

Profil und Daten nie ins Repo, Zugangsdaten nie ins Profil, in Vorlagen oder in den Chat.
Dieses Modul benötigt keine Zugangsdaten. Für spätere Anbindungen legt der Nutzer den Zugang
bei seinem Anbieter an und speichert ihn nur in eigenen Umgebungsvariablen oder einem privaten
Secret-Speicher; die benötigten Namen stehen im jeweiligen Fachskill. Logins und zweite Faktoren
führt der Nutzer selbst durch. Keine Secrets aus fremden Sitzungen übernehmen.

Schreibende Dienstabläufe ohne `--ausführen` nur als Probelauf; die reine Einrichtungs-CLI hat
absichtlich keinen Schreibmodus. Abgaben schickt immer der Nutzer selbst ab. Kein automatischer
Versand und keine steuerliche Entscheidung aus einer Modulauswahl. Keine Änderungen anderer
Programme oder kostenpflichtigen Läufe ohne passenden Auftrag.

## Fundstellen

Technischer Stand **29.12.2026**: Kernschema, Musterfirma, `../../scripts/profil.py`,
`../../docs/MODULE.md` und die vorhandenen Modul-Skills, Schemas und Beispiele.
Die Auswahlregeln sind technische Weiterleitungen, keine Prüfung einer Abgabepflicht.

Die Ableitung „GmbH → Bilanz“ stützt sich in DE auf
[§ 238 HGB](https://www.gesetze-im-internet.de/hgb/__238.html) und die Jahresabschlusspflicht
[§ 242 HGB](https://www.gesetze-im-internet.de/hgb/__242.html), für österreichische
Kapitalgesellschaften auf [§ 189 Abs. 1 UGB](https://www.ris.bka.gv.at/NormDokument.wxe?Abfrage=Bundesnormen&Gesetzesnummer=10001702&Paragraf=189).
Amtliche Quellen am 29.12.2026 abgeglichen; Rechtsform, konkrete Haftungsstruktur und betroffenen
Zeitraum vor Anwendung prüfen. Weitergehende Steuerregeln und aktuelle Fundstellen gehören in
OSS-, ZM-, UStVA- und Länder-Skills, nicht in eine stillschweigende Einrichtungsschätzung.

## Baubericht und offene Integration

Geliefert: Gesprächsleitfaden, vollständiger Fragenkatalog, reine Auswahlfunktion, Vorlagenleser,
Abschnittsprüfung und lesende CLI. 37 eigene Tests; Gesamtprüfung am 29.12.2026:
**324 Tests bestanden**, Musterfirma **0 Fehler, 0 Warnungen**, Datenschutzprüfung
**0 Treffer mit 147 privaten Sperrbegriffen**. Ausgeführt mit der bestehenden Python-3.14-
Testumgebung; Python 3.12 hatte lokal keine Testabhängigkeiten und ist daher nicht laufzeitgeprüft.
Der erste Testversuch im System-Python scheiterte am fehlenden Paket `jsonschema`.

Bewusst weggelassen: eigener Installer, automatische Änderungen an Profil und Shell-Konfiguration,
Diensteinrichtung, Versand und Steuerberechnungen. Bestehende Profilfunktionen werden wiederverwendet;
Musterwerte bleiben Vorlagen und werden nicht automatisch zu Nutzerangaben. Für diesen Auftrag
wurden keine zusätzlichen privaten Quellpfade genannt; Grundlage sind die angegebenen Repo-Dateien.

Offen für die Integration: Die fünf parallelen Modulpakete fehlen im geprüften Worktree und werden
als bekannte, noch bereitzustellende Module ausgewiesen. Nach ihrem Einbau erneut prüfen.
Wünsche an gemeinsame Dateien: `CLAUDE.md` und `README.md` sollten auf diesen Skill und externe
Profil-/Datenordner verweisen. Die bisherige Empfehlung für ein Profil im Repo widerspricht dem
Datenschutzziel dieses Auftrags. Im Kernschema wäre eine Zuordnung von Kundentypen zu Ländern
nützlich, damit EU-B2B nicht nur als Prüfbedarf erkannt wird. Keine gemeinsamen Dateien geändert.

Abschlusscheck ausgeführt, Netzwerkaufrufe dabei technisch unterbunden: Änderungen unter
`skills/einrichtung/` bleiben auftragsgemäß uncommittiert. CI ist ungeprüft; der lokal bekannte
`origin/main` liegt einen Commit voraus. Der vorhandene Kickoff zu Schritt 2 gehört nicht zu diesem
Auftrag. Kein Commit, Merge, Aufräumen fremder Dateien oder Browserlauf durchgeführt.
