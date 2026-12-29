"""Ausschließlich erfundene Mitschnitte, kein Browserzugriff."""
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

spec = importlib.util.spec_from_file_location('schnittstelle_test', Path(__file__).parents[1] / 'scripts/schnittstelle.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def har():
    protokoll = '<request clientversion="test-version" clientname="test-client"><long name="beraterId" val="11"/><long name="mandantId" val="22"/><long name="zmdtId" val="33"/></request>'
    return {'log': {'entries': [{'request': {
        'url': 'https://test.apps.datev.de/api/bokoump-test/services/Ajax?privat=verwerfen',
        'method': 'POST',
        'headers': [{'name': 'X-XSRF-Token', 'value': 'ERFUNDENER-TEST-TOKEN'},
                    {'name': 'Authorization', 'value': 'VERWERFEN'}],
        'cookies': [{'name': 'XSRF-TOKEN', 'value': 'ERFUNDENER-TEST-TOKEN'}],
        'postData': {'text': m.hülle(protokoll)}}}]}}


def test_ermitteln_ohne_geheimnisse(har):
    result = m.ermitteln(har)
    assert result['beraterId'] == '11'
    assert result['clientversion'] == 'test-version'
    assert result['endpunkte'] == ['/api/bokoump-test/services/Ajax']
    assert result['lesend_bestätigt'] is False
    assert all(x not in json.dumps(result) for x in ('ERFUNDENER-TEST-TOKEN', 'VERWERFEN', 'privat='))
    assert result == m.ermitteln(har)


def test_gemischter_mitschnitt_und_ungültiges_xml(har):
    erwartet = m.ermitteln(har)
    url = 'https://test.apps.datev.de/api/document-service-legacy/v1/services/'
    har['log']['entries'][:0] = [
        {'request': {'url': url + 'Ajax', 'method': 'GET'}},
        {'request': {'url': url + 'Bin', 'method': 'POST',
                     'postData': {'text': 'export=belege', 'mimeType': 'application/x-www-form-urlencoded'}}},
        {'request': {'url': url + 'Ajax', 'method': 'POST', 'postData': {'text': ''}}},
    ]
    assert m.ermitteln(har) == erwartet
    har['log']['entries'][-1]['request']['postData']['text'] = '<kaputt>'
    with pytest.raises(ValueError, match='Ungültiges XML'):
        m.ermitteln(har)


@pytest.mark.parametrize('feld', ['headers', 'cookies'])
def test_xsrf_nicht_raten(har, feld):
    har['log']['entries'][0]['request'][feld] = []
    with pytest.raises(ValueError):
        m.ermitteln(har)


def test_mehrere_sitzungen_verboten(har):
    kopie = json.loads(json.dumps(har['log']['entries'][0]))
    kopie['request']['postData']['text'] = kopie['request']['postData']['text'].replace('val="22"', 'val="23"')
    har['log']['entries'].append(kopie)
    with pytest.raises(ValueError):
        m.ermitteln(har)


@pytest.mark.parametrize('url', ['http://test.apps.datev.de/api/bokoump',
    'https://datev.de.example.org/api/bokoump', 'https://user:pass@test.example.org/api/bokoump'])
def test_unsicherer_ursprung(har, url):
    har['log']['entries'][0]['request']['url'] = url
    with pytest.raises(ValueError):
        m.ermitteln(har)


def test_hülle_escaped_und_cdata():
    innen = '<request clientversion="test"><string>A &amp; B</string></request>'
    assert ET.fromstring(m.hülle(innen)).find('.//request').text == innen
    assert m.werte('<soap><request><![CDATA[' + innen + ']]></request></soap>')['clientversion'] == 'test'
    with pytest.raises(ValueError):
        m.hülle('<!DOCTYPE x [<!ENTITY a "x">]><x>&a;</x>')
