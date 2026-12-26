"""0.38.0 i motoren: billeder, typer og næringsindhold i bagværk."""

import pytest

from engine.avoid import parse_avoid
from engine.cookbook import RecipeInfo, clean_kinds, guess_tags
from engine.nutrition import lookup
from engine.ownprice import read
from engine.pantry import parse_pantry_text
from engine.pictures import MAX_PICTURE, clean_picture, own_picture, pack, picture_type, unpack
from engine.preferences import format_preferences, parse_preferences, remove_preference
from engine.webrecipe import typed_lines

OWN = "/api/menumate/pictures/" + "0a" * 16 + ".jpg"


def test_pictures_are_links_or_your_own_files():
    assert clean_picture(OWN) == OWN and own_picture(OWN) == "0a" * 16 + ".jpg"
    assert clean_picture("https://x.dk/a.jpg") == "https://x.dk/a.jpg"
    for bad in (None, 5, "", "/etc/passwd", OWN + "/..", OWN.replace(".jpg", ".svg"), OWN + "\n/x"):
        assert clean_picture(bad) == ""


def test_pictures_are_known_by_their_content():
    assert picture_type(b"RIFF1234WEBPxxx") == "webp" and picture_type(b"RIFF1234WAVE") == ""
    jpg = b"\xff\xd8\xff" + b"x" * 10
    assert unpack(pack(jpg)) == jpg
    for bad in (None, 5, "", "æ", pack(b"hej"), pack(jpg + b"x" * MAX_PICTURE)):
        assert unpack(bad) is None


def test_kinds():
    assert clean_kinds(["cake", "dinner", "cake"]) == ("dinner", "cake")
    for bad in (None, 5, "", [], ["x", 3, None], {"a": 1}):
        assert clean_kinds(bad) == ("dinner",)
    info = RecipeInfo(kinds=("dinner", "dessert"))
    assert RecipeInfo.from_dict(info.to_dict()) == info and info.is_dinner
    assert guess_tags("Pandekager", ["mel"], ("dinner", "dessert")) == ("vegetar",)


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("mælkechokolade", "chokolade"),
        ("kartoffelmel", "kartoffelmel"),
        ("kartofler", "kartofler"),
        ("mandelmel", "mandelmel"),
        ("majsstivelse", "majsstivelse"),
        ("rugmel", "mel"),
        ("hindbær", "bær"),
        ("æggeblommer", "æggeblommer"),
        ("kanel", None),
    ],
)
def test_baking_goods_are_found(name, key):
    assert lookup(name) == key


@pytest.mark.parametrize(
    ("text", "name", "amount", "unit"),
    [
        ("2 x 400 g hakket oksekød", "hakket oksekød", 800, "g"),
        ("2x400 g hakket oksekød", "hakket oksekød", 800, "g"),
        ("6x33 cl øl", "øl", 198, "cl"),
        ("ca. 500 g oksekød", "oksekød", 500, "g"),
        ("en halv agurk", "agurk", 0.5, "stk"),
        ("en pose salat", "salat", 1, "pose"),
        ("3-4 gulerødder", "gulerødder", 3, "stk"),
        ("2 xl æg", "xl æg", 2, "stk"),
        ("mælk 1,5%", "mælk 1,5%", None, None),
        ("7-korns brød", "7-korns brød", None, None),
    ],
)
def test_amounts_on_the_pantry(text, name, amount, unit):
    item = parse_pantry_text(text)
    assert (item.name, item.amount, item.unit) == (name, amount, unit)
    assert read("2 xl æg").name == "xl æg"


def test_percent_is_not_a_new_item():
    assert parse_avoid("mælk 1,5%, svampe") == ("mælk 1,5%", "svampe")
    text = "mælk 1,5% = skummælk\nhavregryn, grove havregryn = øko havregryn"
    prefs = parse_preferences(text)
    assert prefs[0].generic == ("mælk 1,5%",) and format_preferences(prefs) == text
    # Kortet fjerner linjen med det, der står på den
    for p in prefs:
        text, changed = remove_preference(text, ", ".join(p.generic))
        assert changed
    assert text == ""


def test_juice_and_peel_are_not_bought_separately():
    for line in ("1 citron, saft og skal", "1 citron, saften", "1 citron, revet skal"):
        assert [i.name for i in typed_lines(line)[0]] == ["citron"]
    assert [i.name for i in typed_lines("2 æg, mælk")[0]] == ["æg", "mælk"]
