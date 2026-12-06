"""Captures the API's real answer for the terms-from-the-wall test: python capture.py <edge> <test dir> <database url>.
Needs a running instance over that database. Plays a save dealt from SEED that waits out the day-13 night, where Wat
arrives and his renewal is promised with nobody at the counter, so his terms are asked from the wall; writes the state as the
bare response body. Run again to refresh the fixture after the contract or the content changes."""
import json, os, sys, urllib.request, urllib.error

import psycopg

EDGE, OUT, DATABASE = sys.argv[1], sys.argv[2], sys.argv[3]
SEED = 2  # the day this route reaches belongs to this seed
HOST = EDGE.split('://', 1)[1]
cookie = None  # the session cookie is Secure, so a plain-http client holds it by hand


def call(method, path, body=None):
    global cookie
    headers = {'content-type': 'application/json', 'origin': f'https://{HOST}'}
    if cookie is not None:
        headers['cookie'] = cookie
    req = urllib.request.Request(EDGE + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=headers)
    try:
        r = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        r = e
    if r.headers.get('set-cookie'):
        cookie = r.headers['set-cookie'].split(';')[0]
    raw = r.read()
    return r.status, (json.loads(raw) if raw else None)


ROUTE = [
    ('serve', {'visit': 'bryony_gran_tired', 'condition': 'bryony_sleepless', 'remedy': 'sleep_tea'}), ('next', {}), ('wait', {'hours': 1}),
    ('serve', {'visit': 'ivy_hands_chilblains', 'condition': 'chilblains', 'remedy': 'comfrey'}), ('wait', {'hours': 2}), ('end_slot', {}),
    ('make', {'recipe': 'sleep_tea'}), ('source', {'sourcing': 'herb_bed'}), ('end_slot', {}), ('next', {}),
    ('set_aside', {'visit': 'bryony_gran_tired'}), ('end_slot', {}), ('next', {}), ('trade', {'visit': 'josiah_cart'}),
    ('end_slot', {}), ('end_slot', {}), ('end_slot', {}), ('wait_for', {'target': 'chalk'}), ('end_slot', {}),
    ('source', {'sourcing': 'herb_bed'}), ('end_slot', {}), ('end_slot', {}), ('next', {}), ('next', {}), ('end_slot', {}),
    ('end_slot', {}), ('end_slot', {}), ('next', {}), ('wait', {'hours': 2}),
    ('serve', {'visit': 'ivy_stomach_bad', 'condition': 'indigestion', 'remedy': 'peppermint'}), ('end_slot', {}), ('next', {}),
    ('wait_for', {'target': 'chalk'}), ('end_slot', {}), ('end_slot', {}), ('wait', {'hours': 5}),
    ('serve', {'visit': 'wat_kit_renewal', 'condition': 'keeping_slack', 'remedy': 'renew'}),
]

for old in call('GET', '/api/saves')[1]['saves']:  # an account holds only a few saves
    call('DELETE', f"/api/saves/{old['save_id']}")
status, made = call('POST', '/api/saves')
assert status in (200, 201), status
save_id = made['save_id']
with psycopg.connect(DATABASE, autocommit=True) as db:  # the API deals a random seed and has no field to name one
    assert db.execute('UPDATE saves SET seed = %s WHERE id = %s AND commands = 0', (SEED, save_id)).rowcount == 1
for n, (kind, payload) in enumerate(ROUTE):
    status, _ = call('POST', f'/api/saves/{save_id}/commands', {'after': n, 'kind': kind, 'payload': payload})
    assert status == 200, (kind, status)
state = call('GET', f'/api/saves/{save_id}/state')[1]
assert state['counter'] is None and any(e['terms'] for e in state['ledger']), 'Wat\'s terms are asked from the wall'
os.makedirs(f'{OUT}/terms/fixtures', exist_ok=True)
json.dump(state, open(f'{OUT}/terms/fixtures/wat_terms_wall.json', 'w'), indent=1)
print('terms/fixtures/wat_terms_wall')
