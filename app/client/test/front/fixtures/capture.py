"""Captures the API's real answers for the front tests: python capture.py <edge> <test dir> <database url>. Needs a
running instance over that database, empty: the save ids and the rate limits' counts start from nothing. Each save is
set to SEED as it is made, so a recapture of unchanged code writes the same bytes but for its timestamps and transfer
codes. Run again to refresh the fixtures."""
import json, sys, urllib.request, urllib.error

import psycopg

EDGE, OUT, DATABASE = sys.argv[1], sys.argv[2], sys.argv[3]
SEED = 7
HOST = EDGE.split('://', 1)[1]


class Browser:
    def __init__(self):
        self.cookie = None  # the session cookie is Secure, so a plain-http client holds it by hand

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        headers = {'content-type': 'application/json', 'origin': f'https://{HOST}'}
        if self.cookie is not None:
            headers['cookie'] = self.cookie
        req = urllib.request.Request(EDGE + path, data=data, method=method, headers=headers)
        try:
            r = urllib.request.urlopen(req)
        except urllib.error.HTTPError as e:
            r = e
        if r.headers.get('set-cookie'):
            self.cookie = r.headers['set-cookie'].split(';')[0]
        raw = r.read()
        return r.status, (json.loads(raw) if raw else None)


def new_save(b):
    status, made = b.call('POST', '/api/saves')
    assert status in (200, 201), status
    with psycopg.connect(DATABASE, autocommit=True) as db:  # the API deals a random seed and has no field to name one
        assert db.execute('UPDATE saves SET seed = %s WHERE id = %s AND commands = 0', (SEED, made['save_id'])).rowcount == 1
    return status, made


def save(name, status, body):
    json.dump({'status': status, 'body': body}, open(f'{OUT}/front/fixtures/{name}.json', 'w'), indent=1, sort_keys=True)
    print(name, status)


FIRST = ('serve', {'visit': 'bryony_gran_tired', 'condition': 'gran_low', 'remedy': 'cordial'})  # her visit holds the day: the answer that leaves nothing promised


def play(b, save_id, kinds):
    after = 0
    for kind in kinds:
        kind, payload = (kind, {}) if isinstance(kind, str) else kind
        status, _ = b.call('POST', f'/api/saves/{save_id}/commands', {'after': after, 'kind': kind, 'payload': payload})
        assert status == 200, (kind, status)
        after += 1


def day_two(b):
    status, made = new_save(b)
    play(b, made['save_id'], [FIRST, 'end_slot', 'end_slot', 'end_slot'])
    return made


a, there = Browser(), Browser()
save('saves_empty', *a.call('GET', '/api/saves'))
save('me_none', *a.call('GET', '/api/me'))
first = new_save(a)
save('save_made', *first)
play(a, first[1]['save_id'], [FIRST])
day_two(a)
new_save(a)
save('saves_three', *a.call('GET', '/api/saves'))
save('me_account', *a.call('GET', '/api/me'))
save('transfer_code', *a.call('POST', '/api/transfer-code'))
code = a.call('POST', '/api/transfer-code')[1]['code']

b = Browser()
new_save(b)
save('join_preview', *b.call('POST', '/api/join-preview', {'code': code}))
save('join_preview_same', *a.call('POST', '/api/join-preview', {'code': code}))
save('join_bad_code', *b.call('POST', '/api/join-preview', {'code': 'AAAA-AAAA'}))

# Over the cap: this browser holds four saves, the code's account three.
c = Browser()
for _ in range(4):
    new_save(c)
save('join_over_cap', *c.call('POST', '/api/join-preview', {'code': code}))
save('join_refused', *c.call('POST', '/api/join', {'code': code}))

d = Browser()
new_save(d)
save('join_done', *d.call('POST', '/api/join', {'code': code}))
save('join_used', *d.call('POST', '/api/join', {'code': code}))
for _ in range(12):
    status, body = d.call('POST', '/api/join-preview', {'code': 'BBBB-BBBB'})
    if status == 429:
        save('join_limited', status, body)
        break
last = a.call('GET', '/api/saves')[1]['saves'][-1]['save_id']
save('delete_done', *a.call('DELETE', f'/api/saves/{last}'))
save('delete_gone', *a.call('DELETE', f'/api/saves/{last}'))
for _ in range(11):
    status, body = a.call('POST', '/api/transfer-code')
    if status == 429:
        save('code_limited', status, body)
        break
