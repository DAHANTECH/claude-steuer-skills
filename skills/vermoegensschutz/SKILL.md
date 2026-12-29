---
name: vermoegensschutz
description: "Vorbeugenden legalen Vermögensschutz empfehlen: Privatvermögen, Haftung begrenzen, Rücklagen, Versicherungen, Rechtsform, GmbH, UG, Güterstand und Vertragsrisiken. Proaktiv nur mit Profilfreigabe."
---

# Wann verwenden

Zuerst `empfehlungen.vermögensschutz` im eigenen Profil lesen. `aus` bedeutet keine Empfehlungen;
bei ausdrücklichem Wunsch zuerst die deaktivierte Einstellung und deren Änderung durch den Nutzer
klären. `auf_nachfrage` bedeutet nur auf ausdrückliche Frage reagieren. `proaktiv` erlaubt passende
Hinweise bei Vertragsprüfung, neuen Geschäftsrisiken, Liquiditätsplanung, Rechtsform- oder
Investitionsentscheidungen. Keine Hinweise in sachfremden Sitzungen. Fehlt das optionale Feld,
gilt entsprechend dem Schemasinn `auf_nachfrage`, niemals automatisch `proaktiv`.
Ungültige Werte zuerst klären. Die Freigabe für Steuergestaltung ist keine Freigabe für Vermögensschutz.

## Voraussetzungen je Ausbaustufe

**Stufe 1, von Hand:** Profil, vorhandenes Steuerpaket, Vermögens- und Schuldenübersicht, Verträge,
Bürgschaften und Versicherungspolicen lesen. Empfehlungen mit belegten Fakten in Markdown festhalten.

**Stufe 2, automatisch unterstützt:** Profil über das gemeinsame `scripts/profil.py` im Projekt,
`lade(profil_pfad())`, lesen. Tests nutzen ausschließlich `lade_musterfirma()`.
Unterlagen und Notizen aus `daten_pfad(...)` beziehen. Keine Vertragsänderung, Vermögensübertragung
oder Versicherungskündigung automatisieren. gbrain, Browserautomation und zusätzliche Dienste sind
keine Voraussetzung. Es gibt keinen schreibenden Programmablauf in diesem Modul.

## Einrichtung Schritt für Schritt

1. Rechtsform, Sitzland und Tätigkeit im Profil prüfen. Nicht pauschal von einem Einzelunternehmen
   oder unbegrenzter persönlicher Haftung ausgehen. Persönliche Bürgschaften separat ermitteln.
2. Modus `empfehlungen.vermögensschutz` und gemeinsame `empfehlungen.risikoneigung` wählen.
   Keine automatische Profiländerung. Zusätzliche Modulfelder werden nicht benötigt.
3. Vorhandene Verträge, Bescheide, Policen, fällige Verpflichtungen und tatsächliche Liquidität
   im eigenen Datenordner bereitstellen. Keine geschätzten Kontostände als Fakten verwenden.
4. Keine Zugangsdaten nötig. Bei vorhandenen angebundenen Quellen eigene Umgebungsvariablen oder
   Secrets nutzen; Zugangsdaten weder in Profil noch Notizen speichern. Ohne Anbindung von Hand arbeiten.

## Ablauf

1. **Profilfreigabe, Land und Lage prüfen.** Die Bausteine unten betreffen Deutschland.
   Für Österreich ausschließlich nach Prüfung des österreichischen Rechts im
   [RIS](https://www.ris.bka.gv.at/Bundesrecht/) und bei amtlichen Stellen empfehlen.
   Insbesondere deutsches GmbHG, BGB, InsO und ZPO nicht übertragen. Ohne Prüfung nur fehlende
   Informationen benennen; dieses Modul enthält keine vorgeprüften österreichischen Bausteine.
2. **Fakten zusammentragen.** Rechtsform, Eigentum, Schuldnerstellung, persönliche Sicherheiten,
   wesentliche Risiken, Deckungslücken, Liquidität und feste Zahlungstermine aus Originalunterlagen
   erfassen. Steuerpaket mit Kontostand und Bescheiden abgleichen; Gewinn ist keine freie Liquidität.
   Bei Ehe nur mit belegtem Güterstand arbeiten, keine Verträge oder gemeinsame Haftung unterstellen.
3. **Krisenprüfung vor Gestaltung.** Bestehende oder absehbare Ansprüche, Streit, Zahlungsunfähigkeit
   und drohende Vollstreckung erfragen, soweit nicht belegt. Bei solchen Anzeichen keine Übertragung
   zur Gläubigerabschirmung empfehlen. Zuerst Forderungen, Fälligkeiten und gesetzliche Pflichten
   klären; konkrete Insolvenz- und Vertretungspflichten rechtlich prüfen lassen. Auch lange vor
   einem Streit ist eine Übertragung nicht automatisch anfechtungsfest.
4. **Bausteine auswählen.** Stand **29.12.2026**; jeder Kandidat braucht eine aktuelle amtliche
   Rechtsprüfung, tatsächliche Voraussetzungen und Kosten. Nachfolgende Quellen sind Prüfanker,
   keine Zusicherung einer unangreifbaren Gestaltung.

   | Baustein | Voraussetzung und Fundstelle | Nutzen und Risiko |
   |---|---|---|
   | Privat- und Betriebsvermögen dokumentieren | Eigentum, Einlagen, Entnahmen und Konten eindeutig zuordnen; [§ 4 Abs. 1, 3 und 4 EStG](https://www.gesetze-im-internet.de/estg/__4.html), [§ 13 Abs. 2 GmbHG](https://www.gesetze-im-internet.de/gmbhg/__13.html) bei GmbH. | Bessere Nachweise und weniger Vermischung. Ein getrenntes Konto schafft beim Einzelunternehmen **keine Haftungsbegrenzung**. |
   | Liquiditätsrücklagen | Tatsächliche Steuerbescheide, Fälligkeiten und Betriebskosten als Grundlage; [§ 37 EStG](https://www.gesetze-im-internet.de/estg/__37.html); bei UG gesetzliche Rücklage nach [§ 5a Abs. 3 GmbHG](https://www.gesetze-im-internet.de/gmbhg/__5a.html). | Zahlungsfähigkeit stärken. Freiwillige Liquiditätsreserve ist weder steuerlicher Aufwand noch pfändungssicher; UG-Rücklage ist nicht mit einem Geldkonto gleichzusetzen. Keine unbelegte Pauschalquote vorgeben. |
   | Versicherungen | Tätigkeit, Schadenarten, Selbstbehalt, Ausschlüsse, Deckungssumme und zeitliche Deckung anhand Police prüfen; [§ 100 VVG](https://www.gesetze-im-internet.de/vvg_2008/__100.html), weitere Vertragspflichten gesondert prüfen. | Betriebs- oder Vermögensschadenhaftpflicht kann konkrete Risiken abdecken und unbegründete Ansprüche abwehren. Prämien gegen Deckung abwägen; kein pauschaler Vollschutz, bestehende Schäden nicht als neu ausgeben. |
   | Rechtsform | Risiko und Kosten einer GmbH/UG mit tatsächlicher Ausgangsform vergleichen; [§ 13 Abs. 2 GmbHG](https://www.gesetze-im-internet.de/gmbhg/__13.html), [§ 5a GmbHG](https://www.gesetze-im-internet.de/gmbhg/__5a.html), [§ 43 GmbHG](https://www.gesetze-im-internet.de/gmbhg/__43.html). | Trennung der Rechtsträger kann Haftung begrenzen. Altverbindlichkeiten, Bürgschaften, Geschäftsführerhaftung und Gründungshaftung verschwinden nicht. Gründungs-, Buchführungs- und Steuerfolgekosten prüfen. |
   | Güterstand | Nur wenn familiär einschlägig und tatsächlicher Vertrag bekannt: [§ 1363 BGB](https://www.gesetze-im-internet.de/bgb/__1363.html), [§ 1408 BGB](https://www.gesetze-im-internet.de/bgb/__1408.html), notarielle Form nach [§ 1410 BGB](https://www.gesetze-im-internet.de/bgb/__1410.html). | Zugewinngemeinschaft lässt Eigentum grundsätzlich getrennt. Gütertrennung ist kein pauschaler Schutz gegen eigene Schulden; Ausgleichs-, Erb- und Steuerfolgen sowie gemeinsame Verpflichtungen prüfen. Keine Übertragungen zur Gläubigerbenachteiligung. |
   | Haftungsgrenzen in Verträgen | Leistungsumfang, B2B/B2C, AGB oder individuell ausgehandelte Klausel prüfen; [§ 307 BGB](https://www.gesetze-im-internet.de/bgb/__307.html), [§ 309 Nr. 7 BGB](https://www.gesetze-im-internet.de/bgb/__309.html), [§ 310 BGB](https://www.gesetze-im-internet.de/bgb/__310.html). | Angemessene Grenzen können das Risiko reduzieren. Kein pauschaler Ausschluss für Personenschäden, Vorsatz oder grobe Fahrlässigkeit; B2B ist keine freie Ausnahme von Inhaltskontrolle. Unwirksame Klauseln schützen nicht. |
   | Altersvorsorge | Konkretes Produkt und Auszahlungsbedingungen gegen [§ 851c ZPO](https://www.gesetze-im-internet.de/zpo/__851c.html) prüfen, Grenzen und Altersbezug aktuell ermitteln. | Möglicher begrenzter Pfändungsschutz unter gesetzlichen Bedingungen; nicht jede Rentenversicherung ist geschützt. Bindung, Kosten und fehlende freie Verfügbarkeit beachten. |

5. **Risikoneigung beachten.** `vorsichtig`: Dokumentation, bedarfsgerechte Versicherungen und
   Liquidität mit klarer Rechtslage priorisieren. `ausgewogen`: zusätzlich wirtschaftlich belegte
   Rechtsform- und Vertragsalternativen vergleichen. `offensiv`: komplexere rechtlich tragfähige
   Strukturen nur mit belegter Grundlage, Gegenargumenten und vollständiger Kosten-/Steuerprüfung
   diskutieren. Keine Stufe rechtfertigt Gläubigerbenachteiligung oder ein Schutzversprechen.
   Fehlt die Risikoneigung, vor Empfehlung klären.
6. **Eigenprüfung.** Eigentümer und Schuldner je Position abgleichen, Belege und aktuelle Norm
   prüfen, Gegenargumente und ausgeschlossene Risiken benennen. Beträge mit einer unabhängigen
   Quelle gegenprüfen, etwa Police und aktuellem Versichererangebot oder Vertrag und Originalbescheid.
   Ohne Zweitquelle „UNGEPRÜFT“ festhalten. Bindende rechtliche Gestaltung mit konkreter Prüffrage
   an qualifizierte Rechtsberatung oder, wo vorgeschrieben, Notariat übergeben. Nicht pauschal delegieren.
7. **Empfehlung zur Entscheidung vorlegen.** Kosten und verbleibende Risiken erklären.
   Steuerfolgen berühren den Skill `steuergestaltung`; zuerst dessen eigene Profilfreigabe prüfen.
   Eine Steuerersparnis durch eine Schutzmaßnahme niemals ungeprüft behaupten.

### Pflichtformat jeder Empfehlung

| Feld | Inhalt |
|---|---|
| Maßnahme und Anlass | Profilbezug, konkret zu schützender Vermögenswert und Risiko |
| Fakten | `[Fakt]` für belegte Eigentums-, Vertrags- und Rechtslage mit Quelle und Datum |
| Bewertung | `[Einschätzung]` für Nutzen und Priorität; `[Spekulation]` für ungesicherte Annahmen, keine bezifferten Versprechen daraus |
| Nutzen und Kosten | Welches Risiko sinkt, einmalige/laufende Kosten, gebundene Liquidität und Restrisiko; ohne belegte Zahlen „nicht bezifferbar“ |
| Voraussetzungen | Jede Bedingung mit erfüllt, fehlt oder ungeprüft |
| Frist | Belegtes konkretes Datum oder sachlicher Auslöser, etwa vor Vertragsabschluss; keine erfundene Frist |
| Risiko | Niedrig/mittel/hoch mit Grund, Anfechtung, Steuerfolgen und Rückabwicklungsrisiko |
| Fundstelle mit Stand | Norm/Absatz, amtlicher Link, anwendbare Fassung und Abrufdatum; bei Lücke „Fassung nicht geprüft“ |
| Eigenprüfung | Originalnachweise, unabhängiger Abgleich, offene Punkte und gegebenenfalls konkrete juristische Prüffrage |
| Was du tun müsstest | Konkrete Schritte, Nachweise, Kosten, Formvorgaben und Entscheidung |
| Was passiert, wenn du nichts tust | Bestehende Haftung, Deckung oder Liquidität bleibt bestehen; tatsächliche Fristfolgen ohne Dramatisierung |

## Grenzen

Nur vorbeugender legaler Schutz. Keine versteckten Vermögensverschiebungen, Scheingeschäfte,
Rückdatierung oder Vereitelung berechtigter Ansprüche. Bestehende Gläubigerrechte und Anfechtung
prüfen, auch ohne akuten Streit. Bei Krisen keine Gestaltung zur Abschirmung empfehlen.
Keine Konten eröffnen, Verträge abschließen, kündigen, Gesellschaften gründen oder Vermögen übertragen.
Der Nutzer entscheidet nach Prüfung. Spätere schreibende Abläufe nur gesondert autorisiert und
ohne `--ausführen` als Probelauf. Abgaben schickt immer der Nutzer selbst ab.

## Fundstellen

Prüfstand **29.12.2026**. Kernanker in der Tabelle, vor konkreter Verwendung aktuelle Fassung
und Einzelfall prüfen. § 13 GmbHG, § 1363 BGB, § 100 VVG und § 309 BGB wurden in amtlichen
Quellen abgeglichen. Zusätzliche Normen sind ausdrücklich vor Umsetzung zu prüfende Anker:

- [§§ 3, 4 AnfG](https://www.gesetze-im-internet.de/anfg_1999/__3.html),
  [§ 4 AnfG](https://www.gesetze-im-internet.de/anfg_1999/__4.html): Gläubigeranfechtung.
- [§§ 129 ff. InsO](https://www.gesetze-im-internet.de/inso/__129.html): Insolvenzanfechtung;
  [§ 15a InsO](https://www.gesetze-im-internet.de/inso/__15a.html),
  [§ 15b InsO](https://www.gesetze-im-internet.de/inso/__15b.html): Pflichten in der Krise.
- [§ 288 StGB](https://www.gesetze-im-internet.de/stgb/__288.html): Vereiteln der Zwangsvollstreckung.
- Bei Umstrukturierung [UmwG](https://www.gesetze-im-internet.de/umwg_1995/) und
  [UmwStG](https://www.gesetze-im-internet.de/umwstg_2006/): nur nach Prüfung des konkreten Wegs,
  keine pauschale Aussage „steuerneutral“.

## Übernommene Logik und Prüfung

Übernommen: vorbeugende Prüfung, klare Voraussetzungen, Versicherungs-/Vertragsrisiken,
Rechtsformvergleich und Grenzen bei Gläubigerrechten. Weggelassen: persönliche Vermögenslage,
private Verträge und Ablageorte, feste Haftungsannahmen über den Nutzer und automatische Umsetzung.
Keine Änderungen an gemeinsamen Dateien erforderlich. Die Empfehlung bleibt eine begründete
Entscheidungsvorlage. Vor Ausgabe das Pflichtformat vollständig durchgehen; Rechtsanwendung
und tatsächlicher Nutzen müssen bei jeder Verwendung erneut belegt werden.
