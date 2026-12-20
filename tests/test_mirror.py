"""Spejling af MenuMates varer over på en anden to-do-liste."""

from __future__ import annotations

from custom_components.menumate.engine.mirror import (
    ListItem,
    Mirrored,
    Wanted,
    claim_new_items,
    foreign_items,
    mirror_text,
    plan_mirror,
)


def test_text_has_the_store_in_brackets() -> None:
    assert mirror_text("500 g hakket oksekød ", "REMA 1000") == "500 g hakket oksekød (REMA 1000)"
    assert mirror_text("Mælk", "") == "Mælk"


def test_new_items_are_added_and_own_items_are_left_alone() -> None:
    items = [ListItem("u1", "Toiletpapir", False)]
    plan = plan_mirror([Wanted("loeg", "Løg (Lidl)", False)], {}, items)
    assert [w.key for w in plan.add] == ["loeg"]
    assert not plan.update and not plan.remove and not plan.inbound
    assert foreign_items(items, {}) == items


def test_a_tick_in_menumate_is_written_to_the_list() -> None:
    mirror = {"loeg": Mirrored("u2", "Løg (Lidl)", False)}
    items = [ListItem("u2", "Løg (Lidl)", False)]
    plan = plan_mirror([Wanted("loeg", "Løg (Lidl)", True)], mirror, items)
    assert [(k, uid, w.done) for k, uid, w in plan.update] == [("loeg", "u2", True)]
    assert not plan.inbound


def test_a_tick_on_the_list_comes_back_to_menumate() -> None:
    mirror = {"loeg": Mirrored("u2", "Løg (Lidl)", False)}
    items = [ListItem("u2", "Løg (Lidl)", True)]
    plan = plan_mirror([Wanted("loeg", "Løg (Lidl)", True)], mirror, items)
    assert plan.checked == {"loeg"}
    assert not plan.outbound  # MenuMate har allerede taget fluebenet med


def test_unticking_on_the_list_comes_back_too() -> None:
    mirror = {"loeg": Mirrored("u2", "Løg (Lidl)", True)}
    plan = plan_mirror([], mirror, [ListItem("u2", "Løg (Lidl)", False)])
    assert plan.unchecked == {"loeg"}


def test_deleted_on_the_list_is_not_written_again() -> None:
    mirror = {"loeg": Mirrored("u2", "Løg (Lidl)", False)}
    plan = plan_mirror([Wanted("loeg", "Løg (Lidl)", False)], mirror, [])
    assert plan.deleted == {"loeg"}
    assert not plan.add


def test_items_from_an_old_menu_are_removed_and_changed_ones_renamed() -> None:
    mirror = {
        "loeg": Mirrored("u2", "Løg (Lidl)", True),
        "fisk": Mirrored("u3", "Torsk (føtex)", False),
    }
    items = [ListItem("u2", "Løg (Lidl)", True), ListItem("u3", "Torsk (føtex)", False)]
    plan = plan_mirror([Wanted("loeg", "2 stk Løg (REMA 1000)", False)], mirror, items)
    assert plan.remove == [("fisk", "u3")]
    [(key, uid, want)] = plan.update
    assert (key, uid, want.text, want.done) == ("loeg", "u2", "2 stk Løg (REMA 1000)", False)


def test_new_items_are_found_by_text_without_taking_known_ones() -> None:
    added = [Wanted("loeg", "Løg", False), Wanted("loeg2", "Løg", False)]
    items = [
        ListItem("old", "Løg", False),  # den skrev brugeren selv
        ListItem("n1", "Løg", False),
        ListItem("n2", "Løg", False),
    ]
    found = claim_new_items(added, items, taken=["old"])
    assert {k: m.uid for k, m in found.items()} == {"loeg": "n2", "loeg2": "n1"}
    assert foreign_items(items, found) == [items[0]]


def test_mirror_survives_storage() -> None:
    seen = Mirrored("u1", "Løg", True)
    assert Mirrored.from_dict(seen.to_dict()) == seen
