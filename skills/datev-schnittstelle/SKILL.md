---
name: datev-schnittstelle
description: "DATEV-Schnittstelle ermitteln, Netzwerkprotokoll mitlesen, SOAP-Endpunkte oder Client-Version aus der eigenen angemeldeten Playwright-Sitzung prüfen."
---

# Schnittstelle aus der eigenen Sitzung ermitteln

## Wann verwenden

Wenn wiederholte lesende Arbeiten über die Oberfläche zu aufwendig sind oder ein
bisheriger Aufruf nicht mehr passt. Erst den aktuellen Verkehr beobachten, nie
Kennungen, Versionsnummern oder Request-Objekte aus einer fremden Sitzung übernehmen.

## Voraussetzungen je Ausbaustufe

- Stufe 1 von Hand: Nutzer arbeitet in seiner eigenen Unternehmen-online-Sitzung;
  der Klickweg aus `datev-zuordnung` bleibt vollständig nutzbar.
- Stufe 2 automatisch: vom Nutzer freigegebene Playwright-Sitzung mit eigenem Login
  und zweitem Faktor. Python 3.12 nur für die optionale reine Offline-Logik.
  Kein allgemeiner DATEV-API-Schlüssel, kein Passwort im Skript. Authentifizierung
  erfolgt durch die bestehenden Sitzungscookies im Browser.

## Einrichtung Schritt für Schritt

1. Firmenprofil über `scripts/profil.py` laden. `STEUER_SKILLS_DATEN` ausdrücklich
   auf einen privaten Ort außerhalb des Repos setzen. Der Standard `data/` liegt
   sonst im Repo. Aufzeichnungen können personenbezogene Daten enthalten.
2. Nutzer öffnet Unternehmen online und meldet sich selbst an. Währenddessen keine
   Navigation, Reloads oder Prüfaufrufe. Erst nach seiner Rückmeldung weiterarbeiten.
3. Nutzungsbedingungen und eigenen Berechtigungsumfang prüfen. Die interne Schnittstelle
   ist undokumentiert und kein zugesicherter Integrationsvertrag. Bei Einschränkung,
   unklarer Zulässigkeit oder veränderter Antwort den normalen Klickweg verwenden.
4. Netzwerkprotokoll vor einer lesenden UI-Aktion aktivieren. Vorhandenes Playwright-
   Netzwerkwerkzeug nutzen oder am bestehenden `page` einen Listener registrieren:

```javascript
// Nur Metadaten im Speicher sammeln, keine Cookies oder Token ausgeben.
const beobachtet = [];
const merken = request => {
  const url = new URL(request.url());
  if (/bokoump|document-service/.test(url.pathname)) {
    beobachtet.push({ursprung: url.origin, endpunkt: url.pathname,
                      methode: request.method()});
  }
};
page.on('request', merken);
// Jetzt in der Oberfläche eine kleine Umsatzliste oder Belegsuche öffnen.
// Danach Listener lösen:
page.off('request', merken);
```

Das Beispiel setzt eine bereits verbundene `page` voraus und startet keinen neuen
Browser. `bokoump` und `document-service` sind nur historische Dienstfilter; falls
sie nichts finden, aktuellen Fetch/XHR-Verkehr der eigenen UI-Aktion untersuchen.
Nicht Fremddomains oder andere Tabs mitschneiden. Schreibversuche gehören nicht zur
Ermittlung des lesenden Weges.

## Ablauf

1. Beim passenden Request URL-Ursprung, Pfad, Headernamen, SOAP-Action,
   Content-Type, Clientname und Client-Version aus dem Request übernehmen.
   Payload intern ansehen, nicht ins Chatprotokoll drucken. Beraternummer,
   Mandantennummer und Sitzungs-/Mandatskontext müssen aus derselben aktuellen
   Sitzung stammen und zum im Browser ausgewählten Unternehmen passen.
2. XSRF-Verfahren beobachten: Welcher Cookie wird in welchen Header übernommen?
   Wird er dekodiert oder anders übertragen? Nichts raten. Cookie-/Tokenwerte nur
   im Speicher halten und unmittelbar vor Aufrufen frisch lesen. HttpOnly-Cookies
   nicht über JavaScript erzwingen; der Browser sendet sie selbst.
3. Die Anwendung kann in einem fremden `contentwp`-iframe laufen. Den tatsächlichen
   Playwright-Frame auswählen und dessen URL-Ursprung prüfen. Aufrufe im Frame mit
   Browser-Sitzung und `credentials: 'include'` ausführen. Kein direkter Zugriff
   vom Elternfenster auf Cross-Origin-DOM, kein externes HTTP-Skript mit kopierten Cookies.
4. Protokoll und Methoden aus beobachteten Aufrufen übernehmen. Historische Beispiele:
   `/api/amr/bokoump-legacy-services/v1/services/Ajax`,
   `/api/amr/document-service-legacy/v1/services/Ajax`, `getTransactions`,
   `getBelegeMetaData`, `getGuidsOfAssignedDocuments`. Diese Namen und Pfade können
   sich ändern und müssen neu ermittelt werden. POST bedeutet bei SOAP nicht automatisch
   Schreiben: Für die Leseprüfung die **beobachtete lesende Methode** ausdrücklich erlauben.
5. Mit genau einem kleinen lesenden Aufruf prüfen. Zeitraum und Menge begrenzen,
   Ergebnis gegen einen bekannten Umsatz oder Beleg der UI prüfen. HTTP 200 allein
   reicht nicht: Login-HTML, SOAP-Fault, leere Treffer oder falscher Mandant sind kein
   erfolgreicher Test. SOAP-Antworten können inneres escaped XML in `callReturn` enthalten.
   Beide Ebenen prüfen, DTD/Entities ablehnen. Bei Fehler sofort stoppen.
6. Nur bestätigte Metadaten unter `daten_pfad('datev', 'schnittstelle.json')` speichern:
   Ursprung, Endpunkte, Client-Version, Header-/Cookie-Namen des XSRF-Verfahrens,
   Berater-/Mandantenkontext, Prüfzeitpunkt und Ergebnis der Leseprüfung. **Nie im Repo**,
   nie Cookies, Tokenwerte, Authorization-Header oder vollständige Bankobjekte persistieren.
   Vor einer neuen Sitzung neu ermitteln; die Datei ist Dokumentation, kein Login-Ersatz.
7. Optional `scripts/schnittstelle.py` importieren: `ermitteln(har)` verarbeitet einen
   HAR-förmigen JSON-Mitschnitt mit `log.entries[].request` und liefert nur ausgewählte
   Metadaten. Der Mitschnitt kann im Speicher aufgebaut werden. Gespeicherte private
   Mitschnitte nur verwenden, wenn sie vom Nutzer bereitgestellt wurden, niemals ins Repo
   kopieren. Der Helfer speichert selbst nichts und führt keine Aufrufe aus.
   Er unterstützt nur die direkt beobachtete Cookie-zu-Header-Übernahme; abweichende
   XSRF-Verfahren und gemischte Sitzungen stoppen mit Fehler. `lesend_bestätigt` bleibt
   ausdrücklich `false`, bis die echte Prüfung aus Schritt 5 erfolgt ist.
8. Erst nach erfolgreichem Lesen einen separaten Schreibplan erstellen. Ohne
   `--ausführen` bleibt ein künftiger Runner im Probelauf. Den Lese-Runner technisch
   auf erlaubte Leseaktionen begrenzen, keinen frei übergebbaren SOAP-Body ausführen.
   Ein optionaler Schreib-Runner muss die Freigabe am tatsächlichen Netzwerkaufruf
   prüfen. Der gelieferte Python-Helfer enthält überhaupt keinen Netzwerktransport.
9. Vor jedem autorisierten Schreiben frisches Objekt samt Versions-/Änderungsstand
   lesen, ID, Datum, Betrag und Mandant gegen den Auftrag prüfen. Vollständige aktuelle
   Schreibform aus dem passenden Dialog übernehmen, nicht das Leseobjekt blind senden.
   Nach jeder Änderung erneut lesen und exakt vergleichen. Bei Timeout zuerst Zustand
   lesen, nicht blind erneut schreiben. Unklare Dialoge über den Klickweg behandeln.

### Historische SOAP-Hülle, kein fertiger Aufruf

`scripts/schnittstelle.py` bietet `hülle(protokoll_xml)` zum XML-sicheren Verpacken.
XML-Namensräume und Struktur sind Beispiele, vor Einsatz neu beobachten:

```xml
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:gen="http://generated.central.rewesoa.datev.de">
  <soapenv:Header/>
  <soapenv:Body>
    <gen:call><request><![CDATA[<request>BEOBACHTETES_PROTOKOLL</request>]]></request></gen:call>
  </soapenv:Body>
</soapenv:Envelope>
```

Der Helfer verwendet XML-Escaping statt CDATA, um Text sicher einzubetten. Er behauptet
keine Kompatibilität mit einer bestimmten aktuellen Client-Version. Alle fallbezogenen
IDs aus geprüften Eingaben maschinell übernehmen, niemals manuell vervollständigen.

## Übergabe der Exporte

Exportdatum und Zeitraum dokumentieren und aktuelle Verknüpfungen vollständig
übernehmen, auch bei Bons ohne Rechnungsnummer. Für `monatsabschluss` einen neuen
Vollständigkeitsnachweis erstellen: Der Bericht hält dessen `nachweis.stand` und
seinen eigenen UTC-Zeitstempel `erstellt` fest. Dateien mit `.veraltet.csv` oder
`.veraltet.json` gehören zu früheren Läufen und sind keine aktuelle Arbeitsgrundlage.

## Grenzen

Keine Anmeldedaten beschaffen, keine Zugriffskontrollen umgehen, keine Daten fremder
Mandanten. Moderate Einzelaufrufe und Pagination statt Dauerpolling. Bei Ablauf der
Sitzung stoppen und Nutzer anmelden lassen. Keine alten Sitzungswerte wiederverwenden.
Download-URLs nicht als Navigation öffnen; in den Quellen verlor Playwright dadurch
seine Verbindung. Ebenso keine blinden Download-Waits. Nur einen beobachteten Exportweg
im bestehenden Frame verwenden oder den Nutzer den Export manuell herunterladen lassen.

Zusätzliche Dienstschlüssel, falls überhaupt benötigt, legt der Nutzer ausschließlich
in Umgebungsvariablen oder seinem Secret-Speicher an. Dieses Modul benötigt keine.
Keine rechtliche Aussage zur Zulässigkeit eines konkreten Integrationsvorhabens.

## Fundstellen

Arbeitswissen, Stand 29.12.2026: `DATEV-INTERNE-API.md`, `datev-api`,
`datev-kontoumsatz-lauf`, Abschnitte zu Sitzung, Versionskopplung, Export und Read-back.
Keine festen Versionsstände, Mandantenwerte oder GUIDs aus diesen Quellen übernommen.
Aktuelle Oberfläche und Nutzungsbedingungen vor dem jeweiligen Einsatz prüfen.
