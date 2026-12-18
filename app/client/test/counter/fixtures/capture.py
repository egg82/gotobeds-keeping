"""Captures the API's real answers for the counter, diagnosis and make tests: python capture.py <edge> <test dir>
<database url> [part]. Needs a running instance over that database; each fixture is played from a new save, set to SEED before
its first command, and written as the bare response body, so a recapture of unchanged code writes the same bytes. Run
again to refresh the fixtures after the contract or the content changes. An optional fifth argument names one of PARTS, which
tools/capture_sets.py runs as sets of their own (so CI's capture legs stay short); with none, every part runs."""
import json, os, sys, urllib.request, urllib.error

import psycopg

EDGE, OUT, DATABASE = sys.argv[1], sys.argv[2], sys.argv[3]
PART = sys.argv[4] if len(sys.argv) > 4 else ''
SEED = 7  # every scenario's save is dealt from this seed unless it names its own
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


B = Browser()


class Save:
    def __init__(self, seed=SEED):
        for old in B.call('GET', '/api/saves')[1]['saves']:  # an account holds only a few saves
            B.call('DELETE', f"/api/saves/{old['save_id']}")
        status, made = B.call('POST', '/api/saves')
        assert status in (200, 201), status
        self.id, self.n, self.last = made['save_id'], 0, None
        with psycopg.connect(DATABASE, autocommit=True) as db:  # the API deals a random seed and has no field to name one
            assert db.execute('UPDATE saves SET seed = %s WHERE id = %s AND commands = 0', (seed, self.id)).rowcount == 1

    def do(self, kind, **payload):
        status, self.last = B.call('POST', f'/api/saves/{self.id}/commands', {'after': self.n, 'kind': kind, 'payload': payload})
        self.n += status == 200
        return status, self.last

    def get(self, what):
        status, body = B.call('GET', f'/api/saves/{self.id}/{what}')
        assert status == 200, (what, status)
        return body


def save(path, body):
    os.makedirs(os.path.dirname(f'{OUT}/{path}'), exist_ok=True)
    json.dump(body, open(f'{OUT}/{path}.json', 'w'), indent=1)
    print(path)


END, NEXT = ('end_slot',), ('next',)
FIRST = ('serve', {'visit': 'bryony_gran_tired', 'condition': 'gran_low', 'remedy': 'cordial'})  # her visit holds the day, so letting it go is this answer: no promise left, no trust moved
SLEEP_TEA = ('serve', {'visit': 'bryony_gran_tired', 'condition': 'bryony_sleepless', 'remedy': 'sleep_tea'})
FOR_HER = ('make', {'recipe': 'sleep_tea', 'aside': 'bryony_gran_tired'})  # made for Bryony: set aside, she calls back for it
FOR_SHELF = ('make', {'recipe': 'sleep_tea'})  # made for the shelf: the wall note can set it aside
WILF = ('trade', {'visit': 'wilf_eels'})
SHELF_TEAS = (SLEEP_TEA, FOR_SHELF, END, ('source', {'sourcing': 'herb_bed'}), END, END, FOR_SHELF)  # two sleep teas made for the shelf, the second from the herb bed's valerian: Amos's settling trade on day 9 takes one and the cart still has one on day 47
TO_WILF = (SLEEP_TEA, END, END)  # Bryony promised her sleep tea, Ebba's label and day one's afternoon ended: Wilf is at the counter that night
EMPTY = (SLEEP_TEA, NEXT, NEXT, NEXT)  # Bryony promised her sleep tea, Ebba's label read, the morning's ordinary customer let go, Ebba's chair read: the counter is empty, her case still open
TONIC = ('serve', {'visit': 'bryony_gran_tired', 'condition': 'gran_tired', 'remedy': 'tonic'})


def play(*commands, seed=SEED):
    s = Save(seed)
    for c in commands:
        status, _ = s.do(c[0], **(c[1] if len(c) > 1 else {}))
        assert status == 200, (c, status)
    return s


def go(s, state, kind=None):
    """`kind` (by default let the beat go, else end the slot), or her held visit answered when it is what holds the day."""
    if (state['counter'] or {}).get('beat') == 'bryony_gran_tired':
        return s.do(FIRST[0], **FIRST[1])
    return s.do(kind or ('next' if state['counter'] else 'end_slot'))


def ended_until(s, done):
    """`s` with the beat at the counter let go, or the slot ended, until `done(state)` holds."""
    while not done(state := s.get('state')):
        assert go(s, state)[0] == 200
    return s

def slots_ended_until(s, done):
    """`s` with the slot ended, whatever holds the counter (her held visit answered), until `done(state)` holds."""
    while not done(state := s.get('state')):
        assert go(s, state, 'end_slot')[0] == 200
    return s

def to_beat(beat):
    """A new save with slots ended until `beat` is at the counter."""
    return slots_ended_until(Save(), lambda st: (st['counter'] or {}).get('beat') == beat)

def to_beat_meeting(beat):
    """A new save with each beat at the counter let go and each slot's queue met, until `beat` is at the counter."""
    return ended_until(Save(), lambda st: (st['counter'] or {}).get('beat') == beat)


at_walk = lambda st: (st['counter'] or {}).get('beat') == 'walk_to_third_post'
still_waiting = lambda st: (st['counter'] or {}).get('beat') == 'bryony_still_waiting'

at_35 = lambda st: (st['day'], st['slot']) == (35, 'morning')  # Lettice's commission is due today, and Abner's, let go on day 33, in two days
at_47 = lambda st: (st['day'], st['slot'], st['counter']) == (47, 'afternoon', None)  # Bryony's commission, let go on day 46, falls due on day 50; past the morning, so the wait for the cart is Tuesday's, and no played day lies between here and it

def bryony_reach(s):
    """Bryony's way as the grimoire shows it; None until she has been met."""
    return next((w['reach'] for w in s.get('grimoire')['ways'] if w['patron']['id'] == 'bryony'), None)


def let_go_until(s, status):
    """Every visit let go, her day-one visit and its make-up among them, until Bryony's way reads `status`."""
    while (bryony_reach(s) or {}).get('status') != status:
        assert go(s, s.get('state'))[0] == 200
    return s


# Introducing the shop: a save signed with the switch on (intro/fixtures/), at each early step.
NAMED = ('name', {'name': 'Ysolde', 'gender': 'she', 'introduce': True})
intro = lambda id: ('introduce', {'intro': id})


def part_counter():
    s = play()
    save('counter/fixtures/bryony_state', s.get('state'))
    save('diagnosis/fixtures/case_bryony', s.get('cases/bryony_gran_tired'))
    save('counter/fixtures/waitable_day_one', s.get('waitable'))
    save('counter/fixtures/wait_preview_carter', s.get('wait-preview?target=carter'))
    save('counter/fixtures/schedule/day_one', s.get('schedule'))
    save('counter/fixtures/end_slot_preview_morning', s.get('end-slot-preview'))
    save('diagnosis/fixtures/serve_fizzled', s.do('serve', visit='bryony_gran_tired', condition='gran_tired', remedy='sleep_tea')[1])
    save('counter/fixtures/wait_refused_played_day', play(FIRST).do('wait_for', target='chalk')[1])
    save('counter/fixtures/served_tonic', play(('serve', {'visit': 'bryony_gran_tired', 'condition': 'gran_tired', 'remedy': 'tonic'})).last)
    save('diagnosis/fixtures/serve_promised', play(SLEEP_TEA).last)
    save('opening/fixtures/named_result', play(('name', {'name': 'Ysolde', 'gender': 'she'})).last)
    save('counter/fixtures/wilf_after_next', play(*TO_WILF).last)
    save('counter/fixtures/empty_counter', play(*EMPTY).last)
    save('counter/fixtures/settled/slot_done', play(TONIC, NEXT, NEXT, NEXT).last)  # Bryony served, the customer let go, Ebba's chair read, nothing owed: the morning closes on its vignette
    customer = (SLEEP_TEA, FOR_HER, NEXT)  # her tea made for her and the label read: the day's ordinary customer is at the counter, 2 h left
    save('counter/fixtures/customer/at_counter', play(*customer).get('state'))
    save('counter/fixtures/customer/no_hours', play(*customer, ('wait', {'hours': 2})).get('state'))  # the hours gone: serving them is refused
    save('shelves/fixtures/clue_found', play(('find_clue', {'shelf': 'ebba'})).last)
    s = play(SLEEP_TEA, END)
    save('counter/fixtures/end_slot_result', s.last)
    save('counter/fixtures/end_slot_preview_afternoon', s.get('end-slot-preview'))
    save('counter/fixtures/night_empty_counter', play(*TO_WILF, NEXT).get('state'))
    save('counter/fixtures/josiah_day_two', play(*TO_WILF, END).last)
    save('make/fixtures/salt_jar', play(*TO_WILF, WILF).last)
    save('counter/fixtures/settled/after_wilf', play(*TO_WILF, WILF, NEXT).last)  # he goes, and the counter offers the wait for the cart
    save('counter/fixtures/wait_for_carter_result', play(*TO_WILF, WILF, NEXT, ('wait_for', {'target': 'carter'})).last)
    tea = (SLEEP_TEA, END)
    save('make/fixtures/tea_afternoon', play(*tea).get('state'))
    save('make/fixtures/tea_label', play(SLEEP_TEA).get('state'))
    save('make/fixtures/made_tea', play(SLEEP_TEA, FOR_HER).last)
    save('make/fixtures/made_for_shelf', play(SLEEP_TEA, FOR_SHELF).last)
    save('make/fixtures/handed_over', play(SLEEP_TEA, FOR_HER, NEXT, END, NEXT).last)  # her return: Go on sees her take it
    state = play(SLEEP_TEA, FOR_HER, NEXT, END).get('state')
    assert state['counter']['beat'] == 'bryony_back_for_tea', state['counter']
    save('counter/fixtures/owing/made', state)
    eel = (SLEEP_TEA, END, END, WILF, END, ('trade', {'visit': 'josiah_cart'}), END)
    save('make/fixtures/eel_afternoon', play(*eel).get('state'))
    save('make/fixtures/made_kept_eel', play(*eel, ('make', {'recipe': 'salt_eel'})).last)
    save('counter/fixtures/want/end_slot_preview', play(*eel[:-1], NEXT).get('end-slot-preview'))  # the salt in on Tuesday morning and the customer let go: ending lets the want go
    short = play(*eel[:-1], NEXT, ('wait', {'hours': 2})).get('state')  # the salt in, but 1 h left of the morning: the 2 h eels are refused
    assert short['hours_left'] == 1 and short['wants'][0]['make_refused'] == 'not_enough_hours', short['hours_left']
    save('make/fixtures/salt_short', short)
    # Josiah's Go on takes the bottles on Tuesday morning; the valerian still held makes a tea for the cart to take instead
    cart = (SLEEP_TEA, END, END, WILF, END, NEXT, FOR_SHELF, END)
    save('source/fixtures/cart_afternoon', play(*cart).get('state'))
    save('source/fixtures/ordered_cart', play(*cart, ('source', {'sourcing': 'carter_order', 'pays': 'sleep_tea'})).last)
    save('source/fixtures/tended_bed', play(*tea, ('source', {'sourcing': 'herb_bed'})).last)
    save('grimoire/fixtures/day_one', play().get('grimoire'))
    save('grimoire/fixtures/salted_eel', play(*eel, ('make', {'recipe': 'salt_eel'})).get('grimoire'))
    part_walks()
    part_intro()


def part_walks():
    save('counter/fixtures/owing/unmade', ended_until(play(SLEEP_TEA), still_waiting).get('state'))  # day 4, no tea made
    shelf = ended_until(play(SLEEP_TEA, FOR_SHELF), still_waiting)  # day 4, the tea on the shelf and nothing set aside
    save('counter/fixtures/owing/shelf', shelf.get('state'))
    save('counter/fixtures/walk_scene', ended_until(play(), at_walk).get('state'))
    s = ended_until(play(), at_35)
    save('counter/fixtures/state_commission_due_today', s.get('state'))
    save('counter/fixtures/schedule/day_thirty_five', s.get('schedule'))
    s = ended_until(play(), lambda st: st['day'] == 6)  # day 9 has three people expected and a rumour: the calendar's fullest square
    save('counter/fixtures/state_day_six', s.get('state'))
    save('counter/fixtures/schedule/day_six', s.get('schedule'))
    def at_bryony_with_tea():
        """Day 4's morning with Bryony's visit at the counter, a sleep tea held to pay her with: one tea made for her on day
        one, which she calls back for, and a second from the herb bed's valerian, made on day two for the shelf."""
        s = play(SLEEP_TEA, END, FOR_HER, ('source', {'sourcing': 'herb_bed'}), END, END, FOR_SHELF)
        return ended_until(s, lambda st: (st['counter'] or {}).get('beat') == 'bryony_tom_cough')

    save('source/fixtures/bryony_at_counter', at_bryony_with_tea().get('state'))
    s = at_bryony_with_tea()
    save('source/fixtures/asked_bryony', s.do('source', sourcing='bryony_sundew')[1])
    save('source/fixtures/asked_bryony_schedule', s.get('schedule'))
    save('source/fixtures/sundew_arrived', ended_until(s, lambda st: (st['day'], st['slot']) == (6, 'morning')).get('state'))


def part_intro():
    s = play(NAMED)
    save('intro/fixtures/opening', s.get('state'))  # Bryony at the counter, the bar greyed
    save('intro/fixtures/calendar_tapped', s.do('introduce', intro='calendar')[1])  # the greyed calendar tapped early
    save('counter/fixtures/owing/wall_note_customer', play(NAMED, SLEEP_TEA, NEXT).get('state'))  # day 1, a customer at the counter, the tea promised and not made: the wall's note shows it owed
    save('intro/fixtures/first_quiet', play(NAMED, SLEEP_TEA, FOR_HER, NEXT, NEXT, NEXT).get('state'))  # the label read, the customer let go and Ebba's chair read: the first quiet moment, the wall's notes lit
    to_night = (NAMED, SLEEP_TEA, FOR_HER, NEXT, NEXT, NEXT, intro('wall_notes'), intro('grimoire'), intro('slot_passes'), END, NEXT, intro('calendar'),
                END, WILF, NEXT)
    save('intro/fixtures/waits', play(*to_night).get('state'))  # Wilf gone: the wait for the cart is offered, and pointed at
    save('intro/fixtures/customers_gone', play(*to_night, END, ('trade', {'visit': 'josiah_cart'}), NEXT).last)  # after Josiah, the customer's exit on the slip, a step waiting


def part_lapse():
    s = ended_until(play(*SHELF_TEAS), at_47)  # a sleep tea on the shelf is what the cart takes, so the wait for it is offered
    save('counter/fixtures/lapse/state_commission_lapsing', s.get('state'))
    save('counter/fixtures/lapse/waitable_day_forty_seven', s.get('waitable'))
    save('counter/fixtures/lapse/wait_preview_lapse', s.get('wait-preview?target=carter'))
    save('counter/fixtures/lapse/wait_for_lapse_result', ended_until(play(*SHELF_TEAS), at_47).do('wait_for', target='carter')[1])
    s = ended_until(play(), at_35)
    s.do('end_slot')
    s.do('end_slot')
    save('counter/fixtures/end_slot_preview_night_lapse', s.get('end-slot-preview'))


def part_ring():
    s = to_beat_meeting('wat_kit_renewal')
    code, asked = s.do('serve', visit='wat_kit_renewal', condition='keeping_slack', remedy='renew')
    assert code == 200
    save('terms/fixtures/wat_terms_asked', asked)
    code, taken = s.do('terms', visit='wat_kit_renewal', term='wat_chestnuts')
    assert code == 200
    save('terms/fixtures/wat_terms_taken', taken)
    s = slots_ended_until(s, lambda st: st['slot'] == 'night')
    save('backroom/fixtures/night_at_wat', s.get('state'))
    save('threading/fixtures/kit_keeping', B.call('GET', '/api/threadings/kit_keeping')[1])
    save('backroom/fixtures/thread_tied', s.do('thread', visit='wat_kit_renewal', charms=['tooth', 'bit', 'feather', 'grass'])[1])
    save('ask/fixtures/keep_gran_ask', to_beat_meeting('bryony_keep_gran').get('state'))
    save('ask/fixtures/keep_gran_bryony_asked', to_beat_meeting('bryony_keep_gran').do('choose', visit='bryony_keep_gran', pick='bryony_asked')[1])
    save('ask/fixtures/keep_gran_you_asked', to_beat_meeting('bryony_keep_gran').do('choose', visit='bryony_keep_gran', pick='you_asked')[1])
    # Wat's second visit asks which of Mother Sedge's three rings to drop, and the almswoman's is released: the night owes
    # her one-tap releasing, on the shipped content.
    s = to_beat_meeting('wat_sedge_rings')
    assert s.do('serve', visit='wat_sedge_rings', condition='alms_wrong', remedy='alms_release')[0] == 200
    s = slots_ended_until(s, lambda st: st['slot'] == 'night' and bool(st['release_work']))
    save('backroom/fixtures/night_alms_release', s.get('state'))
    save('backroom/fixtures/alms_release_table', s.get('unthreadings/sedge_alms_release'))
    save('backroom/fixtures/alms_cord', s.get('rings/sedge_alms/cord'))
    s = to_beat_meeting('wat_kit_renewal')
    assert s.do('serve', visit='wat_kit_renewal', condition='kit_asking', remedy='tell_kit')[0] == 200
    save('grimoire/fixtures/wat_told', s.get('grimoire'))


def part_michaelmas():
    """Wat told Kit's keeping isn't due, then the story's played days let go up to Michaelmas: the carter's Tuesday is a
    played day, so the slack ring is due that morning and its renewal holds the night after."""
    def at_michaelmas_night():
        s = to_beat('wat_kit_renewal')
        assert s.do('serve', visit='wat_kit_renewal', condition='keeping_holds', remedy='not_due')[0] == 200
        return slots_ended_until(s, lambda st: st['slot'] == 'night' and any(r['ring'] == 'kit' and r['is_due'] for r in st['wall']))

    s = at_michaelmas_night()
    save('backroom/fixtures/night_slack_kit', s.get('state'))
    save('backroom/fixtures/kit_cord', s.get('rings/kit/cord'))
    save('backroom/fixtures/renewed_kit', s.do('renew', ring='kit')[1])
    s = at_michaelmas_night()
    through = next(r for r in s.get('state')['wall'] if r['ring'] == 'kit')['holds_through']['day']
    s = slots_ended_until(s, lambda st: st['day'] >= through)
    s = slots_ended_until(s, lambda st: st['slot'] == 'night')
    save('backroom/fixtures/end_slot_preview_ring_gives_way', s.get('end-slot-preview'))


def part_ways():
    s = let_go_until(play(), 'last_chance')
    save('grimoire/fixtures/bryony_last_chance', s.get('grimoire'))  # Gran's tiredness and its day-37 make-up both missed: Tom's second visit is left
    save('grimoire/fixtures/bryony_too_late', let_go_until(s, 'closed').get('grimoire'))  # that last chance let go
    s = ended_until(Save(), lambda st: (st['counter'] or {}).get('beat') == 'lettice_dream')
    assert s.do('serve', visit='lettice_dream', condition='guilt', remedy='ask_door')[0] == 200
    s = ended_until(s, lambda st: (st['counter'] or {}).get('beat') == 'lettice_coat')
    assert s.do('serve', visit='lettice_coat', condition='let_go', remedy='burn_with_her')[0] == 200
    save('grimoire/fixtures/lettice_named', s.get('grimoire'))  # the coat burns: her name first on Ebba's list, pinned


PARTS = {'counter': part_counter, 'lapse': part_lapse, 'ring': part_ring, 'michaelmas': part_michaelmas, 'ways': part_ways}
for name in ([PART] if PART else PARTS):
    PARTS[name]()
