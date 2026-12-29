"""Alle Beträge, Namen und IDs dieser Tests sind erfunden."""
import csv
import importlib.util
import io
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('abgleich_test', ROOT / 'skills/datev-zuordnung/scripts/abgleich.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def daten():
    u = dict(id='u1', datum='2026-04-12', betrag='-42,17', währung='EUR', partner='Wolkenwerk',
             verwendungszweck='Rechnung TEST-17', beleg_id='', geprüft='nein')
    b = dict(id='b1', datum='2026-04-10', betrag='42.17', währung='EUR', partner='Wolkenwerk',
             rechnungsnummer='TEST-17', richtung='ausgang', umsatz_id='', bezahlt='nein',
             verbucht='nein', inhalt_geprüft='ja')
    return u, b


def test_exakter_treffer(daten):
    u, b = daten
    assert m.abgleichen([u], [b], {})['sichere_buchungen'][0]['status'] == 'ZUORDNEN'


def test_nicht_abgleichbare_belege_sperren_nur_ihre_fälle(daten):
    from datetime import date
    spec = importlib.util.spec_from_file_location('abschluss_p2', ROOT / 'skills/monatsabschluss/scripts/abschluss.py')
    abschluss = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(abschluss)
    u, b = daten
    belege = [b, dict(b, id='bon', rechnungsnummer=''), dict(b, id='gutschrift', betrag='-42.17')]
    result = m.abgleichen([u], belege, {})
    assert [(z['umsatz_id'], z['status']) for z in result['sichere_buchungen']] == [('u1', 'ZUORDNEN')]
    assert not result['unsichere_faelle']
    assert {(z['beleg_id'], z['status']) for z in result['fehler']} == {
        ('bon', 'NICHT_ABGLEICHBAR'), ('gutschrift', 'NICHT_ABGLEICHBAR')}
    u.update(beleg_id='b1', geprüft='ja')
    b.update(umsatz_id='u1', bezahlt='ja', verbucht='ja')
    nachweis = dict(monat='2026-04', von='2026-04-01', bis='2026-04-30', stand='2026-05-04',
                    bank_anzahl=1, beleg_anzahl=3, alle_konten=True, belegexport_vollständig=True,
                    quellen_geprüft=True, summe_eingang='0', summe_ausgang='42.17',
                    auszugsquelle='Erfundener unabhängiger Auszug, Seite 1')
    result = abschluss.abschließen('2026-04', [u], belege, {}, nachweis, date(2026, 5, 5))
    assert result['zähler']['erledigt'] == 1
    assert result['zähler']['nicht_abgleichbar'] == 2
    assert result['status'] == 'GESPERRT'
    assert not any('Vollständigkeitszahl' in grund for grund in result['sperren'])
    for fremdmonat in ('2026-03-10', '2026-05-10'):
        fremde_belege = [b] + [dict(z, datum=fremdmonat) for z in belege[1:]]
        fremd = abschluss.abschließen('2026-04', [u], fremde_belege, {}, nachweis, date(2026, 5, 5))
        assert fremd['status'] == 'BEREIT_ZUR_ÜBERGABE'
        assert fremd['zähler']['nicht_abgleichbar'] == 0
    for änderung in (dict(id='b1'), dict(datum='ungültig'), dict(betrag='ungültig'), dict(währung='')):
        kaputt = [b, dict(belege[1], **änderung)]
        assert not m.abgleichen([u], kaputt, {})['sichere_buchungen']
        with pytest.raises(ValueError, match='Ungültige Exportzeilen'):
            abschluss.abschließen('2026-04', [u], kaputt, {}, nachweis, date(2026, 5, 5))


@pytest.mark.parametrize('feld,wert', [('betrag', '-42.18'), ('datum', '2026-04-14'),
    ('verwendungszweck', 'Rechnung TEST-170'), ('partner', 'Anderer Betrieb'),
    ('währung', 'USD'), ('betrag', '42.17')])
def test_jede_regel_verletzt(daten, feld, wert):
    u, b = daten
    u[feld] = wert
    ergebnis = m.abgleichen([u], [b], {})
    assert not ergebnis['sichere_buchungen']
    assert ergebnis['unsichere_faelle']


@pytest.mark.parametrize('tag', ['2026-04-07', '2026-04-13'])
def test_datumsgrenzen(daten, tag):
    u, b = daten
    u['datum'] = tag
    assert m.abgleichen([u], [b], {})['sichere_buchungen']


@pytest.mark.parametrize('wert', ['NaN', 'Infinity', '1e2', '42.171', '1.000,00', '0'])
def test_ungültiger_betrag(daten, wert):
    u, b = daten
    u['betrag'] = wert
    assert m.abgleichen([u], [b], {})['fehler']


def test_keine_mehrfachverwendung(daten):
    u, b = daten
    result = m.abgleichen([u, dict(u, id='u2')], [b], {})
    assert len(result['unsichere_faelle']) == 2
    assert not result['sichere_buchungen']
    result = m.abgleichen([u], [b, dict(b, id='b2')], {})
    assert result['unsichere_faelle']


def test_doppelte_ids_sperren(daten):
    u, b = daten
    assert len(m.abgleichen([u, u], [b], {})['fehler']) == 2
    assert not m.abgleichen([u], [b, b], {})['sichere_buchungen']


@pytest.mark.parametrize('änderung', [dict(umsatz_id='anderer'), dict(bezahlt='ja'), dict(verbucht='ja')])
def test_belegstatus_sperrt(daten, änderung):
    u, b = daten
    b.update(änderung)
    assert not m.abgleichen([u], [b], {})['sichere_buchungen']


def test_bestehende_zuordnung_und_wiederholung(daten):
    u, b = daten
    u['beleg_id'], b['umsatz_id'], b['bezahlt'] = 'b1', 'u1', 'ja'
    result = m.abgleichen([u], [b], {})
    assert result['sichere_buchungen'][0]['status'] == 'BEREITS_ZUGEORDNET'
    assert m.abgleichen([u], [b], {}) == result
    u['beleg_id'] = 'falsch'
    assert not m.abgleichen([u], [b], {})['sichere_buchungen']


def test_bestehende_zuordnung_ohne_vorschlagsregeln(daten, tmp_path):
    u, b = daten
    u.update(beleg_id='b1', geprüft='ja', verwendungszweck='Lastschrift', partner='Wolkenwerk GmbH')
    b.update(umsatz_id='u1', datum='2026-03-20', bezahlt='ja', verbucht='ja', rechnungsnummer='')
    ergebnis = m.abgleichen([u], [b], {})
    assert ergebnis['sichere_buchungen'][0]['status'] == 'BEREITS_ZUGEORDNET'
    assert not ergebnis['unsichere_faelle'] and not ergebnis['fehler']
    m.schreiben(ergebnis, tmp_path)
    assert m.csv_lesen(tmp_path / 'fehler.csv', m.AUSGABE) == []
    for änderung in (dict(betrag='43.17'), dict(währung='USD'), dict(richtung='eingang'),
                     dict(umsatz_id=''), dict(umsatz_id='u2')):
        assert not m.abgleichen([u], [dict(b, **änderung)], {})['sichere_buchungen']
    assert not m.abgleichen([u, dict(u, id='u2')], [b], {})['sichere_buchungen']
    assert not m.abgleichen([u], [b, dict(b, id='b2')], {})['sichere_buchungen']
    assert not m.abgleichen([dict(u, beleg_id='')], [dict(b, umsatz_id='')], {})['sichere_buchungen']


def test_listen_nach_bestem_hinweis(daten):
    u, b = daten
    u['betrag'] = '-43.17'
    schlechter = dict(b, id='b2', datum='2026-03-20')
    ergebnis = m.abgleichen([u], [schlechter, b], {})
    assert ergebnis['unsichere_faelle'][0]['umsatz_id'] == 'u1'
    assert not ergebnis['sichere_buchungen'] and not ergebnis['fehler']
    ergebnis = m.abgleichen([u], [schlechter], {})
    assert not ergebnis['sichere_buchungen'] and not ergebnis['unsichere_faelle']
    assert ergebnis['fehler'][0]['status'] == 'FEHLER'
    assert ergebnis['fehler'][0]['umsatz_id'] == 'u1'
    ergebnis = m.abgleichen([u], [], {})
    assert ergebnis['fehler'][0]['status'] == 'KEIN_TREFFER'


@pytest.mark.parametrize('art', ['bankgebühr', 'zahlungsdienst-auszahlung', 'steuerzahlung'])
def test_sonderfall_nur_mit_profilregel(daten, art):
    u, _ = daten
    regel = dict(art=art, partner=u['partner'], verwendungszweck=u['verwendungszweck'],
                 währung='EUR', richtung='ausgang', nachweis='Erfundener Auszug geprüft')
    profil = {'module': {'datev-zuordnung': {'sonderfälle': [regel]}}}
    assert m.abgleichen([u], [], profil)['sichere_buchungen'][0]['status'] == 'SONDERFALL'
    assert not m.abgleichen([u], [], {})['sichere_buchungen']
    u['verwendungszweck'] += ' anderer Vorgang'
    assert not m.abgleichen([u], [], profil)['sichere_buchungen']


def csv_text(zeilen, felder):
    datei = io.StringIO()
    writer = csv.DictWriter(datei, fieldnames=felder, delimiter=';')
    writer.writeheader()
    writer.writerows(zeilen)
    return datei.getvalue()


def test_cli_drei_listen_und_wiederholung(daten, tmp_path, monkeypatch, capsys):
    u, b = daten
    bank = [u, dict(u, id='u2', betrag='-43.17'),
            dict(u, id='u3', partner='Fremdwerk', verwendungszweck='Unbekannt')]
    bankpfad, belegpfad, profilpfad = [tmp_path / name for name in ('bank.csv', 'belege.csv', 'profil.yaml')]
    bankpfad.write_text(csv_text(bank, m.BANK), encoding='utf-8')
    belegpfad.write_text(csv_text([b], m.BELEG), encoding='utf-8')
    from scripts.profil import lade_musterfirma
    profilpfad.write_text(yaml.safe_dump(lade_musterfirma(), allow_unicode=True), encoding='utf-8')
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    args = ['--profil', str(profilpfad), '--umsätze', str(bankpfad), '--belege', str(belegpfad)]
    assert m.main(args) == 0
    ausgaben = sorted((tmp_path / 'daten/datev').glob('*.csv'))
    assert len(ausgaben) == 3
    vorher = [p.read_bytes() for p in ausgaben]
    assert all(len(list(csv.DictReader(p.open(), delimiter=';'))) == 1 for p in ausgaben)
    assert m.main(args) == 0
    assert vorher == [p.read_bytes() for p in ausgaben]
    assert vorher == [p.with_suffix('.veraltet.csv').read_bytes() for p in ausgaben]
    assert 'Fortschritt 3/3' in capsys.readouterr().err


def test_fehlende_eingabe_schreibt_nichts(tmp_path, monkeypatch):
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'aus'))
    assert m.main(['--profil', str(tmp_path / 'fehlt'), '--umsätze', 'fehlt', '--belege', 'fehlt']) == 1
    assert not (tmp_path / 'aus').exists()


def test_kaputter_csv_kopf(tmp_path):
    pfad = tmp_path / 'kaputt.txt'
    pfad.write_text('id;id\nx;y\n')
    with pytest.raises(ValueError):
        m.csv_lesen(pfad, m.BANK)


def test_ungültiger_beleg_blockiert_sichere_treffer(daten):
    u, b = daten
    result = m.abgleichen([u], [b, dict(b, id='b2', datum='unbekannt')], {})
    assert result['fehler'] and result['unsichere_faelle']
    assert not result['sichere_buchungen']


def test_falsche_vorhandene_zuordnung(daten):
    u, b = daten
    u.update(beleg_id='b1', betrag='-43.17')
    assert m.abgleichen([u], [b], {})['fehler'][0]['status'] == 'FEHLER'


def test_sonderfall_mehrdeutig_und_richtung(daten):
    u, _ = daten
    regel = dict(art='bankgebühr', partner=u['partner'], verwendungszweck=u['verwendungszweck'],
                 währung='EUR', richtung='eingang', nachweis='Erfundener Nachweis')
    profil = {'module': {'datev-zuordnung': {'sonderfälle': [regel]}}}
    assert not m.abgleichen([u], [], profil)['sichere_buchungen']
    regel['richtung'] = 'ausgang'
    profil['module']['datev-zuordnung']['sonderfälle'].append(dict(regel))
    assert m.abgleichen([u], [], profil)['unsichere_faelle']


@pytest.mark.parametrize('seite', ['bank', 'beleg'])
def test_einseitige_verknüpfung_nicht_nochmal_zuordnen(daten, seite):
    u, b = daten
    if seite == 'bank':
        u['beleg_id'] = 'b1'
    else:
        b['umsatz_id'] = 'u1'
    ergebnis = m.abgleichen([u], [b], {})
    assert ergebnis['unsichere_faelle']
    assert not ergebnis['sichere_buchungen']


@pytest.mark.parametrize('art,muster,zwecke,richtung', [
    ('steuerzahlung', r'^USt [0-9]{2}/[0-9]{4}$', ['USt 04/2026', 'USt 05/2026'], 'ausgang'),
    ('zahlungsdienst-auszahlung', r'^Auszahlung ID-[A-Z0-9]+$',
     ['Auszahlung ID-ABC12', 'Auszahlung ID-XYZ34'], 'eingang'),
])
def test_sonderfall_mit_wechselndem_verwendungszweck(daten, art, muster, zwecke, richtung):
    from scripts.profil import lade_musterfirma, prüfe
    u, _ = daten
    regel = dict(art=art, partner=u['partner'], verwendungszweck_muster=muster,
                 währung='EUR', richtung=richtung, nachweis='Erfundener Nachweis geprüft')
    profil = lade_musterfirma()
    profil['module']['datev-zuordnung']['sonderfälle'] = [regel]
    assert prüfe(profil) == ([], [])
    u['betrag'] = '42.17' if richtung == 'eingang' else '-42.17'
    for zweck in zwecke:
        u['verwendungszweck'] = zweck
        assert m.abgleichen([u], [], profil)['sichere_buchungen'][0]['status'] == 'SONDERFALL'
    for zweck in ['Zusatz ' + zwecke[0], zwecke[0] + ' Zusatz', 'Unbekannt']:
        assert not m.abgleichen([dict(u, verwendungszweck=zweck)], [], profil)['sichere_buchungen']
    for änderung in [dict(partner='Fremdwerk'), dict(währung='USD'),
                     dict(betrag='-42.17' if richtung == 'eingang' else '42.17')]:
        assert not m.abgleichen([dict(u, verwendungszweck=zwecke[0], **änderung)], [], profil)['sichere_buchungen']


@pytest.mark.parametrize('muster', ['USt', '^USt', 'USt$', '^[$'])
def test_ungültiges_sonderfallmuster_wird_abgelehnt(daten, muster):
    from scripts.profil import lade_musterfirma, prüfe
    u, _ = daten
    regel = dict(art='steuerzahlung', partner=u['partner'], verwendungszweck_muster=muster,
                 währung='EUR', richtung='ausgang', nachweis='Erfundener Nachweis')
    profil = lade_musterfirma()
    profil['module']['datev-zuordnung']['sonderfälle'] = [regel]
    assert prüfe(profil)[0]
    with pytest.raises(ValueError):
        m.abgleichen([u], [], profil)


def test_alte_listen_auch_bei_abbruch_sichern(tmp_path, monkeypatch):
    ordner = tmp_path / 'daten/datev'
    ordner.mkdir(parents=True)
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path / 'daten'))
    namen = ('sichere_buchungen', 'unsichere_faelle', 'fehler')
    for name in namen:
        (ordner / (name + '.csv')).write_text('Lauf April', encoding='utf-8')
        (ordner / (name + '.veraltet.csv')).write_text('Lauf März', encoding='utf-8')
    assert m.main(['--profil', str(tmp_path / 'fehlt'), '--umsätze', 'fehlt', '--belege', 'fehlt']) == 1
    for name in namen:
        assert not (ordner / (name + '.csv')).exists()
        assert (ordner / (name + '.veraltet.csv')).read_text() == 'Lauf März'
        assert (ordner / (name + '.1.veraltet.csv')).read_text() == 'Lauf April'


def test_muster_alternativen_bleiben_vollständig_verankert(daten):
    u, _ = daten
    regel = dict(art='steuerzahlung', partner=u['partner'], verwendungszweck_muster='^USt|ESt$',
                 währung='EUR', richtung='ausgang', nachweis='Erfundener Nachweis')
    profil = {'module': {'datev-zuordnung': {'sonderfälle': [regel]}}}
    for zweck in ('USt Zusatz', 'Zusatz ESt', 'USt\n'):
        assert not m.abgleichen([dict(u, verwendungszweck=zweck)], [], profil)['sichere_buchungen']
    profil['module']['datev-zuordnung']['sonderfälle'].append(dict(regel))
    assert m.abgleichen([dict(u, verwendungszweck='USt')], [], profil)['unsichere_faelle']


def test_profil_verlangt_genau_eine_zweckregel(daten):
    from scripts.profil import lade_musterfirma, prüfe
    u, _ = daten
    regel = dict(art='steuerzahlung', partner=u['partner'], währung='EUR',
                 richtung='ausgang', nachweis='Erfundener Nachweis')
    profil = lade_musterfirma()
    profil['module']['datev-zuordnung']['sonderfälle'] = [regel]
    assert prüfe(profil)[0]
    regel.update(verwendungszweck='USt', verwendungszweck_muster='^USt$')
    assert prüfe(profil)[0]


def test_ausgabeliste_als_eingabe_nicht_verschieben(tmp_path, monkeypatch):
    ordner = tmp_path / 'datev'
    ordner.mkdir()
    monkeypatch.setenv('STEUER_SKILLS_DATEN', str(tmp_path))
    eingabe = ordner / 'fehler.csv'
    eingabe.write_text('Eingabe erhalten', encoding='utf-8')
    assert m.main(['--profil', 'fehlt', '--umsätze', str(eingabe), '--belege', 'fehlt']) == 1
    assert eingabe.read_text() == 'Eingabe erhalten'
    assert not eingabe.with_suffix('.veraltet.csv').exists()
