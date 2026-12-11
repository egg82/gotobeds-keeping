"""The cart's lots over HTTP: which lots the sourcing marks bought, and the End sheet's cart line, follow what was bought today."""
from gotobeds_app.engine import EndSlot, Slot
from tests.api.seeded import seed
from tests.api.test_make_http import Maker, Save


def test_over_http_the_end_sheet_and_sourcing_follow_which_lots_are_bought(make_client: Maker) -> None:
    save = Save(make_client)
    save.promise_first()
    seed(save, lambda s: None if s.day >= 2 and s.slot is Slot.AFTERNOON else EndSlot())
    sheet = f"/api/saves/{save.id}/end-slot-preview"

    def cart() -> str | None:
        said = save.client.get(sheet).json()["cart"]
        return None if said is None else "".join(x["text"] for x in said["spans"])

    def bought() -> dict[str, bool]:
        return {s["id"]: s["bought"] for s in save.client.get(f"/api/saves/{save.id}/state").json()["sourcing"]}

    assert cart() == "Josiah's cart goes on to Coldhythe without your order."
    assert bought() == {"herb_bed": False, "carter_order": False, "cart_spirits": False, "cart_ginger": False}
    assert save.send("source", {"sourcing": "herb_bed"}).status_code == 200
    assert cart() is not None
    sent = save.send("source", {"sourcing": "cart_spirits", "pays": "sage"})
    assert sent.status_code == 200, sent.text
    assert "".join(x["text"] for x in sent.json()["said"][0]["spans"]).startswith("Josiah takes your sage and hands down")
    assert {s["id"]: s["bought"] for s in sent.json()["state"]["sourcing"]} == {"herb_bed": False, "carter_order": False, "cart_spirits": True, "cart_ginger": False}
    again = save.send("source", {"sourcing": "cart_spirits", "pays": "sage"})
    assert again.status_code == 422 and again.json()["error"] == "already_bought"
    assert bought()["cart_spirits"] and cart() == "Josiah's cart goes on to Coldhythe with the ginger and salt."
    sent = save.send("source", {"sourcing": "carter_order", "pays": "bog_myrtle"})
    assert sent.status_code == 200, sent.text
    assert bought() == {"herb_bed": False, "carter_order": True, "cart_spirits": True, "cart_ginger": False}
    assert cart() == "Josiah's cart goes on to Coldhythe with the ginger."
