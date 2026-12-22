import pytest

from engine.aisles import DEFAULT_ORDER, classify, format_order, parse_order, position
from engine.ingredients import normalise_name
from engine.lists import build_rows, group_by_store, manual_key, slug
from engine.shopping import ShoppingItem


@pytest.mark.parametrize(
    ("name", "aisle"),
    [
        ("kartofler", "produce"),
        ("gulerødder", "produce"),
        ("løg", "produce"),
        ("hakket oksekød", "meat_fish"),
        ("kyllingebrystfilet", "meat_fish"),
        ("mælk", "dairy"),
        ("smør", "dairy"),
        ("pasta", "pantry"),
        ("ris", "pantry"),
        ("hakkede tomater", "pantry"),
        ("kokosmælk", "pantry"),
        ("tun på dåse", "pantry"),
        ("frosne ærter", "frozen"),
        ("rugbrød", "bakery"),
        ("potatoes", "produce"),
        ("minced beef", "meat_fish"),
        ("something strange", "other"),
        ("", "other"),
    ],
)
def test_classify(name, aisle):
    assert classify(name) == aisle


def test_default_order_has_every_aisle_once_and_produce_first_and_frozen_last():
    assert len(set(DEFAULT_ORDER)) == len(DEFAULT_ORDER)
    assert DEFAULT_ORDER[0] == "produce" and DEFAULT_ORDER[-1] == "frozen"
    assert position("produce", DEFAULT_ORDER) < position("meat_fish", DEFAULT_ORDER)
    assert position("ukendt", DEFAULT_ORDER) == len(DEFAULT_ORDER)


def test_parse_order_reads_danish_and_english_names_and_keeps_the_rest():
    order = parse_order("kød og fisk, mejeri, produce")
    assert order[:3] == ("meat_fish", "dairy", "produce")
    assert set(order) == set(DEFAULT_ORDER)
    assert parse_order(None) == DEFAULT_ORDER
    assert parse_order("sludder, vrøvl") == DEFAULT_ORDER
    # Rundtur: det, der vises i indstillingerne, kan læses igen
    for lang in ("da", "en"):
        assert parse_order(format_order(order, lang)) == order


def _item(name, store=None, aisle=None, covered=False):
    return ShoppingItem(
        name=name,
        amount=1,
        unit="stk",
        display=f"1 stk {name}",
        aisle=aisle or classify(name),
        store=store,
        covered_by_pantry=covered,
    )


def test_rows_are_in_walking_order_one_store_at_a_time():
    items = [
        _item("hakket oksekød", "REMA 1000"),
        _item("kartofler", "REMA 1000"),
        _item("mælk", "Lidl"),
        _item("frosne ærter", "REMA 1000"),
        _item("pasta", "REMA 1000"),
        _item("rugbrød", "Lidl"),
        _item("agurk", "Lidl"),
    ]
    rows = build_rows(items, main_store="REMA 1000")
    groups = group_by_store(rows)
    assert list(groups) == ["REMA 1000", "Lidl"]  # hovedbutikken først
    assert [r.text for r in groups["REMA 1000"]] == [
        "1 stk kartofler",
        "1 stk pasta",
        "1 stk hakket oksekød",
        "1 stk frosne ærter",
    ]
    assert [r.text for r in groups["Lidl"]] == ["1 stk agurk", "1 stk rugbrød", "1 stk mælk"]


def test_own_order_changes_the_walk():
    items = [_item("kartofler", "Lidl"), _item("mælk", "Lidl")]
    dairy_first = parse_order("mejeri, frugt og grønt")
    rows = build_rows(items, order=dairy_first)
    assert [r.text for r in rows] == ["1 stk mælk", "1 stk kartofler"]


def test_items_without_store_go_to_the_main_store_and_extras_are_merged():
    items = [_item("pasta", None), _item("kartofler", "Lidl")]
    rows = build_rows(
        items,
        manual=["Havregryn"],
        manual_stores={manual_key("Havregryn"): "Lidl"},
        external=[("u1", "toiletpapir"), ("u2", "gulerødder")],
        main_store="REMA 1000",
        placed={"toiletpapir": "REMA 1000", normalise_name("gulerødder"): "REMA 1000"},
    )
    by_text = {r.text: r for r in rows}
    assert by_text["1 stk pasta"].store == "REMA 1000"
    assert by_text["Havregryn"].store == "Lidl" and by_text["Havregryn"].is_manual
    assert by_text["toiletpapir"].is_external and by_text["toiletpapir"].uid == "u1"
    assert by_text["toiletpapir"].store == "REMA 1000"
    # I hovedbutikken: grønt før tørvarer før husholdning
    main = [r.text for r in rows if r.store == "REMA 1000"]
    assert main.index("gulerødder") < main.index("1 stk pasta") < main.index("toiletpapir")


def test_removed_and_pantry_covered_items_are_skipped():
    items = [_item("kartofler", "Lidl"), _item("pasta", "Lidl"), _item("ris", "Lidl", covered=True)]
    rows = build_rows(items, removed=["pasta"])
    assert [r.text for r in rows] == ["1 stk kartofler"]


def test_slug_makes_safe_entity_ids():
    assert slug("REMA 1000") == "rema_1000"
    assert slug("føtex") == "foetex"
    assert slug("Brugsen") == "brugsen" and slug("Netto") == "netto"
    assert slug("365discount") == "365discount"
    assert slug("!!!") == "store"
