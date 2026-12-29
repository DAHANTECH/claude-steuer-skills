/** Gmail-Eingang. Firmenkonfiguration ausschließlich aus Script Properties.
 * Erweiterter Dienst „Drive API“, Version v3, muss aktiviert sein.
 * BELEGEINGANG_JSON enthält den Profilabschnitt module.belegeingang.
 * DRIVE_WURZEL_ID enthält den gemeinsamen Elternordner.
 * AUSFÜHREN=ja erlaubt Schreibzugriffe; sonst nur Probelauf.
 */
function bereinigeName(name) {
  var sauber = String(name || '').replace(/[\\/\x00-\x1f:*?"<>|]/g, '-').replace(/^\.+/, '').trim();
  if (!sauber) throw new Error('Anhangname fehlt.');
  return sauber.slice(0, 180);
}

function istBelegAnhang(name, mime, muster) {
  return /\.(pdf|tif|tiff)$/i.test(name || '') &&
    ['application/pdf', 'image/tiff', 'application/octet-stream'].indexOf(mime) >= 0 &&
    !muster.some(function (m) { return name.toLowerCase().indexOf(m.toLowerCase()) >= 0; });
}

function ausgeschlossen(absender, betreff, cfg) {
  var match = String(absender).match(/<([^>]+)>/);
  var email = (match ? match[1] : String(absender)).trim().toLowerCase();
  var domain = email.split('@').pop();
  return cfg.ausgeschlossene_domains.some(function (d) {
    d = d.toLowerCase();
    return domain === d || domain.endsWith('.' + d);
  }) || cfg.ausgeschlossene_betreff_muster.some(function (m) {
    return String(betreff).toLowerCase().indexOf(m.toLowerCase()) >= 0;
  });
}

function suchbeginn(cfg, jetzt) {
  return new Date(jetzt - (cfg.suchzeitraum_tage + cfg.puffer_tage) * 86400000);
}

function suchanfrage(cfg, jetzt) {
  if (!cfg.label || /["\\\r\n]/.test(cfg.label)) throw new Error('Ungültiges Gmail-Label.');
  // Epoch-Sekunden vermeiden die Zeitzoneninterpretation von Gmail-Datumsangaben.
  return 'label:"' + cfg.label + '" has:attachment after:' +
    Math.floor(suchbeginn(cfg, jetzt).getTime() / 1000);
}

function konfiguration(props) {
  var cfg = JSON.parse(props.getProperty('BELEGEINGANG_JSON'));
  if (!cfg || !cfg.gmail || !cfg.eingang || !cfg.zeitplan) throw new Error('Profilabschnitt fehlt.');
  var g = cfg.gmail;
  if (!Number.isInteger(g.suchzeitraum_tage) || g.suchzeitraum_tage < 1 ||
      !Number.isInteger(g.puffer_tage) || g.puffer_tage < 0 ||
      !Number.isInteger(cfg.zeitplan.gmail_stunde_utc) ||
      cfg.zeitplan.gmail_stunde_utc < 0 || cfg.zeitplan.gmail_stunde_utc > 23) {
    throw new Error('Ungültiger Suchzeitraum oder Zeitplan.');
  }
  ['ausgeschlossene_domains', 'ausgeschlossene_betreff_muster', 'ausgeschlossene_anhang_muster'].forEach(function (k) {
    if (!Array.isArray(g[k]) || !g[k].every(function (x) { return typeof x === 'string' && x.length > 0; })) {
      throw new Error('Ausschlusslisten fehlen oder sind ungültig.');
    }
  });
  suchanfrage(g, Date.now());
  return cfg;
}

function zitat(wert) {
  return String(wert).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}

function merkeVerarbeitet(props, key) {
  // Einzelne Properties vermeiden die Größenbegrenzung eines JSON-Sammelwerts.
  props.setProperty('verarbeitet_' + key, String(Date.now()));
  var alle = props.getProperties();
  var keys = Object.keys(alle).filter(function (k) { return k.startsWith('verarbeitet_'); });
  keys.sort(function (a, b) { return Number(alle[a]) - Number(alle[b]); });
  keys.slice(0, Math.max(0, keys.length - 400)).forEach(function (k) { props.deleteProperty(k); });
}

function driveListe(query, mitPapierkorb) {
  var alle = [], token;
  do {
    var result = Drive.Files.list({q: query + (mitPapierkorb ? '' : ' and trashed = false'),
      fields: 'files(id,name),nextPageToken', pageSize: 1000,
      pageToken: token, supportsAllDrives: true, includeItemsFromAllDrives: true});
    alle = alle.concat(result.files || []);
    token = result.nextPageToken;
  } while (token);
  return alle;
}

function gmailZuDrive() {
  var props = PropertiesService.getScriptProperties();
  var cfg = konfiguration(props);
  var wurzel = props.getProperty('DRIVE_WURZEL_ID');
  if (!wurzel) throw new Error('DRIVE_WURZEL_ID fehlt.');
  var ausführen = props.getProperty('AUSFÜHREN') === 'ja';
  var lock = ausführen ? LockService.getScriptLock() : null;
  if (lock) lock.waitLock(30000);
  try {
    var ordner = driveListe("'" + zitat(wurzel) + "' in parents and name = '" +
      zitat(cfg.eingang) + "' and mimeType = 'application/vnd.google-apps.folder'");
    if (ordner.length !== 1) throw new Error('Eingangsordner fehlt oder ist nicht eindeutig.');
    var jetzt = Date.now(), ab = suchbeginn(cfg.gmail, jetzt).getTime();
    var query = suchanfrage(cfg.gmail, jetzt);
    var anzahl = 0;
    for (var start = 0; ; start += 100) {
      var threads = GmailApp.search(query, start, 100);
      threads.forEach(function (thread) {
        thread.getMessages().forEach(function (msg) {
          // Gmail liefert Threads: Datum und Ausschlüsse je Nachricht erneut prüfen.
          if (msg.getDate().getTime() < ab || msg.getDate().getTime() > jetzt ||
              ausgeschlossen(msg.getFrom(), msg.getSubject(), cfg.gmail)) return;
          msg.getAttachments({includeInlineImages: false, includeAttachments: true}).forEach(function (att, index) {
            if (!istBelegAnhang(att.getName(), att.getContentType(), cfg.gmail.ausgeschlossene_anhang_muster)) return;
            var bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,
              wurzel + ':' + msg.getId() + ':' + index);
            var key = bytes.map(function (b) { return ('0' + ((b + 256) % 256).toString(16)).slice(-2); }).join('');
            if (props.getProperty('verarbeitet_' + key)) return;
            // Auch bestehende Dateien im Papierkorb merken, bevor sie endgültig verschwinden.
            if (driveListe("appProperties has { key='belegeingang' and value='" + key + "' }", true).length) {
              if (ausführen) merkeVerarbeitet(props, key);
              return;
            }
            var name = bereinigeName(att.getName());
            if (ausführen) {
              Drive.Files.create({name: name, parents: [ordner[0].id],
                appProperties: {belegeingang: key},
                description: JSON.stringify({belegeingang: {
                  absender: msg.getFrom(), betreff: msg.getSubject()
                }})}, att.copyBlob(), {supportsAllDrives: true, fields: 'id'});
              merkeVerarbeitet(props, key);
            }
            anzahl++;
          });
        });
      });
      if (threads.length < 100) break;
    }
    console.log((ausführen ? 'Gesichert: ' : 'Probelauf: ') + anzahl + ' Anhänge.');
    return anzahl;
  } finally {
    if (lock) lock.releaseLock();
  }
}

function triggerEinrichten() {
  var props = PropertiesService.getScriptProperties();
  var cfg = konfiguration(props);
  if (props.getProperty('AUSFÜHREN') !== 'ja') throw new Error('AUSFÜHREN=ja fehlt.');
  if (ScriptApp.getProjectTriggers().some(function (t) {
    return t.getHandlerFunction() === 'gmailZuDrive';
  })) throw new Error('Trigger vorhanden; Zeitänderungen im Trigger-Menü vornehmen.');
  ScriptApp.newTrigger('gmailZuDrive').timeBased().everyDays(1)
    .atHour(cfg.zeitplan.gmail_stunde_utc).inTimezone('Etc/UTC').create();
}
