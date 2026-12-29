"""Reiner Nachtragsplan aus durch Dokumentprüfung bestätigten Werten."""
FELDER = ('betrag', 'währung', 'datum', 'rechnungsnummer', 'partner')


def plane(ist, belegt):
    """Belegt: je Feld {wert, quelle}; Quelle bezeichnet die geprüfte Dokumentstelle."""
    änderungen, offen = {}, []
    for feld in FELDER:
        alt = ist.get(feld)
        quelle = belegt.get(feld, {})
        wert = quelle.get('wert')
        if wert is None or not str(wert).strip() or not quelle.get('quelle', '').strip():
            offen.append(f'{feld}: Dokumentnachweis fehlt')
        elif alt is not None and str(alt).strip():
            if str(alt) != str(wert):
                offen.append(f'{feld}: vorhandener Wert widerspricht Dokument')
        else:
            änderungen[feld] = dict(wert=wert, quelle=quelle['quelle'])
    # Ein Widerspruch blockiert den ganzen Beleg. Kein Teilnachtrag als stiller Erfolg.
    return {'änderungen': {} if offen else änderungen, 'offen': offen,
            'status': 'PRÜFEN' if offen else ('NACHTRAGEN' if änderungen else 'UNVERÄNDERT')}


def bestätige(vorher, nachher, plan):
    if plan['offen']:
        return False
    soll = dict(vorher)
    soll.update({k: v['wert'] for k, v in plan['änderungen'].items()})
    return all(nachher.get(k) == v for k, v in soll.items())
