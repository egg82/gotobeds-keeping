"""The grimoire over HTTP: herb-bed pages and their tags from the start, a page appearing as its villager is met, the
entry the diagnosis writes, dated and attributed, and nothing to see in another account's save."""
from gotobeds_app.content.diagnosis import CaseDiagnosis
from gotobeds_app.services import shipped

from .play import CASE, Maker, start

SLEEP_TEA = {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}


def test_day_one_knows_the_herb_bed_and_nobody_yet(make_client: Maker):
    play = start(make_client)
    body = play.client.get(f"/api/saves/{play.save_id}/grimoire")
    assert body.status_code == 200
    book = body.json()
    pages = {p["ingredient"]["id"]: p for p in book["ingredients"]}
    assert set(pages) == {"angelica", "bog_myrtle", "comfrey", "sage", "valerian", "salt"}
    assert [p["ingredient"]["name"] for p in book["ingredients"]] == sorted(p["ingredient"]["name"] for p in book["ingredients"])
    assert pages["valerian"]["tags"] == [{"id": "sleep", "name": "sleep"}] and pages["valerian"]["tags_learned"] is None
    assert pages["salt"]["tags"] is None  # not from the herb bed, never used: unknown
    smell = next(e for e in pages["valerian"]["entries"] if e["id"] == "valerian_smell")
    assert (smell["hand"], smell["written"], smell["who"], smell["closed_by"]) == ("ebba", None, None, None)
    assert [c["villager"]["id"] for c in book["customers"]] == ["ebba"], "only the keeper, until someone is met"
    assert book["ways"] == [] and book["blank_list"] is None


def test_a_diagnosis_writes_its_entry_on_the_villagers_page(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SLEEP_TEA).status_code == 200
    book = play.client.get(f"/api/saves/{play.save_id}/grimoire").json()
    [bryony] = [c for c in book["customers"] if c["villager"]["id"] != "ebba"]
    assert bryony["villager"]["id"] == "bryony" and bryony["book"]["villager"]["id"] == "bryony"
    [entry] = bryony["entries"]
    assert entry["id"] == "bryony_yawn" and entry["written"]["day"] == 1 and entry["who"]["id"] == "bryony"


def test_a_concluded_diagnosis_writes_its_record_with_the_names_from_its_table(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "tonic"}).status_code == 200
    book = play.client.get(f"/api/saves/{play.save_id}/grimoire").json()
    [bryony] = [c for c in book["customers"] if c["villager"]["id"] == "bryony"]
    [entry] = [e for e in bryony["entries"] if e["record"] is not None]
    assert entry["id"] == f"case_{CASE}" and entry["written"]["day"] == 1 and entry["text"]
    lib = shipped()
    case = lib.cases["bryony_gran_tired"]
    [kept] = [e for e in lib.content.grimoire.entries if e.id == entry["id"]]
    words = lib.content.grimoire.record
    assert words is not None
    [row] = CaseDiagnosis(case).misread("gran_tired")
    assert row.ring is None, "a plain row, so the one-row template"
    said = {"yes": words.yes, "no": words.no}
    misread = words.misread_one.format(row=row.name, truth=said[row.truth], condition=case.condition("gran_tired").name,
                                       has=said[row.has])
    assert entry["record"]["lines"] == [f"{words.found} {case.condition('gran_tired').name}", misread, case.remedy("tonic").did,
                                        dict(kept.went)["gran_tonic"]], "met the request, so no real-trouble line"


def test_ebbas_notes_show_a_page_per_met_patron_with_blanks_and_whether_it_can_be_finished(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "tonic"}).status_code == 200
    book = play.client.get(f"/api/saves/{play.save_id}/grimoire").json()
    [way] = book["ways"]
    assert way["patron"]["id"] == "bryony" and (way["written"], way["total"]) == (0, 5)
    assert way["pieces"][0]["hand"] == "ebba" and way["pieces"][0]["text"]
    assert all(p["text"] is None and p["written"] is None for p in way["pieces"][1:])  # blanks: words never sent ahead
    assert way["pieces"][-1]["finishes"]
    assert way["reach"] == {"status": "open", "who": None, "by": None, "slot": None}  # Tom's cough or Gran's keeping can make it up
    sheet = book["blank_list"]  # Ebba's list lies among her notes, unpinned, every line blank, whose never said
    assert sheet["pinned"] is False and len(sheet["lines"]) == 5
    assert [(x["name"], x["written"], x["yours"]) for x in sheet["lines"]] == [(None, None, False)] * 4 + [(None, None, True)]


def test_another_accounts_save_is_not_found(make_client: Maker):
    play = start(make_client)
    other = make_client(1)
    assert other.get(f"/api/saves/{play.save_id}/grimoire").status_code == 404
