# Stand

## 30.12.2026 (Nacht): Steuertipps-Videos sichtbar, Historie geprüft

- Rechner-App, Fixkosten Schritt 3 „Tipps & Videos“: Die Video-Karten fehlten ganz (Player war ein leerer
  Platzhalter, CSP `frame-src 'none'`). Jetzt Karten mit Player über youtube-nocookie.com; vor dem Klick lädt
  die App nichts von YouTube, auch keine Vorschaubilder. CSP erlaubt als Frame nur diesen Host.
- Die persönlichen Tipps erscheinen erst mit Deckungsmarge und Wunsch-Netto aus Schritt 2. Ohne diese Angaben
  zeigt Schritt 3 jetzt, wo sie einzutragen sind, und alle Videos zum Thema.
- FYNESTRA-Demo geprüft: Tipps und Videos erscheinen und spielen ab, sobald Schritt 3 aufgeklappt ist. Die
  Player-Korrekturen aus dem Codex-Review (siehe unten) sind auch dort übernommen, mit Codex-Review ohne Befund,
  Browserprüfung und grüner CI.
- Datenschutzprüfung der gesamten Historie (64 Commits, alle Blob-Versionen, Commit-Metadaten,
  Commit-Nachrichten, Refs, PRs, Issues) gegen die private Sperrliste und Muster für E-Mail, IBAN,
  Steuernummer, USt-IdNr. und lokale Pfade: keine echten Treffer. Formale Treffer nur auf zwei in
  `.leak-allow` freigegebene Werte (Name der Schwester-App, erfundene Beispiel-Steuernummer). Alle Commits mit
  noreply-Adresse. Gitleaks lokal nicht installiert; CI prüft mit Gitleaks.
- Werte 2027: Stand BGBl. 2026 I Nr. 435 (29.12.2026) weder Einkommensteuerreformgesetz 2027 noch
  Pflegeneuordnungsgesetz verkündet; `TARIFE[2027]` unverändert.
- Prüfungen: Vitest, Build, Python-Tests, Node-Tests, Datenschutz-Sperre 0 Treffer; Sichtprüfung hell und
  dunkel, Videos im Browser abgespielt, kein YouTube-Abruf vor dem Klick (Netzwerkprotokoll).
- Codex-Review mit drei Rechecks, sieben Befunde behoben: Player passt in niedrige Fenster, läuft minimiert
  beim Schrittwechsel weiter (Zustand außerhalb der Schritte), endet beim Verlassen des Rechners, Fokus bleibt im
  Dialog (Hintergrund inert, Fokuswächter) und kehrt beim Schließen zurück, Mini-Player nach Resize sichtbar,
  Escape anderer Menüs beendet das Video nicht.

## 29.12.2026: Paket vollständig, Repo noch privat

- 15 Module unter `skills/` (seit dem Rechner 16, siehe README), ausgeliefert als Claude-Code-Plugin `steuer-skills` im Marketplace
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

## 30.12.2026: Dunkelmodus nachgeschärft, nächste Schritte

- Dunkelmodus: gedämpfter Text #9da3a0 (auf allen Flächen mindestens 4,5:1, auch Dialoge und getönte
  Statuskarten), Rahmen #363b39 (vorher gleich der grauen Fläche, also unsichtbar), Scrim über Token.
  Gleiches in FYNESTRA. Hellmodus unverändert. Codex-Review: zwei Befunde behoben.
- Werte 2027: Einkommensteuerreformgesetz 2027 und Pflegeneuordnungsgesetz weiterhin nicht verkündet
  (Stand 30.12.2026); `TARIFE[2027]` unverändert.
- Nächste Schritte: Steuertipps und Videos im Fixkostenrechner sichtbar machen (Schritt 3 ist zugeklappt,
  `frame-src 'none'` blockiert die eingebetteten Videos); Historie vor dem Öffentlichschalten prüfen; Repo
  öffentlich schalten; Installationstest.

## 29.12.2026 (Nacht): Tarife 2027 und Bedienung der Rechner-App

- Planjahr 2027 wählbar. Alle Steuer- und Beitragswerte stehen mit Fundstelle in `TARIFE`
  (`apps/rechner/src/lib/tax/estimate2026.ts`), Recherche 29.12.2026:
  - Einkommensteuer 2027 nicht amtlich: Einkommensteuerreformgesetz 2027 (BT-Drs. 21/8235, Grundfreibetrag
    12.564 €) bis 29.12.2026 nicht verabschiedet. Gerechnet mit § 32a EStG ab VZ 2026; die App zeigt das an.
    Ebenso Kinderfreibetrag/Kindergeld (vom Rechner nicht genutzt). Soli-Freigrenze 20.350 € unverändert.
  - KV/PV 2027 amtlich: BBG KV 6.375 €/Monat, Bezugsgröße 4.130 € (BGBl. 2026 I Nr. 387), Mindestbemessung
    1.376,67 €, durchschnittlicher Zusatzbeitrag 2,9 % (BAnz AT 30.10.2026 B5). PV-BBG nach geltendem
    § 55 Abs. 2 SGB XI 6.075 €, Zuschlag Kinderlose 0,6: Das Pflegeneuordnungsgesetz (BBG wie KV,
    Zuschlag 0,9) ist beschlossen, bis 29.12.2026 aber nicht verkündet. Nach Verkündung `TARIFE[2027]` anpassen.
  - GewSt und § 35 EStG unverändert; KSt 15 % bis VZ 2027 (14 % erst ab 2028).
- Jahresendrechner rechnet das Folgejahr mit dessen Tarif. Fixkostenrechner nutzt für 2027 die Kosten 2026.
- Fehler behoben: Soli-Freigrenze bei Zusammenveranlagung war 20.350 statt 40.700 €; KV-Höchstbeitrag
  rundete wegen Gleitkomma einen Cent zu niedrig. Beides auch in FYNESTRA behoben, dort zusätzlich die
  Splitting-Zone.
- Bedienung: Seitenmenü links wie FYNESTRA, Hell/Dunkel, „Mit KI-Agent importieren“
  (`skills/rechner/scripts/agent_import.py`, Datei `daten/rechner/import.json`), feste Schrittleiste im
  Fixkostenrechner.
- Prüfungen: Vitest, Python-Tests, Build, Datenschutz-Sperre 0 Treffer; Tarif-Tests mit Handrechnung je Zone
  (ledig und verheiratet); Codex-Review mit Recheck, Claude-Review des Codex-Baus; Sichtprüfung hell und dunkel.

## Veröffentlicht am 30.12.2026

- Repo öffentlich: https://github.com/DAHANTECH/claude-steuer-skills (`gh repo view` zeigt PUBLIC, Abruf ohne
  Anmeldung 200). Vorher Datenschutzprüfung der gesamten Historie ohne echte Treffer (siehe oben).
- Installationstest in einer frischen Claude-Code-Umgebung (leerer Konfigurationsordner):
  `claude plugin marketplace add DAHANTECH/claude-steuer-skills` und `claude plugin install steuer-skills@dahantech`
  erfolgreich; Plugin `steuer-skills` 0.1.0 mit allen 16 Modulen installiert. Die Schrägstrich-Befehle
  `/plugin …` in einer laufenden Sitzung sind dieselben Befehle, dort nicht gesondert getestet.

## Bekannte Grenzen

- Belegerkennung aus PDFs ist heuristisch; Unklares bleibt „prüfen“.
- DATEV-Schnittstelle ist inoffiziell (siehe `HINWEIS.md`); Klickweg als Ausweichweg.
- Kein Modul für andere Buchhaltungsprogramme; OSS/ZM für Sitz AT nicht abgedeckt.
- Einkommensteuer 2027 und Pflegereform noch nicht amtlich: nach Verkündung `TARIFE[2027]` nachziehen
  (der Entwurf bringt eine zusätzliche 47-%-Stufe, dafür braucht die Tarifformel eine weitere Zone).
