"""Allergier: retten bliver afvist, uanset hvor den kommer fra, og hellere én for meget."""

from __future__ import annotations

import pytest

from engine.ai_output import Dish, Ingredient
from engine.allergy import allergen_in, clean_allergies, prompt_line, resolve, violation


def dish(name="Ret", items=(), steps=(), text="") -> Dish:
    rows = tuple(
        Ingredient(*((i, 1.0, "stk") if isinstance(i, str) else (i[0], 1.0, "stk", i[1])))
        for i in items
    )
    return Dish(name, 30, text, rows, tuple(steps))


@pytest.mark.parametrize(
    ("key", "items", "steps"),
    [
        ("gluten", ["hvedemel"], []),
        ("gluten", ["glutenfri lasagneplader", "rasp"], []),
        ("gluten", ["kød"], ["Rør mel i saucen"]),
        ("gluten", ["kylling"], ["Servér med brød"]),
        ("gluten", ["karamel"], ["Vend i mel"]),
        ("milk", ["laktosefri mælk"], []),
        ("milk", ["kylling"], ["Steg den i smør på panden"]),
        ("milk", ["kylling"], ["Rør salt og smør sammen"]),
        ("milk", ["æblemost"], ["Drys med ost"]),
        ("milk", ["linser"], ["Riv osten"]),
        ("milk", ["plantesmør"], ["Smelt smørret", "Tilsæt fløde"]),
        ("lactose", ["parmesanost"], []),
        ("lactose", ["Buttermilk"], []),
        ("nuts", ["mandelmælk"], []),
        ("nuts", ["pesto"], []),
        ("peanut", ["ris"], ["Drys med peanuts"]),
        ("egg", ["æggenudler"], []),
        ("egg", ["pålæg"], ["Pisk et æg"]),
        ("egg", ["vagtelæg"], []),
        ("egg", ["brød"], ["Læg spejlæg på"]),
        ("fish", ["fiskesauce"], []),
        ("fish", ["worcestersauce"], []),
        ("shellfish", ["skaldyrsblanding"], []),
        ("molluscs", ["østerssauce"], []),
        ("soy", ["tofu"], []),
        ("sesame", ["hummus"], []),
        ("celery", ["grøntsagsbouillon"], []),
        ("mustard", ["dijonsennep"], []),
        ("sulphite", ["kød"], ["Kog vinen ind"]),
        ("kiwi", ["kiwier"], []),
        ("løg", ["hvidløg"], []),
        ("tomater", ["hakket tomat"], []),
        ("citrus", ["limesaft"], []),
    ],
)
def test_farligt_bliver_fanget(key, items, steps) -> None:
    hit = allergen_in(dish(items=items, steps=steps), [key])
    assert hit is not None and hit[0] == key


@pytest.mark.parametrize(
    ("key", "items", "steps"),
    [
        ("gluten", ["glutenfri pasta"], ["Kog pastaen", "Hæld vandet fra pastaen"]),
        ("gluten", ["majsmel", "risnudler"], ["Vend kødet i melet", "Læg nudlerne i blød"]),
        ("gluten", ["tomatpasta", "boghvedemel", "karamel"], []),
        ("milk", ["kokosmælk"], ["Hæld kokosmælken i, og smør et fad med olie"]),
        ("milk", ["havrefløde"], ["Tilsæt fløden"]),
        ("milk", ["plantesmør"], ["Smelt smørret"]),
        ("milk", ["frosne ærter", "æblemost"], ["Smør brødet med olie", "Fadet smøres"]),
        ("milk", ["peanut butter", "coconut milk", "butternut squash"], ["Add the milk"]),
        ("lactose", ["laktosefri mælk"], ["Kom mælken i"]),
        ("egg", ["pålæg", "ægte vanilje"], ["Læg kødet i", "Lægges på en vægt", "Begge vendes"]),
        ("egg", ["vegansk mayonnaise"], ["Rør mayonnaisen"]),
        ("nuts", ["muskatnød", "kokosnød"], ["Det er nødvendigt at røre"]),
        ("fish", ["squash"], ["Skær det helt ud", "Tag kniven"]),
        ("molluscs", ["østershatte"], []),
        ("ris", ["hakket grisekød"], []),
        ("shellfish", ["krebinetter"], []),
    ],
)
def test_sikkert_slipper_igennem(key, items, steps) -> None:
    assert allergen_in(dish(items=items, steps=steps), [key]) is None


@pytest.mark.parametrize(
    ("key", "items"),
    [
        ("milk", "kefir;labneh;hytteost;kvark;cappuccino;caffe latte;raclette;parmigiano;danablu"),
        ("milk", "citronfromage;karamelsauce;vaniljecreme;is;mozarella;halv kefir;grana padano"),
        ("lactose", "kefir;fromage blanc;tiramisu"),
        ("gluten", "müsli;cornflakes;filodej;soba;grissini;flutes;bagels;wontonplader;orecchiette"),
        ("gluten", "chapati;tempuramel;lagkagebunde;malteddike;østerssauce;einkorn;yakisoba"),
        ("egg", "majonæse;brioche;tiramisu;caesardressing;lemon curd;frisk pasta;spätzle"),
        ("nuts", "müsli;kransekage;macarons;romesco;granola"),
        ("peanut", "mixed nuts;blandede nødder"),
        (
            "fish",
            "helleflynder;aborre;sejfilet;torskerogn;nam pla;kimchi;tunsteak;sea bream;dorade",
        ),
        ("shellfish", "gambas;langoustines;kammerjomfru;kimchi;xo sauce;crabmeat"),
        ("molluscs", "cockles;sepia;cuttlefish;abalone;snails"),
        ("soy", "misopasta;gochujang;ketjap manis;shoyu;black bean sauce;lecithin"),
        ("sesame", "furikake;baba ganoush;zatar;houmus;bagel"),
        ("celery", "hønsefond;kalvefond;chicken stock;vegetable broth;suppevisk"),
        ("mustard", "mayonnaise;vinaigrette;mostarda"),
        ("sulphite", "tørrede figner;svesker;vermouth;dried apricots;cremant"),
    ],
)
def test_varer_med_andre_navne_bliver_fanget(key, items) -> None:
    for item in items.split(";"):
        assert allergen_in(dish(items=[item]), [key]), item


def test_det_der_ligner_slipper_stadig_igennem() -> None:
    safe = {
        "milk": ("kokoscreme", "rice", "gris", "tomatfond", "vegansk is"),
        "gluten": ("glutenfri müsli", "risvermicelli", "rice vermicelli", "familiens salat"),
        "egg": ("vegansk majonæse", "custom mix"),
        "fish": ("squash", "rosiner", "blandet salat"),
        "celery": ("fondue", "stockings"),
        "soy": ("bønner",),
    }
    for key, items in safe.items():
        for item in items:
            assert allergen_in(dish(items=[item]), [key]) is None, (key, item)
    assert allergen_in(dish(items=["ris"], steps=["This is ready"]), ["milk"]) is None


def test_navn_og_beskrivelse_bliver_laest() -> None:
    assert allergen_in(dish("Kylling i peanutsauce", ["kylling"]), ["peanut"])
    assert allergen_in(dish("Kylling", ["kylling"], text="Med ristede mandler"), ["nuts"])
    assert allergen_in(dish("Kage uden nødder", ["majsmel"]), ["nuts"]) is None
    assert allergen_in(dish("Glutenfri lasagne", ["glutenfri lasagneplader"]), ["gluten"]) is None
    assert allergen_in(dish("Glutenfri lasagne", ["lasagneplader"]), ["gluten"])


def test_begge_sprog_paa_en_ingrediens() -> None:
    # AI'en har oversat forkert: det danske navn er stadig hvede
    assert allergen_in(dish(items=[("noodles made of rice", "hvedenudler")]), ["gluten"])
    assert allergen_in(dish(items=[("gluten-free pasta", "pasta")]), ["gluten"]) is None


def test_det_skrevne_bliver_til_noegler() -> None:
    assert resolve("Jordnødder") == ("peanut",)
    assert resolve("skaldyr") == ("shellfish", "molluscs")
    assert resolve(" Kiwi. ") == ("kiwi",)
    raw = {"a": ["Mælk", "milk", ""], "b": "nødder", "c": [], "d": None}
    assert clean_allergies(raw) == {"a": ("milk",), "b": ("nuts",)}
    assert clean_allergies("rod") == {}


def test_tekster() -> None:
    text = violation(dish(items=["hvedemel"]), ["gluten"])
    assert text and "gluten" in text and "hvedemel" in text
    line = prompt_line(["peanut", "kiwi"], "en")
    assert line and "peanuts, kiwi" in line
    assert prompt_line([]) is None
