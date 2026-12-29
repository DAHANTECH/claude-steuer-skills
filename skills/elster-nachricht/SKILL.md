---
name: elster-nachricht
description: "Sonstige Nachricht an das Finanzamt, Finanzamt anschreiben, Mitteilung oder formlosen Antrag in ELSTER vorbereiten. Text und Absender aus Profil bis Prüfen; Absenden durch den Nutzer."
---

# Sonstige Nachricht an das Finanzamt

## Wann verwenden

Für sachliche Mitteilungen, zu denen kein spezielles ELSTER-Formular vorgesehen ist.
„Schreib die Nachricht“ bedeutet Entwurf. Keine Erklärung ohne ausdrückliche Nutzerübermittlung.

## Voraussetzungen je Ausbaustufe

- **Stufe 1:** Profil und vom Nutzer geprüfte Textdatei, manuelles Einfügen in Mein ELSTER.
- **Stufe 2:** Python 3.12 und Projektabhängigkeiten; `scripts/nachricht.py` prüft Text und
  Stammdaten und kann einen lokalen Entwurf speichern.
- Anlass und Fallbezeichner, endgültiger Text, ausdrückliche Anlagenliste oder „keine“,
  Angabe zur erwarteten Antwort und gegebenenfalls Wiedervorlagedatum. Fehlt etwas: ABBRUCH.

## Einrichtung Schritt für Schritt

1. Profil mit Firma, Steuernummer, Finanzamt, Anschrift und bei Einzelunternehmen/Freiberuflern
   Personennamen prüfen. Andere Rechtsformen verwenden die Firma als Absender. Sitz DE vorausgesetzt.
2. Private Datenwurzel über `STEUER_SKILLS_DATEN`, Profil über `STEUER_SKILLS_PROFIL` oder
   `--profil` einstellen. Keine fest eingebauten Firmendaten oder Ordner.
3. Nutzer richtet Mein ELSTER ein und verwahrt Zertifikat/Passwort im eigenen Secret-Speicher.
   Anmeldung durch den Nutzer; keine Zugangsdaten in Profil, Repo, Chat oder Entwurf. Das Skript
   benötigt keine Secrets, spätere Werkzeuge dürfen nur Nutzer-Secrets/Umgebung verwenden.
4. Textdatei in UTF-8: erste Zeile Betreff, Leerzeile, danach vollständiger freigegebener Text
   einschließlich gewünschter Signatur. Keine Tatsachen, Namen oder Sachverhalte ergänzen,
   die nicht aus Auftrag und Profil belegt sind. Höchstens 15.000 Zeichen Nachrichtentext.

## Ablauf

1. Passendes Formular prüfen: Einspruch, Fristverlängerung, Änderung von Adresse/Bankverbindung,
   Vorauszahlungen oder Belegnachreichung haben eigene Wege. Fristwahrende Erklärungen nicht
   ungeprüft als „Sonstige Nachricht“ behandeln. Anlass im Betreff und Text dokumentieren.
2. Vom Skill-Ordner aufrufen:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/nachricht.py" --fall mitteilung --textdatei nachricht.txt --ohne-anlagen --keine-antwort
   ```

   Anlagen alternativ wiederholt mit `--anlage` angeben. Erwartete Antwort:
   `--antwort-erwartet --wiedervorlage JJJJ-MM-TT` statt `--keine-antwort`.
   Ohne `--ausführen` nur Prüfung, keine Datei oder Portalaktion.
3. Mit `--ausführen` nur lokale Speicherung unter
   `daten_pfad('elster-nachricht', <fall>, 'entwurf.json')`. Bestehender Fallordner führt zum
   Abbruch, keine Überschreibung. Absender wird aus dem Profil ergänzt, Text bleibt unverändert.
   PDF/XML-Anlagen müssen vorhanden, nicht leer und höchstens 10 MB je Datei sein; aktuelle
   Portalgrenzen und Anlageninhalte zusätzlich prüfen. Keine Anlagen automatisch versenden.
4. Nutzer liest den endgültigen Entwurf. Erst danach Portalvorbereitung im ausdrücklich
   beauftragten Ausführungsmodus (`--ausführen`); sonst nur Klickanleitung liefern. Die lokale
   Skriptoption öffnet selbst kein Portal.
5. Nutzer meldet sich in Mein ELSTER an. „Meine Formulare → Übermittelte Formulare“ auf
   gleiche Nachricht prüfen. Bei identischem Versand nur Bestätigung sichern, nicht erneut senden.
6. [Sonstige Nachricht an das Finanzamt](https://www.elster.de/eportal/formulare-leistungen/alleformulare/eingsonstnachr)
   öffnen. Ohne Datenübernahme beginnen oder übernommene Daten vollständig prüfen. Eine
   Datenübernahme kann alte Texte und Anlagen enthalten. Fremde Entwürfe nicht verändern.
7. Finanzamt und Steuernummer aus Profil eintragen, Steuerpflichtigen-/Absenderrolle prüfen.
   Geschäftsanschrift ist nicht automatisch Wohnanschrift: verlangt das Portal weitere Angaben,
   Nutzer ergänzt sie. Keine private Anschrift oder Personenart aus Firmenname ableiten.
8. Betreff und Text vollständig ersetzen, danach Wortlaut und Länge gegen die freigegebene
   Datei vergleichen. Alte Anlagen ausschließen; nur ausdrücklich freigegebene Anlagen übernehmen.
   Hausnummer und Zusatz getrennt prüfen, keine doppelte Hausnummer. Zusammenveranlagung und
   abweichenden Absender nach tatsächlichem Anlass prüfen, nicht pauschal vorbelegen.
9. „Prüfen der Eingaben“. Fehlermeldungen beheben, Prüfansicht zeigen und stoppen.
   **Der Nutzer liest die endgültige Fassung und klickt Absenden.**
10. Bestätigung, Ticket, Eingangszeit, gesendeten Text und Anlagenverzeichnis unter
    `daten_pfad('elster-nachricht', <fall>, 'abgabe')` sichern. Nur tatsächlichen Portalnachweis
    als gesendet markieren. Wiedervorlage bei erwarteter Antwort separat festhalten.

## Grenzen

Kein automatischer Rechtsbehelf, keine Fristberechnung und kein Versand. Inhaltsprüfung und
Formularwahl lassen sich nicht durch Textlänge oder Profilvalidierung ersetzen. Fehlende
personenbezogene Angaben nicht erfinden; Portalprüfung durch die steuernde Sitzung.
Keine eigenen Moduleinstellungen oder zusätzlichen Profilregeln erforderlich.

## Fundstellen

Stand: **29.12.2026**.

- [Amtlicher ELSTER-Formulareinstieg](https://www.elster.de/eportal/formulare-leistungen/alleformulare/eingsonstnachr).
- [§ 87a AO](https://www.gesetze-im-internet.de/ao_1977/__87a.html) zur elektronischen Kommunikation;
  [§ 357 AO](https://www.gesetze-im-internet.de/ao_1977/__357.html) für den gesonderten Einspruchsweg.
- Herkunft: private Vorlage `buchh-elster-nachricht-finanzamt`, nur Ablauf und Fehlervermeidung,
  keine Personenangaben, Fallakten oder privaten Pfade.
