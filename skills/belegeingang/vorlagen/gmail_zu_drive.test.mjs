import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import test from 'node:test';
import assert from 'node:assert/strict';
// Feste Mailzeit eine Stunde in der Vergangenheit: echte Mails liegen nie in der Zukunft des Laufs.
const MAIL_ZEIT = Date.now() - 3600000;

const quelle = readFileSync(new URL('./gmail_zu_drive.gs', import.meta.url), 'utf8');
const cfg = {
  eingang: 'Eingang', zeitplan: {gmail_stunde_utc: 5},
  gmail: {label: 'Belege Eingang', suchzeitraum_tage: 30, puffer_tage: 7,
    ausgeschlossene_domains: ['werbung.example'],
    ausgeschlossene_betreff_muster: ['Newsletter'],
    ausgeschlossene_anhang_muster: ['Datenschutz', 'AGB']},
};
function laden(globals = {}) {
  const context = vm.createContext({...globals});
  vm.runInContext(quelle, context);
  return context;
}

test('Anhangfilter lässt PDF und TIFF durch, Inlinebilder und Bedingungen aus', () => {
  const c = laden();
  const muster = cfg.gmail.ausgeschlossene_anhang_muster;
  assert.equal(c.istBelegAnhang('Beleg.PDF', 'application/pdf', muster), true);
  assert.equal(c.istBelegAnhang('Beleg.tiff', 'image/tiff', muster), true);
  assert.equal(c.istBelegAnhang('logo.png', 'image/png', muster), false);
  assert.equal(c.istBelegAnhang('AGB.pdf', 'application/pdf', muster), false);
  assert.equal(c.istBelegAnhang('rechnung.pdf.exe', 'application/pdf', muster), false);
  assert.equal(c.istBelegAnhang('rechnung.pdf', 'text/html', muster), false);
});

test('Ausschluss prüft Domain statt beliebigen Teil der Mail-Adresse', () => {
  const c = laden();
  assert.equal(c.ausgeschlossen('Muster <post@sub.werbung.example>', 'Beleg', cfg.gmail), true);
  assert.equal(c.ausgeschlossen('post@nichtwerbung.example', 'Beleg', cfg.gmail), false);
  assert.equal(c.ausgeschlossen('werbung.example@lieferant.example', 'Beleg', cfg.gmail), false);
  assert.equal(c.ausgeschlossen('post@lieferant.example', 'NEWSLETTER', cfg.gmail), true);
});

test('Namensbereinigung bewahrt Umlaute und entfernt Pfadzeichen', () => {
  const c = laden();
  assert.equal(c.bereinigeName('../Büro: Süd\\Beleg.pdf'), '-Büro- Süd-Beleg.pdf');
  assert.throws(() => c.bereinigeName(''));
});

test('Suchzeitraum umfasst Puffer und schützt das Label vor Suchoperatoren', () => {
  const c = laden();
  const jetzt = Date.UTC(2026, 2, 10, 12);
  assert.equal(c.suchbeginn(cfg.gmail, jetzt).getTime(), jetzt - 37 * 86400000);
  assert.equal(c.suchanfrage(cfg.gmail, jetzt),
    'label:"Belege Eingang" has:attachment after:' + Math.floor((jetzt - 37 * 86400000) / 1000));
  assert.throws(() => c.suchanfrage({...cfg.gmail, label: 'x" OR in:anywhere'}, jetzt));
});

function umgebung(ausführen = false) {
  const zustand = {dateien: [], lesen: 0, schreiben: 0, sperren: 0, ausfallBei: 0};
  const anhänge = ['eins.pdf', 'zwei.pdf'].map(name => ({
    getName: () => name, getContentType: () => 'application/pdf', copyBlob: () => ({name}),
  }));
  const nachricht = {
    getId: () => 'erfundene-nachricht', getDate: () => new Date(MAIL_ZEIT),
    getFrom: () => 'post@lieferant.example', getSubject: () => 'Beleg',
    getAttachments: () => anhänge,
  };
  const properties = {'BELEGEINGANG_JSON': JSON.stringify(cfg),
    DRIVE_WURZEL_ID: 'erfundene-wurzel', 'AUSFÜHREN': ausführen ? 'ja' : 'nein'};
  const globals = {
    console: {log() {}},
    PropertiesService: {getScriptProperties: () => ({
      getProperty: k => properties[k], getProperties: () => ({...properties}),
      setProperty: (k, v) => {properties[k] = v;},
      deleteProperty: k => {delete properties[k];},
    })},
    LockService: {getScriptLock: () => ({waitLock() {zustand.sperren++;}, releaseLock() {zustand.sperren--;}})},
    Utilities: {DigestAlgorithm: {SHA_256: 'sha256'}, computeDigest: (_, text) =>
      [...createHash('sha256').update(text).digest()]},
    GmailApp: {search: () => [{getMessages: () => [nachricht]}]},
    Drive: {Files: {
      list({q}) {
        zustand.lesen++;
        if (q.includes('in parents')) return {files: [{id: 'erfundener-eingang'}]};
        const key = q.match(/value='([^']+)'/)[1];
        return {files: zustand.dateien.filter(f => f.appProperties.belegeingang === key)};
      },
      create(datei) {
        zustand.schreiben++;
        if (zustand.schreiben === zustand.ausfallBei) throw new Error('Erfundener Ausfall');
        zustand.dateien.push(datei);
        return {id: 'erfundene-datei'};
      },
    }},
  };
  return {c: laden(globals), zustand, nachricht, properties};
}

test('Probelauf erzeugt weder Dateien noch Sperren', () => {
  const {c, zustand} = umgebung();
  assert.equal(c.gmailZuDrive(), 2);
  assert.equal(zustand.schreiben, 0);
  assert.equal(zustand.sperren, 0);
});

test('Nach Verschieben und Umbenennen bleiben Anhänge als verarbeitet erkennbar', () => {
  const {c, zustand} = umgebung(true);
  assert.equal(c.gmailZuDrive(), 2);
  zustand.dateien.forEach(f => {f.name = 'umbenannt.pdf'; f.parents = ['Monatsablage'];});
  assert.equal(c.gmailZuDrive(), 0);
  assert.equal(zustand.schreiben, 2);
});

test('Abbruch beim zweiten Anhang wiederholt den ersten nicht', () => {
  const {c, zustand} = umgebung(true);
  zustand.ausfallBei = 2;
  assert.throws(() => c.gmailZuDrive(), /Ausfall/);
  assert.equal(zustand.sperren, 0);
  zustand.ausfallBei = 0;
  assert.equal(c.gmailZuDrive(), 1);
  assert.equal(zustand.dateien.length, 2);
});

test('Alte Nachrichten eines gefundenen Threads werden nicht übernommen', () => {
  const {c, zustand, nachricht} = umgebung(true);
  nachricht.getDate = () => new Date('2020-01-01');
  assert.equal(c.gmailZuDrive(), 0);
  assert.equal(zustand.schreiben, 0);
});

test('Ungültige Einstellungen brechen vor jedem Schreiben ab', () => {
  const {c, zustand, properties} = umgebung(true);
  properties.BELEGEINGANG_JSON = JSON.stringify({...cfg, gmail: {...cfg.gmail, puffer_tage: -1}});
  assert.throws(() => c.gmailZuDrive(), /Ungültig/);
  assert.equal(zustand.schreiben, 0);
});

test('Drive-Suche liest alle Seiten', () => {
  const tokens = [];
  const c = laden({Drive: {Files: {list(args) {
    tokens.push(args.pageToken);
    return args.pageToken ? {files: [{id: 'zwei'}]} : {files: [{id: 'eins'}], nextPageToken: 'weiter'};
  }}}});
  assert.equal(c.driveListe('name = \'Muster\'').length, 2);
  assert.deepEqual(tokens, [undefined, 'weiter']);
});

test('Gelöschte Anhänge bleiben gemerkt, begrenzt und im Probelauf unverändert', () => {
  const {c, zustand, properties} = umgebung(true);
  for (let i = 0; i < 400; i++) properties['verarbeitet_' + i] = String(i);
  assert.equal(c.gmailZuDrive(), 2);
  assert.equal(Object.keys(properties).filter(k => k.startsWith('verarbeitet_')).length, 400);
  zustand.dateien = []; // Auch endgültig gelöschte Dateien sind nicht mehr auffindbar.
  assert.equal(c.gmailZuDrive(), 0);
  assert.equal(zustand.schreiben, 2);
  properties['AUSFÜHREN'] = 'nein';
  const vorher = JSON.stringify(properties);
  assert.equal(c.gmailZuDrive(), 0);
  assert.equal(JSON.stringify(properties), vorher);
});
