"""Captures the API's real answer for the give-way test: python capture.py <edge> <test dir> <database url>. Needs a
running instance over that database. Plays a save dealt from SEED along a recorded route to the morning of day 40, where
Wat's three rings are the case at the counter and each remedy lets one give way or releases it; writes the counter's
state as the bare response body. Run again to refresh the fixture after the contract or the content changes."""
import json, os, sys, urllib.request, urllib.error

import psycopg

EDGE, OUT, DATABASE = sys.argv[1], sys.argv[2], sys.argv[3]
SEED = 7  # the day this route reaches belongs to this seed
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
    ('serve', {'visit': 'bryony_gran_tired', 'condition': 'gran_tired', 'remedy': 'tonic'}), ('next', {}),
    ('serve', {'visit': 'amos_ache_sprain', 'condition': 'stiffness', 'remedy': 'mustard'}), ('next', {}),
    ('end_slot', {}), ('trade', {'visit': 'wilf_eels'}), ('next', {}), ('wait_for', {'target': 'carter'}),
    ('trade', {'visit': 'josiah_cart'}), ('make', {'recipe': 'salt_eel'}),
    ('serve', {'visit': 'ivy_stomach_bad', 'condition': 'stomach_chill', 'remedy': 'ginger'}), ('end_slot', {}),
    ('next', {}), ('end_slot', {}), ('next', {}),
    ('serve', {'visit': 'bryony_tom_cough', 'condition': 'tom_chesty', 'remedy': 'cough_draught'}),
    ('serve', {'visit': 'wilf_cough_chesty', 'condition': 'dry_cough', 'remedy': 'coltsfoot'}),
    ('serve', {'visit': 'hob_cough_chesty', 'condition': 'chest_fever', 'remedy': 'elder_rob'}),
    ('serve', {'visit': 'nan_cough_chesty', 'condition': 'chesty_cough', 'remedy': 'horehound'}), ('end_slot', {}),
    ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'wilf_stomach_chill', 'condition': 'indigestion', 'remedy': 'peppermint'}), ('end_slot', {}),
    ('next', {}), ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'wat_kit_renewal', 'condition': 'keeping_slack', 'remedy': 'renew'}),
    ('terms', {'visit': 'wat_kit_renewal', 'term': 'wat_nothing'}),
    ('serve', {'visit': 'amos_cough_feverish', 'condition': 'chest_fever', 'remedy': 'elder_rob'}),
    ('serve', {'visit': 'hob_ache_sprain', 'condition': 'sprain', 'remedy': 'witch_hazel'}),
    ('serve', {'visit': 'ivy_ache_sprain', 'condition': 'rheumatism', 'remedy': 'willow'}), ('end_slot', {}),
    ('source', {'sourcing': 'herb_bed'}), ('source', {'sourcing': 'cart_cloves'}),
    ('source', {'sourcing': 'cart_goose_fat'}), ('next', {}), ('next', {}), ('next', {}), ('end_slot', {}),
    ('thread', {'visit': 'wat_kit_renewal', 'charms': ['bit', 'feather', 'grass', 'tooth']}), ('end_slot', {}),
    ('serve', {'visit': 'hob_cough_dry', 'condition': 'dry_cough', 'remedy': 'coltsfoot'}), ('next', {}), ('next', {}),
    ('end_slot', {}), ('serve', {'visit': 'lettice_dream', 'condition': 'poor_sleep', 'remedy': 'strong_tea'}),
    ('next', {}), ('serve', {'visit': 'ivy_ache_rheumatism', 'condition': 'rheumatism', 'remedy': 'willow'}),
    ('serve', {'visit': 'amos_ache_stiff', 'condition': 'rheumatism', 'remedy': 'willow'}),
    ('serve', {'visit': 'josiah_tooth_wind', 'condition': 'wind', 'remedy': 'salt_bag'}), ('next', {}),
    ('end_slot', {}), ('source', {'sourcing': 'herb_bed'}), ('source', {'sourcing': 'cart_camphor'}),
    ('source', {'sourcing': 'cart_ginger'}), ('end_slot', {}), ('end_slot', {}), ('end_slot', {}), ('next', {}),
    ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'hob_stomach_chill', 'condition': 'indigestion', 'remedy': 'peppermint'}),
    ('serve', {'visit': 'ivy_sleep_grief', 'condition': 'day_coming', 'remedy': 'sleep_tea'}),
    ('serve', {'visit': 'amos_hands_festered', 'condition': 'chilblains', 'remedy': 'comfrey'}), ('end_slot', {}),
    ('source', {'sourcing': 'herb_bed'}), ('source', {'sourcing': 'cart_pearl_barley'}),
    ('daylight', {'visit': 'wilf_knot', 'plan': ['comfrey', 'feather', 'red_wool', 'stocking']}), ('end_slot', {}),
    ('end_slot', {}), ('end_slot', {}), ('end_slot', {}),
    ('choose', {'visit': 'bryony_keep_gran', 'pick': 'bryony_asked'}),
    ('terms', {'visit': 'bryony_keep_gran', 'term': 'bryony_sundew'}),
    ('serve', {'visit': 'wilf_cough_dry', 'condition': 'chest_fever', 'remedy': 'elder_rob'}),
    ('serve', {'visit': 'hob_stomach_indigestion', 'condition': 'stomach_chill', 'remedy': 'ginger'}),
    ('serve', {'visit': 'amos_stomach_indigestion', 'condition': 'indigestion', 'remedy': 'peppermint'}), ('next', {}),
    ('end_slot', {}), ('source', {'sourcing': 'carter_order'}),
    ('make', {'recipe': 'hot_salt_bag', 'aside': 'josiah_tooth_wind'}), ('end_slot', {}),
    ('thread', {'visit': 'bryony_keep_gran', 'charms': ['button', 'grass', 'feather', 'nail']}), ('end_slot', {}),
    ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'wilf_hands_chilblains', 'condition': 'chapped', 'remedy': 'goose_fat'}), ('next', {}),
    ('end_slot', {}), ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'lettice_coat_held', 'condition': 'held', 'remedy': 'tell_held'}),
    ('serve', {'visit': 'ivy_stomach_chill', 'condition': 'stomach_chill', 'remedy': 'ginger'}),
    ('make', {'recipe': 'warm_ginger', 'aside': 'ivy_stomach_chill'}),
    ('serve', {'visit': 'wilf_stomach_bad', 'condition': 'bad_food', 'remedy': 'barley_water'}),
    ('make', {'recipe': 'barley_water', 'aside': 'wilf_stomach_bad'}), ('next', {}), ('next', {}), ('end_slot', {}),
    ('source', {'sourcing': 'herb_bed'}), ('source', {'sourcing': 'cart_ginger'}),
    ('source', {'sourcing': 'cart_mustard_seed'}), ('next', {}), ('next', {}), ('end_slot', {}),
    ('serve', {'visit': 'lettice_son_walks', 'condition': 'sleepwalking', 'remedy': 'bedtime_tea'}),
    ('make', {'recipe': 'sleep_tea', 'aside': 'lettice_son_walks'}),
    ('serve', {'visit': 'josiah_fog_cough', 'condition': 'road_dust', 'remedy': 'honey_water'}),
    ('serve', {'visit': 'amos_tooth_abscess', 'condition': 'hollow', 'remedy': 'cloves'}),
    ('serve', {'visit': 'ivy_ague_relapse', 'condition': 'spring_fever', 'remedy': 'elderflower'}), ('next', {}),
    ('end_slot', {}), ('source', {'sourcing': 'herb_bed'}), ('source', {'sourcing': 'cart_pearl_barley'}), ('next', {}),
    ('daylight', {'visit': 'hob_bottle', 'plan': ['own_water', 'pins']}), ('end_slot', {}), ('next', {}), ('next', {}),
    ('end_slot', {}), ('next', {}), ('next', {}),
    ('serve', {'visit': 'abner_maud_sleep', 'condition': 'maud_restless', 'remedy': 'sleep_tea_maud'}),
    ('serve', {'visit': 'hob_ague_relapse', 'condition': 'ague', 'remedy': 'willow_ague'}),
    ('serve', {'visit': 'ivy_hands_chilblains', 'condition': 'chapped', 'remedy': 'goose_fat'}), ('next', {}),
    ('end_slot', {}), ('source', {'sourcing': 'carter_order'}), ('next', {}), ('end_slot', {}), ('next', {}),
    ('end_slot', {}), ('next', {}),
    ('serve', {'visit': 'amos_cough_chesty', 'condition': 'dry_cough', 'remedy': 'coltsfoot'}),
    ('serve', {'visit': 'wilf_ache_sprain', 'condition': 'stiffness', 'remedy': 'mustard'}), ('end_slot', {}),
    ('serve', {'visit': 'bryony_friend_awake', 'condition': 'bryony_run_down', 'remedy': 'build_up_tonic'}),
    ('next', {}), ('serve', {'visit': 'hob_hands_chapped', 'condition': 'chapped', 'remedy': 'goose_fat'}),
    ('make', {'recipe': 'goose_fat_rub', 'aside': 'hob_hands_chapped'}),
    ('serve', {'visit': 'wilf_hands_festered', 'condition': 'festered', 'remedy': 'yarrow'}),
    ('serve', {'visit': 'ivy_cough_feverish', 'condition': 'dry_cough', 'remedy': 'coltsfoot'}), ('end_slot', {}),
    ('next', {}), ('end_slot', {}), ('next', {}),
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
assert state['counter']['beat'] == 'wat_sedge_rings' and state['counter']['give_way']['first'], 'the give-way choice is at the counter'
os.makedirs(f'{OUT}/give_way/fixtures', exist_ok=True)
json.dump(state, open(f'{OUT}/give_way/fixtures/wat_sedge_choice.json', 'w'), indent=1)
print('give_way/fixtures/wat_sedge_choice')
