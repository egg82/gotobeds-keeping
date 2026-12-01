"""Captures the API's real answers for the front tests: python capture.py <edge> <outdir>. Needs a running instance with
an empty database (the edge sets the Origin a write needs). Run again to refresh the fixtures."""
import json, sys, urllib.request, urllib.error

EDGE, OUT = sys.argv[1], sys.argv[2]


class Browser:
    def __init__(self):
        self.cookie = None  # the session cookie is Secure, so a plain-http client holds it by hand

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        headers = {'content-type': 'application/json'}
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


def save(name, status, body):
    json.dump({'status': status, 'body': body}, open(f'{OUT}/{name}.json', 'w'), indent=1, sort_keys=True)
    print(name, status)


def play(b, save_id, kinds):
    after = 0
    for kind in kinds:
        status, _ = b.call('POST', f'/api/saves/{save_id}/commands', {'after': after, 'kind': kind, 'payload': {}})
        assert status == 200, (kind, status)
        after += 1


def day_two(b):
    status, made = b.call('POST', '/api/saves')
    play(b, made['save_id'], ['next', 'end_slot', 'end_slot', 'end_slot'])
    return made


a, there = Browser(), Browser()
save('saves_empty', *a.call('GET', '/api/saves'))
save('me_none', *a.call('GET', '/api/me'))
first = a.call('POST', '/api/saves')
save('save_made', *first)
play(a, first[1]['save_id'], ['next'])
day_two(a)
a.call('POST', '/api/saves')
save('saves_three', *a.call('GET', '/api/saves'))
save('me_account', *a.call('GET', '/api/me'))
save('transfer_code', *a.call('POST', '/api/transfer-code'))
code = a.call('POST', '/api/transfer-code')[1]['code']

b = Browser()
b.call('POST', '/api/saves')
save('join_preview', *b.call('POST', '/api/join-preview', {'code': code}))
save('join_preview_same', *a.call('POST', '/api/join-preview', {'code': code}))
save('join_bad_code', *b.call('POST', '/api/join-preview', {'code': 'AAAA-AAAA'}))

# Over the cap: this browser holds four saves, the code's account three.
c = Browser()
for _ in range(4):
    c.call('POST', '/api/saves')
save('join_over_cap', *c.call('POST', '/api/join-preview', {'code': code}))
save('join_refused', *c.call('POST', '/api/join', {'code': code}))

d = Browser()
d.call('POST', '/api/saves')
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
