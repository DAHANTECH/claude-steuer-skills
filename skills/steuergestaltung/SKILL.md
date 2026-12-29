---
name: steuergestaltung
description: "Legale Steuergestaltung empfehlen: Steuern sparen, Jahresende, Investitionsabzugsbetrag, Sonderabschreibung, GWG, Zufluss und Abfluss, Vorauszahlungen und Abgabezeitpunkt. Proaktiv ausschließlich bei passender Profilfreigabe."
---

# Wann verwenden

Vor jeder Bearbeitung `empfehlungen.steuergestaltung` im eigenen Profil lesen:

| Einstellung | Verhalten |
|---|---|
| `aus` | Keine Empfehlungen, auch keine beiläufigen Tipps. Bei ausdrücklichem Wunsch erst auf die deaktivierte Einstellung hinweisen und deren Änderung durch den Nutzer klären. |
| `auf_nachfrage` | Nur bei einer ausdrücklichen Frage nach Gestaltung tätig werden. |
| `proaktiv` | Bei Steuerpaket, Monatsabschluss, Gewinnprognose, Investitionsplanung oder Jahresende passende Möglichkeiten ansprechen. Im vierten Quartal Fristen priorisieren. Nicht in sachfremden Sitzungen. |

Fehlt der Wert oder ist er ungültig: keine proaktive Tätigkeit, Profil klären.
Keine Umsetzungsvollmacht aus dem Empfehlungsmodus ableiten. Der Nutzer entscheidet.

## Voraussetzungen je Ausbaustufe

**Stufe 1, von Hand:** Eigenes Profil, aktuelles Steuerpaket samt Prüfhinweisen, Bescheide,
Investitionsvorhaben und Zahlungsnachweise lesen. Fehlende Angaben gebündelt erfragen und
Empfehlungen als Markdown-Notiz mit Quellen festhalten. Keine Zusatzwerkzeuge nötig.

**Stufe 2, automatisch unterstützt:** Profil über `scripts/profil.py` im Projekt laden:
`lade(profil_pfad())`, für Tests ausschließlich `lade_musterfirma()`. Steuerpaket und Notizen
unter `daten_pfad(...)` lesen. Berechnungen mit belegten Daten nachvollziehbar ausführen,
aber weder Buchungen noch Anträge oder Zahlungen auslösen. Keine automatische Überwachung
oder Hintergrundplanung. Kein eigenes Rechenskript erforderlich.

## Einrichtung Schritt für Schritt

1. Eigenes Profil einrichten und mit dem gemeinsamen Profilwerkzeug prüfen. `firma.sitzland`,
   Rechtsform, Gewinnermittlung, weitere Einkünfte, Familienstand und Zusammenveranlagung prüfen.
2. Empfehlungsmodus und `empfehlungen.risikoneigung` bewusst wählen. Das Profil wird nicht
   durch diesen Skill still geändert. Keine zusätzlichen Modulfelder nötig.
3. Aktuelles Steuerpaket und zugehörige Originalnachweise im Datenordner bereitstellen.
   Den tatsächlichen Veranlagungszeitraum feststellen: Das gemeinsame Schema enthält derzeit
   **kein Steuerjahr**, daher niemals das Rechnerdatum als Steuerjahr verwenden.
4. Zugangsdaten sind für diesen Empfehlungs-Skill nicht nötig. Für eine vorhandene angebundene
   Datenquelle eigene Zugangsdaten als Umgebungsvariable oder Secret einrichten; nicht in Profil,
   Ergebnisnotiz oder Chat schreiben. Ohne Anbindung funktioniert der manuelle Ablauf vollständig.

## Ablauf

1. **Freigabe und Rechtsraum prüfen.** Bei `DE` die nachfolgenden Kandidaten verwenden.
   Bei `AT` keine deutschen Grenzen, Tarife oder Paragrafen übertragen. Stattdessen den konkreten
   Sachverhalt im [RIS](https://www.ris.bka.gv.at/Bundesrecht/) und beim
   [österreichischen BMF](https://www.bmf.gv.at/) prüfen; ohne überprüfte österreichische Grundlage
   keine bezifferte Empfehlung. Dieses Modul enthält keine vorgeprüften österreichischen Bausteine.
2. **Lage belegen.** Profil, Steuerpaket, offene Prüfhinweise, Bescheide und geplante Investitionen
   zuerst lesen. Gewinnprognose, zu versteuerndes Einkommen, Liquidität, Vorjahre und Folgejahr
   getrennt erfassen. Ein EÜR-Zahlungssaldo ist kein endgültiger Gewinn, Gewinn ist kein zu
   versteuerndes Einkommen. Kapitalgesellschaften nicht mit dem persönlichen ESt-Tarif rechnen.
   Quellenbezeichnung, Zeitraum, Abrufdatum und Vollständigkeit jeder Zahl protokollieren.
3. **Lücken klären.** Fehlen Jahr, Betrag, Nutzungsumfang oder Rechtsvoraussetzungen, gezielt fragen.
   Bis dahin nur einen als offen bezeichneten Prüfauftrag nennen, keine fiktive Ersparnis ausgeben.
4. **Risikoneigung anwenden.**

   | Profil | Auswahl |
   |---|---|
   | `vorsichtig` | Klar geregelte, belegte Standardfälle; keine strittigen Auslegungen empfehlen. |
   | `ausgewogen` | Zusätzlich Wahlrechte und Alternativen mit vollständigen Voraussetzungen und belastbarer amtlicher Auslegung vergleichen. |
   | `offensiv` | Auch rechtlich vertretbare strittige Auslegungen als gesonderte Option diskutieren, nur mit konkreter Fundstelle, Gegenauffassung, möglicher Nachzahlung und Verfahrensrisiko. Ohne tragfähige Grundlage kein Vorschlag. |

   Höhere Risikoneigung erlaubt keine falschen Tatsachen, unvollständigen Erklärungen oder
   missbräuchlichen Gestaltungen. Unbekannte Risikoneigung zuerst klären, nicht frei wählen.
5. **Kandidaten passend auswählen.** Die Tabelle ist eine Prüfliste, keine Einkaufsliste.
   Stand der geprüften Kernnormen: **29.12.2026**. Vor jeder konkreten Empfehlung amtliche
   Fassung für das betroffene Jahr, § 52 EStG und gegebenenfalls BMF-/BFH-Auslegung prüfen.
   Nicht erreichbare Quelle als „Fassung nicht geprüft“ kennzeichnen; keine geprüfte Rechtslage behaupten.

   | Baustein und Fundstelle | Voraussetzung und Handlung | Frist und Risiko |
   |---|---|---|
   | IAB, [§ 7g Abs. 1 bis 4 EStG](https://www.gesetze-im-internet.de/estg/__7g.html) | Geplantes begünstigtes bewegliches Anlagegut, Gewinn- und Nutzungsbedingungen sowie offene IAB prüfen. Bis zu 50 % vorziehen; Gewinngrenze 200.000 EUR und betriebliche Summengrenze gesondert prüfen. | Regelmäßig Investition bis Ende des dritten folgenden Wirtschaftsjahres; Altfallverlängerungen prüfen. Rückgängigmachung und Zinsen bei Nichterfüllung; spätere AfA sinkt. |
   | Sonderabschreibung, [§ 7g Abs. 5 und 6 EStG](https://www.gesetze-im-internet.de/estg/__7g.html) | Begünstigtes Anlagegut, Vorjahresgewinn und Nutzung prüfen; neben normaler AfA möglich, kein vorheriger IAB zwingend. Für Anschaffungen nach 2023 bis insgesamt 40 %, Anwendungsjahr prüfen. | Anschaffungs-/Herstellungsjahr und vier Folgejahre; keine zusätzliche dauerhafte Abschreibungsmasse. Verlust der Begünstigung bei verletzter Nutzung. |
   | GWG, [§ 6 Abs. 2 EStG](https://www.gesetze-im-internet.de/estg/__6.html) | Abnutzbares bewegliches, selbständig nutzbares Anlagegut; Grenze 800 EUR nach gesetzlicher Umsatzsteuerbereinigung prüfen, Dokumentationspflicht beachten. Sammelposten nach Abs. 2a als alternative Jahresentscheidung prüfen. | Anschaffung/Herstellung und Betriebsbereitschaft müssen im betreffenden Jahr liegen; Bestellung oder Zahlung allein genügt nicht. Fehlende Selbständigkeit verhindert Sofortabzug. |
   | Zufluss/Abfluss, [§ 11 EStG](https://www.gesetze-im-internet.de/estg/__11.html) | Bei EÜR echte Zahlungszeitpunkte, Verträge und wirtschaftlichen Bedarf prüfen. Bilanzierung folgt anderen Periodisierungsregeln. AfA wird durch Zahlung nicht zum Sofortabzug. | Zahlung um den Jahreswechsel; Zehntagesregel, Fälligkeit und wiederkehrenden Charakter gemeinsam prüfen. Nutzungsüberlassung über fünf Jahre hat Verteilungsregeln. |
   | Vorauszahlungen, [§ 37 Abs. 3 EStG](https://www.gesetze-im-internet.de/estg/__37.html) | Belastbare neue Einkommensprognose mit bisherigen Festsetzungen vergleichen und begründeten Anpassungsantrag vorbereiten. | Vor nächster Fälligkeit planen; Antrag stoppt Zahlungspflicht nicht. Reiner Liquiditätseffekt, keine Senkung der endgültigen Jahressteuer. |
   | Abgabezeitpunkt, [§ 149 AO](https://www.gesetze-im-internet.de/ao_1977/__149.html) | Erwartete Erstattung/Nachzahlung, Beratungsstatus, tatsächliches Jahr und individuelle Aufforderung prüfen. Frühe vollständige Abgabe kann Erstattung beschleunigen. | Genaue Frist aus Norm und Übergangsrecht ermitteln, nicht pauschal 31. Juli behaupten. Späte Abgabe innerhalb der Frist garantiert keinen Zahlungsaufschub; Zinsen und Zuschläge gesondert prüfen. |

6. **Vergleich rechnen.** Gleiche notwendige Ausgabe einmal „jetzt“, einmal „Folgejahr“ ansetzen,
   nicht versehentlich in beiden Jahren. Für jedes Jahr tatsächliche Tarifgrundlage verwenden.
   Steuerwirkung als Differenz der Jahressteuern vor/nach Maßnahme, nicht pauschal aus Gewinn × 42 %.
   Grobe Grenzsatzrechnung nur als [Einschätzung] mit belegtem Grenzsatz und Grenzen ausgeben.
   Gesamtsteuer beider Jahre, verbleibende Liquidität, Anschaffungskosten und Folgeeffekte gegenüberstellen.
   Soli, Kirchensteuer, gegebenenfalls Gewerbesteuer und § 35 EStG sowie Sozialbeiträge gesondert
   berücksichtigen oder ausdrücklich als nicht berechnet ausweisen. Verlustverrechnung und
   AfA-Folgewirkungen können einen längeren Vergleich als zwei Jahre erfordern.
   Gleiche Gesamtsteuer bedeutet Steuerstundung; ein Liquiditätsvorteil ist keine Steuerersparnis.
   Eine bloß steuerlich motivierte unnötige Ausgabe kostet regelmäßig mehr, als sie spart.
7. **Eigenprüfung durchführen.** Voraussetzungen Punkt für Punkt mit Belegen abhaken.
   Rechtsstand und Gegenargumente prüfen. Für die Zweitrechnung eine unabhängige Datenquelle
   heranziehen, etwa Bescheid und Originalrechnungen statt erneut denselben Export zu verwenden.
   Fehlende unabhängige Quelle als „UNGEPRÜFT“ benennen. Doppelabzüge, nicht abziehbare Kosten,
   Fristen, Finanzierung und spätere Rückabwicklung ausdrücklich durchgehen.
8. **Empfehlung vorlegen**, nach Frist und belastbarem Nutzen sortiert. Bei Überschneidung mit
   Vermögensschutz dessen eigenen Profilmodus prüfen; keine Freigabe zwischen Skills vererben.

### Pflichtformat jeder Empfehlung

| Feld | Inhalt |
|---|---|
| Maßnahme und Anlass | Konkreter Bezug zum Profil und belegten Bedarf |
| Fakten | `[Fakt]` nur für nachgewiesene Zahlen und geprüfte Rechtslage, jeweils Quelle und Zeitraum |
| Bewertung | `[Einschätzung]` für Prognose, Nutzen und Risiko; `[Spekulation]` für offene Annahmen, niemals als Rechengrundlage ausgeben |
| Geschätzte Ersparnis | Betrag/Spanne und Rechenweg, getrennt von Stundung und Liquidität; bei Datenlücken „nicht berechenbar“ mit fehlender Eingabe |
| Voraussetzungen | Nachweise und Status je Bedingung: erfüllt, fehlt oder ungeprüft |
| Frist | Konkretes Datum und erforderliches Ereignis, etwa Lieferung, Zahlung oder Antrag |
| Risiko | Niedrig/mittel/hoch mit Begründung, Gegenauffassung und möglicher Nachzahlung |
| Fundstelle mit Stand | Paragraf/Absatz, amtlicher Link, geprüfte Fassung/Anwendungsjahr, Abrufdatum; bei Lücke „Fassung nicht geprüft“ |
| Eigenprüfung | Datenabgleich, unabhängige Quelle, Gegenrechnung, offene Punkte |
| Was du tun müsstest | Konkrete Schritte, Nachweise, Kosten und Entscheidung des Nutzers |
| Was passiert, wenn du nichts tust | Fortgeltender Standardfall, verpasste Frist oder unveränderte Steuer; keine erfundene Sanktion |

## Grenzen

Nur legale Steuervermeidung. Keine Hinterziehung, Scheingeschäfte, Rückdatierung, verschwiegenen
Einnahmen oder falschen Belege. Gestaltungsmissbrauch nach § 42 AO prüfen. Keine Käufe, Buchungen,
Anträge, Profiländerungen oder Abgaben ausführen. Abgaben schickt immer der Nutzer selbst ab.
Ein späterer schreibender Ablauf braucht eine eigene Autorisierung und ohne `--ausführen` einen
Probelauf; die Empfehlung ist niemals diese Autorisierung.

## Fundstellen

Prüfstand **29.12.2026**: Kernnormen in der Kandidatentabelle. Zusätzliche Prüfquellen:

- [BFH vom 16.02.2022, X R 2/21](https://www.bundesfinanzhof.de/de/entscheidung/entscheidungen-online/detail/STRE202210085/):
  Zahlung und Fälligkeit bei regelmäßig wiederkehrenden Ausgaben im kurzen Zeitraum.
- [§ 32a EStG](https://www.gesetze-im-internet.de/estg/__32a.html),
  [§ 35 EStG](https://www.gesetze-im-internet.de/estg/__35.html),
  [§ 52 EStG](https://www.gesetze-im-internet.de/estg/__52.html): Tarif, Anrechnung und Anwendung;
  vor einer Berechnung jahresbezogen prüfen, hier kein Tarif implementiert.
- [Art. 97 § 36 EGAO](https://www.gesetze-im-internet.de/aoeg_1977/art_97__36.html),
  [§ 152 AO](https://www.gesetze-im-internet.de/ao_1977/__152.html),
  [§ 233a AO](https://www.gesetze-im-internet.de/ao_1977/__233a.html):
  Übergangsfristen, Verspätungszuschlag und Zinsen vor konkreter Fristempfehlung prüfen.
- [§ 42 AO](https://www.gesetze-im-internet.de/ao_1977/__42.html) und
  [§ 370 AO](https://www.gesetze-im-internet.de/ao_1977/__370.html): rechtliche Grenzen.

## Übernommene Logik und offene Erweiterung

Übernommen: profilbezogene Vorschläge, belegte Zahlen, Eigenprüfung, Zweijahresvergleich und
Trennung von Stundung und Ersparnis. Weggelassen: private Finanzmodelle, Angehörigenverträge,
feste persönliche Grenzsteuersätze, App-/API-Abhängigkeiten und lokale Datenpfade.
Rechnen, ob eine Ausgabe vor dem 31.12. Steuer spart oder nur verschiebt, und den Vergleich
Einzelunternehmen oder GmbH übernimmt der Skill `rechner` (grafische Rechner im Browser). Für
konkrete Zahlen dorthin wechseln und das Ergebnis hier als Empfehlung mit Fundstelle einordnen.
