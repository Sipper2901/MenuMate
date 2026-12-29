"""Afdelinger i en dagligvarebutik og rækkefølgen, man går dem i.

Indkøbslisten sorteres, så første vare ligger i starten af butikken og sidste vare tættest på
kassen. Butikkerne er indrettet forskelligt, så rækkefølgen kan ændres i indstillingerne.
Standard: frugt og grønt og brød først, så tørvarer, og de kolde varer (kød, mejeri, frost) sidst,
så de ikke står og bliver varme i kurven.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from .matcher import _hint_in_word, collapse

OTHER = "other"

# Standardrækkefølge: fra indgangen til kassen.
DEFAULT_ORDER: tuple[str, ...] = (
    "produce",
    "bakery",
    "pantry",
    OTHER,
    "drinks",
    "household",
    "meat_fish",
    "dairy",
    "frozen",
)

NAMES: dict[str, dict[str, str]] = {
    "da": {
        "produce": "frugt og grønt",
        "bakery": "brød",
        "pantry": "kolonial",
        OTHER: "andet",
        "drinks": "drikkevarer",
        "household": "husholdning",
        "meat_fish": "kød og fisk",
        "dairy": "mejeri",
        "frozen": "frost",
    },
    "en": {
        "produce": "fruit and vegetables",
        "bakery": "bakery",
        "pantry": "dry goods",
        OTHER: "other",
        "drinks": "drinks",
        "household": "household",
        "meat_fish": "meat and fish",
        "dairy": "dairy",
        "frozen": "frozen",
    },
}

# Navne, man kan skrive i rækkefølgen, ud over de to sprogs egne navne.
_ALIASES: dict[str, tuple[str, ...]] = {
    "produce": ("grønt", "frugt", "grøntsager", "vegetables", "fruit", "veg"),
    "bakery": ("brød og kager", "bread"),
    "pantry": ("tørvarer", "dry", "pantry", "kolonialvarer"),
    "drinks": ("drikke", "drinks", "beverages"),
    "household": ("husholdningsartikler", "rengøring"),
    "meat_fish": ("kød", "fisk", "meat", "fish", "kød & fisk"),
    "dairy": ("mejeri og køl", "mælk", "køl"),
    "frozen": ("frostvarer", "frys", "fryser"),
    OTHER: ("øvrige", "resten", "misc"),
}

# Ordene slås op i den rækkefølge, afdelingerne står her. Korte ord skal være hele ord.
_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "frozen",
        (
            "frost",
            "frossen",
            "frosne",
            "frozen",
            "is",
            "ice cream",
            "pomfritter",
            "fries",
        ),
    ),
    (
        "household",
        (
            "toiletpapir",
            "køkkenrulle",
            "opvask",
            "vaskemiddel",
            "shampoo",
            "sæbe",
            "bleer",
            "affaldsposer",
            "bagepapir",
            "alufolie",
            "stanniol",
            "film",
            "toilet paper",
            "paper towel",
            "dish soap",
            "soap",
            "nappies",
            "diapers",
            "tandpasta",
            "batterier",
            "stearinlys",
        ),
    ),
    (
        "drinks",
        (
            "vand",
            "sodavand",
            "cola",
            "juice",
            "øl",
            "vin",
            "saft",
            "kaffe",
            "te",
            "kakao",
            "danskvand",
            "sparkling",
            "beer",
            "wine",
            "coffee",
            "tea",
            "soda",
            "water",
            "lemonade",
            "squash drik",
        ),
    ),
    (
        "bakery",
        (
            "brød",
            "boller",
            "rugbrød",
            "toastbrød",
            "tortilla",
            "wrap",
            "pitabrød",
            "burgerboller",
            "hotdogbrød",
            "flutes",
            "baguette",
            "croissant",
            "kage",
            "bread",
            "buns",
            "rolls",
            "pita",
            "cake",
        ),
    ),
    (
        "meat_fish",
        (
            "kød",
            "okse",
            "ribeye",
            "oksekød",
            "svinekød",
            "hakket",
            "kylling",
            "kalkun",
            "flæsk",
            "bacon",
            "bøf",
            "steg",
            "frikadelle",
            "laks",
            "torsk",
            "fisk",
            "rejer",
            "makrel",
            "sild",
            "tun",
            "mørbrad",
            "kotelet",
            "medister",
            "pølse",
            "skinke",
            "and",
            "lam",
            "kalv",
            "culotte",
            "nakkefilet",
            "schnitzel",
            "spegepølse",
            "leverpostej",
            "pålæg",
            "chicken",
            "beef",
            "pork",
            "turkey",
            "lamb",
            "ham",
            "sausage",
            "salmon",
            "cod",
            "fish",
            "shrimp",
            "prawns",
            "mince",
            "minced",
            "steak",
            "meat",
            "meatballs",
        ),
    ),
    (
        "dairy",
        (
            "mælk",
            "letmælk",
            "sødmælk",
            "minimælk",
            "fløde",
            "piskefløde",
            "smør",
            "ost",
            "yoghurt",
            "skyr",
            "æg",
            "creme fraiche",
            "cremefraiche",
            "mozzarella",
            "feta",
            "parmesan",
            "kærnemælk",
            "kvark",
            "mascarpone",
            "ricotta",
            "milk",
            "cream",
            "butter",
            "cheese",
            "yogurt",
            "eggs",
            "egg",
            "sour cream",
        ),
    ),
    (
        "produce",
        (
            "rabarber",
            "blomme",
            "kirsebær",
            "abrikos",
            "kartof",
            "gulerod",
            "løg",
            "hvidløg",
            "porre",
            "broccoli",
            "blomkål",
            "tomat",
            "agurk",
            "salat",
            "peberfrugt",
            "squash",
            "spinat",
            "svamp",
            "champignon",
            "æble",
            "banan",
            "citron",
            "lime",
            "appelsin",
            "pære",
            "drue",
            "jordbær",
            "blåbær",
            "avocado",
            "ingefær",
            "kål",
            "rødbede",
            "selleri",
            "majs",
            "ærter",
            "bønner",
            "pastinak",
            "persille",
            "purløg",
            "dild",
            "basilikum",
            "koriander",
            "mynte",
            "rosmarin",
            "timian",
            "grønt",
            "aubergine",
            "ananas",
            "mango",
            "melon",
            "asparges",
            "fennikel",
            "jordskok",
            "rodfrugt",
            "hindbær",
            "kiwi",
            "nektarin",
            "fersken",
            "knoldselleri",
            "rucola",
            "spidskål",
            "radiser",
            "chili",
            "potato",
            "potatoes",
            "carrot",
            "onion",
            "garlic",
            "leek",
            "cucumber",
            "lettuce",
            "pepper",
            "spinach",
            "mushroom",
            "apple",
            "banana",
            "lemon",
            "orange",
            "herbs",
            "cabbage",
            "celery",
            "parsley",
            "coriander",
            "ginger",
            "tomato",
            "tomatoes",
            "vegetables",
            "fruit",
        ),
    ),
    (
        "pantry",
        (
            "pasta",
            "spaghetti",
            "penne",
            "fusilli",
            "tagliatelle",
            "lasagneplader",
            "ris",
            "nudler",
            "mel",
            "sukker",
            "hakkede tomater",
            "flåede tomater",
            "tomatpuré",
            "kokosmælk",
            "linser",
            "kikærter",
            "bouillon",
            "fond",
            "ketchup",
            "sennep",
            "mayonnaise",
            "remoulade",
            "olie",
            "olivenolie",
            "eddike",
            "havregryn",
            "cornflakes",
            "müsli",
            "pesto",
            "sauce",
            "dåse",
            "konserves",
            "bagepulver",
            "natron",
            "krydderi",
            "karry",
            "paprika",
            "kanel",
            "oregano",
            "salt",
            "peber",
            "soja",
            "honning",
            "marmelade",
            "nutella",
            "peanutbutter",
            "nødder",
            "mandler",
            "rosiner",
            "couscous",
            "bulgur",
            "quinoa",
            "rasp",
            "stivelse",
            "rice",
            "noodles",
            "flour",
            "sugar",
            "chopped tomatoes",
            "canned",
            "stock",
            "oil",
            "vinegar",
            "oats",
            "cereal",
            "spice",
            "curry",
            "cinnamon",
            "soy sauce",
            "honey",
            "nuts",
            "beans dried",
            "lentils",
            "chickpeas",
            "coconut milk",
            "breadcrumbs",
            "hvedemel",
            "rismel",
            "boghvede",
            "grødris",
            "rugmel",
            "grahamsmel",
            "durummel",
            "speltmel",
            "kokosmel",
            "mandelmel",
            "melis",
            "farin",
            "vanilje",
            "marcipan",
            "nougat",
            "husblas",
            "sirup",
            "cous cous",
        ),
    ),
)


# Ord, der ellers ville blive taget for noget andet: rucola er ikke cola, og kødboller ikke brød.
_FIRST: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("produce", ("æbler",)),  # ellers ligner det "bleer"
    ("household", ("vaskepulver", "opvaskepulver")),
    ("frozen", ("vaniljeis", "flødeis", "islagkage", "isterning")),
    ("pantry", ("eddike", "krydderi", "syltetøj", "citronsaft", "limesaft", "hvidløgspulver")),
    ("pantry", ("løgpulver", "fiskefond", "chilimayo", "oliven", "kapers", "tahin", "gnocchi")),
    ("pantry", ("panko", "rispapir", "ramen", "sriracha", "tacoskal", "sesamfrø", "vandkastanj")),
    ("pantry", ("smørbønne", "hvide bønner", "kidneybønne", "sorte bønner", "brune bønner")),
    ("bakery", ("burgerbolle", "ciabatta")),
    ("meat_fish", ("hamburgerryg", "hønsebryst", "hønsekød", "andebryst", "andelår", "lammek")),
    ("meat_fish", ("svinenakke", "revelsben", "spareribs", "chorizo", "salami", "pepperoni")),
    ("meat_fish", ("pancetta", "prosciutto")),
    ("produce", ("rucola", "vandmelon", "hakket persille", "hakket løg", "hakket hvidløg")),
    ("meat_fish", ("kødboller", "fiskekage", "hakkebøf", "bøffer", "oksebøf", "musling")),
    ("pantry", ("tun i vand", "tun i olie", "tun i tomat", "kikærter", "chilisauce")),
    ("pantry", ("sweet chili", "tomatsauce", "kyllingebouillon", "kyllingefond", "fiskesauce")),
    ("pantry", ("jordnøddesmør", "peanutsmør", "peanut butter")),
    ("pantry", ("bouillon", "kalvefond", "oksefond", "andefond", "grøntsagsfond", "hønsefond")),
    ("pantry", ("ketchup", "kartoffelmel", "majsstivelse", "majsmel", "majskiks", "chips")),
    ("pantry", ("chiliflager", "chilipulver", "chiliolie", "stegeolie", "vineddike")),
    ("pantry", ("ristede løg", "soltørrede", "syltede", "kakaopulver", "chokolade", "chocolate")),
    ("dairy", ("stegemargarine",)),
    ("dairy", ("kaffefløde", "fraîche", "koldskål", "æggeblomme", "æggehvide")),
    ("drinks", ("æblemost", "hvidvin", "rødvin")),
)


_CHOPPED = frozenset(collapse(w) for w in ("hakket", "finthakket", "grofthakket", "chopped"))
_DRIED = frozenset(collapse(w) for w in ("tørret", "tørrede", "stødt", "stødte", "dried"))
_YEAST = {collapse("gær"): "dairy", collapse("tørgær"): "pantry"}


def classify(name: str) -> str:
    """Hvilken afdeling en vare hører til. ``other`` hvis det er uvist."""
    text = collapse(name)
    if not text:
        return OTHER
    words = text.split()
    if len(words) > 1 and words[0] in _CHOPPED:  # "hakket dild" er dild, ikke kød
        rest = classify(" ".join(words[1:]))
        if rest in ("produce", "pantry") and "tomat" not in text:
            return rest
    if text in _YEAST:
        return _YEAST[text]
    if len(words) > 1 and words[0] in _DRIED:  # "tørret timian" står ved krydderierne
        rest = classify(" ".join(words[1:]))
        return "pantry" if rest in ("produce", OTHER) else rest
    for aisle, phrases in _FIRST:
        if any(collapse(p) in text for p in phrases) and not re.search(r"\bfro[sz]", text):
            return aisle
    # "hakkede tomater", "kokosmælk" og alt på dåse er tørvarer, selv om ordet ligner noget andet.
    for phrase in (
        "hakkede tomater",
        "hakket tomat",
        "tomat pure",
        "flåede tomater",
        "tomatpuré",
        "kokosmælk",
        "coconut milk",
        "dåse",
        "canned",
        "konserves",
    ):
        if collapse(phrase) in text:
            return "pantry"
    for aisle, hints in _HINTS:
        for hint in hints:
            flat = collapse(hint)
            if " " in flat:
                if flat in text:
                    return aisle
                continue
            if any(_hint_in_word(flat, word) for word in words):
                return aisle
    return OTHER


def parse_order(text: str | Iterable[str] | None) -> tuple[str, ...]:
    """Læs en rækkefølge som tekst, fx "frugt og grønt, brød, kød". Ukendte ord springes over, og
    afdelinger, der ikke er nævnt, kommer til sidst i standardrækkefølgen."""
    if text is None:
        return DEFAULT_ORDER
    parts = text.replace(";", ",").split(",") if isinstance(text, str) else list(text)
    lookup: dict[str, str] = {}
    for aisle in DEFAULT_ORDER:
        lookup[aisle] = aisle
        for names in NAMES.values():
            lookup[collapse(names[aisle])] = aisle
        for alias in _ALIASES.get(aisle, ()):
            lookup[collapse(alias)] = aisle
    order: list[str] = []
    for part in parts:
        aisle = lookup.get(collapse(str(part)))
        if aisle and aisle not in order:
            order.append(aisle)
    if not order:
        return DEFAULT_ORDER
    order.extend(a for a in DEFAULT_ORDER if a not in order)
    return tuple(order)


def format_order(order: Iterable[str], language: str = "da") -> str:
    """Rækkefølgen som tekst til indstillingerne."""
    names = NAMES.get(language) or NAMES["da"]
    return ", ".join(names[a] for a in order if a in names)


def position(aisle: str, order: tuple[str, ...]) -> int:
    try:
        return order.index(aisle)
    except ValueError:
        return len(order)
