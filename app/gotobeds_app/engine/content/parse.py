"""The whole content set: one dict of kinds in, a `Content` out, with ids unique per kind."""

from typing import Any

from ..fields import Fault, faults_as, listed, obj, unique
from .kinds.achievements import achievements_from_data
from .assessor import assessor_from_data
from .book import EMPTY_BOOK, book_from_data
from .error import ContentFormatError
from .kinds.customers import customers_from_data, with_call_backs
from .kinds.days_passed import days_passed_from_data
from .kinds.dressing import dressing_from_data
from .kinds.figure import figure_from_data
from .kinds.idle import idle_from_data
from .kinds.introductions import introductions_from_data
from .kinds.lots import lots_from_data
from .kinds.shelves import shelves_from_data
from .model_grimoire import EMPTY_GRIMOIRE
from .parse_grimoire import grimoire_from_data
from .model_content import Content
from .parse_entries import (
    ingredient_from_data, line_from_data, recipe_from_data, remedy_from_data, rumour_from_data, sourcing_from_data,
    villager_from_data,
)
from .parse_rings import ring_from_data
from .parse_saltcote import saltcote_from_data
from .parse_endings import endings_from_data
from .kinds.years_marks import years_marks_from_data
from .kinds.days_data import days_from_data
from .kinds.scene_data import scene_from_data
from .parse_visits import exits_from_data, visit_from_data

KINDS = ("villagers", "ingredients", "remedies", "recipes", "lines", "visits", "scenes", "days")
OPTIONAL_KINDS = ("rings", "rumours", "book", "sourcing", "grimoire", "assessor", "saltcote", "figure", "idle", "shelves",
                  "endings", "achievements", "exits", "introductions", "customers", "days_passed", "years_marks",
                  "dressing", "lots")
"""Kinds a content set may leave out; each reads as empty."""


@faults_as(ContentFormatError)
def content_from_data(data: Any) -> Content:
    """The content `data` describes, or `ContentFormatError(where, reason)` for the first fault found."""
    o = obj(data, "", KINDS, OPTIONAL_KINDS)
    villagers = tuple(villager_from_data(v, f"villagers[{i}]") for i, v in enumerate(listed(o["villagers"], "villagers")))
    ingredients = tuple(ingredient_from_data(v, f"ingredients[{i}]") for i, v in enumerate(listed(o["ingredients"], "ingredients")))
    remedies = tuple(remedy_from_data(v, f"remedies[{i}]") for i, v in enumerate(listed(o["remedies"], "remedies")))
    lines = tuple(line_from_data(v, f"lines[{i}]") for i, v in enumerate(listed(o["lines"], "lines")))
    visits = tuple(visit_from_data(v, f"visits[{i}]") for i, v in enumerate(listed(o["visits"], "visits")))
    scenes = tuple(scene_from_data(v, f"scenes[{i}]") for i, v in enumerate(listed(o["scenes"], "scenes")))
    days = days_from_data(o["days"], "days")
    placed = {b: (d.day, slot) for d in days.played for slot, beats in d.beats.items() for b in beats}
    recipes = tuple(recipe_from_data(v, f"recipes[{i}]", placed) for i, v in enumerate(listed(o["recipes"], "recipes")))
    rings = tuple(ring_from_data(v, f"rings[{i}]") for i, v in enumerate(listed(o.get("rings", []), "rings")))
    rumours = tuple(rumour_from_data(v, f"rumours[{i}]") for i, v in enumerate(listed(o.get("rumours", []), "rumours")))
    book = book_from_data(o["book"], "book") if "book" in o else EMPTY_BOOK
    sourcing = tuple(sourcing_from_data(v, f"sourcing[{i}]") for i, v in enumerate(listed(o.get("sourcing", []), "sourcing")))
    grimoire = grimoire_from_data(o["grimoire"], "grimoire") if "grimoire" in o else EMPTY_GRIMOIRE
    assessor = assessor_from_data(o["assessor"], "assessor") if "assessor" in o else None
    saltcote = saltcote_from_data(o["saltcote"], "saltcote") if "saltcote" in o else None
    figure = figure_from_data(o["figure"], "figure") if "figure" in o else None
    idle = idle_from_data(o["idle"], "idle") if "idle" in o else None
    shelves = shelves_from_data(o["shelves"], "shelves") if "shelves" in o else ()
    endings = endings_from_data(o["endings"], "endings") if "endings" in o else None
    achievements = achievements_from_data(o.get("achievements", []), "achievements")
    exits = exits_from_data(o["exits"]) if "exits" in o else None
    introductions = introductions_from_data(o["introductions"], "introductions") if "introductions" in o else ()
    customers = customers_from_data(o["customers"], "customers") if "customers" in o else None
    days_passed = days_passed_from_data(o["days_passed"], "days_passed") if "days_passed" in o else None
    years_marks = years_marks_from_data(o["years_marks"]) if "years_marks" in o else None
    dressing = dressing_from_data(o["dressing"]) if "dressing" in o else None
    lots = lots_from_data(o["lots"], "lots") if "lots" in o else None
    visits, scenes = with_call_backs(customers, visits, scenes)
    for kind, entries in (("villagers", villagers), ("ingredients", ingredients), ("remedies", remedies),
                          ("recipes", recipes), ("lines", lines), ("visits", visits), ("rings", rings),
                          ("rumours", rumours), ("sourcing", sourcing)):
        unique([e.id for e in entries], kind)
    # Ingredients and counter remedies share one namespace: the shop's stock counts both by id.
    held = {x.id for x in ingredients}
    for i, r in enumerate(remedies):
        if r.id in held:
            raise Fault(f"remedies[{i}].id", "duplicate_id")
    # Visits and scenes share one namespace: a played day's slots name either.
    seen = {v.id for v in visits}
    for i, s in enumerate(scenes):
        if s.id in seen:
            raise Fault(f"scenes[{i}].id", "duplicate_id")
        seen.add(s.id)
    return Content(villagers, ingredients, remedies, lines, visits, scenes, days, recipes, rings, rumours, book, sourcing,
                   grimoire, assessor, saltcote, figure, idle, shelves, endings, achievements, exits, introductions, customers,
                   days_passed, years_marks, dressing, lots)
