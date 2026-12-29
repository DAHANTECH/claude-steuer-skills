#!/usr/bin/env python3
"""Offline-Auswertung eines HAR-Mitschnitts; keine Netzwerk- oder Schreiboperationen."""
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

DIENSTE = ('bokoump', 'document-service')


def xml(text):
    if re.search(r'<!\s*(DOCTYPE|ENTITY)', text, re.I):
        raise ValueError('DTD und Entities sind nicht erlaubt')
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError('Ungültiges XML') from exc


def werte(text):
    """Liest SOAP und darin escaped oder als CDATA enthaltenes Protokoll-XML."""
    wurzel = xml(text)
    bäume = [wurzel]
    for element in wurzel.iter():
        if element.text and element.text.lstrip().startswith('<'):
            bäume.append(xml(element.text))
    gefunden = {}
    for baum in bäume:
        for element in baum.iter():
            for name in ('clientversion', 'clientname'):
                if element.get(name):
                    gefunden.setdefault(name, set()).add(element.get(name))
            name = element.get('name')
            if name in ('beraterId', 'mandantId', 'zmdtId'):
                wert = element.get('val') or (element.text or '').strip()
                if wert:
                    gefunden.setdefault(name, set()).add(wert)
    if any(len(v) != 1 for v in gefunden.values()):
        raise ValueError('Mehrdeutige Sitzungswerte')
    return {k: next(iter(v)) for k, v in gefunden.items()}


def ermitteln(har):
    """Nur beobachtete Metadaten übernehmen; Token, Cookies und Payload nie zurückgeben."""
    ergebnisse = []
    for eintrag in har['log']['entries']:
        request = eintrag['request']
        url = urlsplit(request['url'])
        if not any(d in url.path for d in DIENSTE):
            continue
        if url.scheme != 'https' or url.username or url.password or not url.hostname:
            raise ValueError('Dienst-Ursprung muss HTTPS ohne Zugangsdaten sein')
        if not (url.hostname == 'datev.de' or url.hostname.endswith('.datev.de')):
            raise ValueError('Kein DATEV-Ursprung; Mitschnitt manuell prüfen')
        body = request.get('postData', {}).get('text', '')
        if (request.get('method') != 'POST' or not url.path.endswith('/services/Ajax')
                or not body.lstrip().startswith('<')):
            continue
        daten = werte(body)
        header = {h['name'].lower(): h['value'] for h in request.get('headers', [])}
        xsrf = [k for k in header if 'xsrf' in k or 'csrf' in k]
        if len(xsrf) != 1:
            raise ValueError('XSRF-Header fehlt oder ist mehrdeutig')
        # Gleichheit belegt die Übernahme, ein bloßer Cookie-Name genügt nicht.
        cookies = request.get('cookies', [])
        passend = [c['name'] for c in cookies if c.get('value') == header[xsrf[0]]
                   and header[xsrf[0]]]
        if len(passend) != 1:
            raise ValueError('XSRF-Cookie-Übernahme nicht eindeutig beobachtet')
        ergebnisse.append(dict(ursprung=f'{url.scheme}://{url.netloc}', endpunkt=url.path,
                                xsrf_header=xsrf[0], xsrf_cookie=passend[0], **daten))
    if not ergebnisse:
        raise ValueError('Keine passenden Dienste im Mitschnitt')
    gemeinsam = {}
    for key in ('ursprung', 'clientversion', 'clientname', 'beraterId', 'mandantId', 'zmdtId',
                'xsrf_header', 'xsrf_cookie'):
        auswahl = {e[key] for e in ergebnisse if key in e}
        if len(auswahl) != 1:
            raise ValueError(f'{key} fehlt oder wechselt; Mitschnitt einer Sitzung erforderlich')
        gemeinsam[key] = auswahl.pop()
    gemeinsam['endpunkte'] = sorted({e['endpunkt'] for e in ergebnisse})
    gemeinsam['lesend_bestätigt'] = False
    return gemeinsam


def hülle(protokoll_xml):
    """Illustrative SOAP-Hülle, kein ausführbarer oder freigegebener Schreibaufruf."""
    xml(protokoll_xml)
    ns = 'http://schemas.xmlsoap.org/soap/envelope/'
    envelope = ET.Element(f'{{{ns}}}Envelope')
    ET.SubElement(envelope, f'{{{ns}}}Header')
    body = ET.SubElement(envelope, f'{{{ns}}}Body')
    call = ET.SubElement(body, '{http://generated.central.rewesoa.datev.de}call')
    ET.SubElement(call, 'request').text = protokoll_xml
    return ET.tostring(envelope, encoding='unicode')
