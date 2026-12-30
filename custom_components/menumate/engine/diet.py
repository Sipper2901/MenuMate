"""Kostønsker: hvad AI'en bliver bedt om, og hvad koden selv kontrollerer bagefter.

Vegetarisk, vegansk og uden svinekød kan koden kontrollere ud fra ingredienserne, så en ret
med kød bliver afvist, selv om AI'en glemmer det. Glutenfrit og laktosefrit får samme strenge
tjek som en allergi. Fedtfattigt, højt protein og kulhydratfattigt kan kun AI'en bedes om, for det
kan ikke afgøres sikkert af navne.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum

from .ai_output import Dish
from .allergy import allergen_in
from .i18n import msg


class Diet(StrEnum):
    KID_FRIENDLY = "kid_friendly"
    LOW_FAT = "low_fat"
    HIGH_PROTEIN = "high_protein"
    LOW_CARB = "low_carb"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    GLUTEN_FREE = "gluten_free"
    LACTOSE_FREE = "lactose_free"
    NO_PORK = "no_pork"
    ONE_POT = "one_pot"
    EXTRA_VEG = "extra_veg"


class Spice(StrEnum):
    """Hvor krydret maden må være."""

    NONE = "none"
    MILD = "mild"
    MEDIUM = "medium"
    HOT = "hot"
    VERY_HOT = "very_hot"


# Kostvalg, der tjekkes lige så strengt som en allergi
_STRICT = {Diet.GLUTEN_FREE: "gluten", Diet.LACTOSE_FREE: "lactose"}
_SPICY = (Spice.MEDIUM, Spice.HOT, Spice.VERY_HOT)

# Stammer, der findes hvor som helst i et ord (fx "kylling" i "kyllingebryst").
_MEAT = (
    "kylling", "kalkun", "okse", "svine", "gris", "kalv", "lamme", "bacon", "skinke", "pølse",
    "medister", "frikadelle", "flæsk", "salami", "pepperoni", "chorizo", "leverpostej",
    "hakkebøf", "mørbrad", "culotte", "entrecote", "ribben", "kotelet", "schnitzel", "vildt",
    "hjort", "fasan", "kanin", "andebryst", "andelår", "leverpate", "hønsebouillon", "hønsefond",
    "hønsebryst", "hønsekød", "oksebouillon", "oksefond", "kødboller", "kødsovs", "kødpølse",
    "bøf", "andefedt", "andefond", "andelever", "gelatine", "husblas", "pancetta", "prosciutto",
    "serrano", "spareribs", "revelsben", "nakkefilet", "steak", "pastrami", "bresaola", "nduja",
    "guanciale", "mortadella", "coppa", "tournedos", "cuvette", "hamburgerryg", "karbonade",
    "nakkesteg", "kamsteg", "andesteg", "gåsesteg", "gåsebryst", "roastbeef", "brisket",
    "vagtler", "perlehøne", "poussin", "rådyr", "dådyr", "krondyr", "hønsefrik", "marvben",
    "vildsvin", "ribeye", "oxtail", "cervelat", "vagtel", "rensdyr", "kænguru", "struds",
    "bratwurst", "frankfurter", "fedtegrever", "kråse", "kødfars", "farsbrød", "jamon", "andouille",
    "cabanossi", "kabanos", "striploin", "fjerkræ", "porchetta", "culatello", "kassler",
    "carnitas",
)  # fmt: skip
_FISH = (
    "fisk", "laks", "torsk", "rødspætte", "makrel", "sild", "reje", "krebs", "hummer",
    "musling", "østers", "blæksprutte", "ansjos", "anchovis", "skaldyr", "kaviar", "sardin",
    "ørred", "hellefisk", "tunfisk", "krabbe", "surimi", "scampi", "havtaske", "kuller", "havbars",
    "havaborre", "pighvar", "kulmule", "brosme", "jomfruhummer", "sardel", "sejfilet", "mørksej",
    "helleflynder", "stenbider", "pangasius", "tilapia", "slethvar", "rødtunge", "søtunge",
    "langust", "calamari", "bonito", "dashi", "worcester", "gedde", "aborre", "sandart",
    "hvilling", "brisling", "dorade", "knurhane", "tunsalat", "tunmousse", "vinbjergsnegl",
    "caesardressing", "escargot",
)  # fmt: skip
_PORK = (
    "svine", "gris", "bacon", "skinke", "flæsk", "medister", "pølse", "hamburgerryg",
    "leverpostej", "spegepølse", "ribben", "chorizo", "salami", "pepperoni", "pancetta",
    "prosciutto", "serrano", "spareribs", "revelsben", "nakkefilet", "nduja", "guanciale",
    "mortadella", "coppa", "kotelet", "karbonade", "mørbradbøf", "nakkesteg", "kamsteg",
    "fedtegrever", "vildsvin", "mørbrad", "schnitzel", "bratwurst", "frankfurter", "jamon",
    "andouille", "cabanossi", "kabanos", "porchetta", "culatello", "kassler", "carnitas",
    "gelatine", "husblas", "cervelat",
)  # fmt: skip
_DAIRY_EGG = (
    "mælk", "fløde", "smør", "yoghurt", "skyr", "kvark", "parmesan", "mozzarella", "feta",
    "cheddar", "ricotta", "mascarpone", "fraiche", "ægge", "ægg", "honning", "kærnemælk",
    "gedeost", "flødeost", "revet ost", "friskost", "skimmel", "gorgonzola", "camembert",
    "halloumi", "pecorino", "manchego", "gruyere", "gruyère", "emmental", "burrata", "paneer",
    "havarti", "danbo", "gouda", "philadelphia", "tzatziki", "koldskål", "mayo", "remoulade",
    "bearnaise", "hollandaise", "vaniljeis", "marengs", "vallepulver", "valleprotein", "kefir",
    "labne", "quark", "kasein", "edamer", "raclette", "danablu", "fromage", "brioche", "kærgården",
    "lurpak", "cheasy", "custard", "cremefine", "bechamel", "béchamel", "panna", "taleggio",
    "stilton", "appenzeller", "esrom", "roquefort", "provolone", "pesto", "aioli", "ægnud",
    "béarnaise", "tiramisu",
)  # fmt: skip

# Skal stå som et helt ord eller være enden på et sammensat ord (fx "svinekød", "hønseæg").
_MEAT_TAIL = ("kød",)
_MEAT_EXACT = (
    "and", "ænder", "gås", "gæs", "lam", "høne", "høns", "lever", "fars", "kebab", "shawarma",
    "gyros", "beef", "pork", "due", "duer", "hare", "elg", "tunge", "nyrer", "lardo", "spæk",
    "sylte", "speck", "fuet", "marv", "hotdog", "hotdogs",
)  # fmt: skip
_FISH_EXACT = ("sej", "tun", "ål", "ising", "skrubbe", "skrubber", "havkat", "multe", "lubbe")
_FISH_TAIL = ("rogn",)
_PORK_EXACT = ("pork", "lardo", "spæk", "svin", "sylte", "speck", "fuet")
_DAIRY_EXACT = (
    "æg",
    "ost",
    "brie",
    "ghee",
    "ymer",
    "valle",
    "a38",
    "is",
    "latte",
    "grana",
    "comté",
)
_DAIRY_TAIL = ("æg",)
# Ord, der ligger inde i et grønt ord: "tørrede tomater" er ikke ørred, og grissini er ikke gris.
_HIDDEN = re.compile(r"tørred|østershat|grissini")
# "Kyllingepølser" og "kalkunbacon" er ikke svinekød.
_PIG = ("svine", "gris", "flæsk")
_OTHER_MEAT = ("kylling", "kalkun", "okse", "kalve", "lamme", "hønse", "fiske", "vildt")
# En kotelet og en karbonade er svinekød, medmindre der står andet.
_CHOP = ("kotelet", "karbonade", "mørbrad", "schnitzel")
_OTHER_CHOP = ("lam", "kalv", "okse", "vildt", "hjort", "rådyr", "kylling", "kalkun", "fisk")
_NOT_DAIRY = ("smørbønne", "honningmelon", "kakaosmør")
_NOT_CHEESE = ("frost", "kost", "rost", "post", "most", "lost", "cost")
_PLANT = (
    "kokos", "havre", "soja", "mandel", "ris", "plante", "vegansk", "vegan", "cashew", "nød",
    "peanut", "jordnød", "sesam", "solsikke", "tahin", "vegetar",
)  # fmt: skip
# Navne, der lyder som kød, men er grønne ("bønnebøf", "linsefrikadeller", "vegetarpølse").
_VEG_PREFIX = (
    "vegetar", "vegan", "bønne", "linse", "grøntsag", "gulerod", "soja", "soya", "svampe",
    "kikærte", "tofu", "falafel", "blomkål", "aubergine", "squash", "kartoffel",
    "rødbede", "champignon", "portobello", "quorn", "plante", "kokos", "peanut", "mandel",
)  # fmt: skip


_VEG_WORDS = ("vegetar", "vegan", "veggie", "plantebaser", "kødfri")
_VEGAN_WORDS = ("vegan", "plantebaser", "mælkefri", "ægfri")


# Engelske ord (hele ord, evt. i flertal). Bruges, når menuen er på engelsk.
def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


_EN_MEAT = _words(
    "chicken turkey beef pork veal lamb mutton bacon ham sausage meatball meatballs salami "
    "pepperoni chorizo steak ribs rib cutlet schnitzel venison rabbit duck goose mince minced "
    "burger patty prosciutto pancetta meat liver gammon sirloin ribeye brisket oxtail gelatin "
    "gelatine lard spareribs pastrami frankfurter bratwurst wiener hotdog dog chuck tenderloin "
    "lardon speck pâté pate quail pheasant kebab suet tallow elk bison bone kielbasa andouille "
    "mortadella guanciale coppa jamon nduja"
)
_EN_FISH = _words(
    "fish salmon cod plaice mackerel herring shrimp prawn crab lobster mussel oyster squid "
    "surimi scampi monkfish hake turbot calamari "
    "anchovy anchovies tuna sardine trout halibut haddock pollock seafood shellfish caviar "
    "scallop clam octopus sole bass seabass tilapia pangasius bream perch eel crayfish langoustine "
    "cuttlefish snail escargot dashi bonito roe worcestershire"
)
_EN_PORK = _words(
    "pork bacon ham sausage gammon prosciutto pancetta chorizo salami pepperoni spareribs lard "
    "rib hotdog dog frankfurter bratwurst wiener lardon speck guanciale mortadella coppa jamon "
    "nduja crackling kielbasa andouille gelatin gelatine"
)
_EN_DAIRY_EGG = _words(
    "milk cream butter yoghurt yogurt cheese egg eggs honey parmesan mozzarella feta cheddar "
    "ricotta mascarpone buttermilk skyr quark brie halloumi gouda camembert mayonnaise mayo "
    "fraiche fraîche ghee custard pesto aioli gruyere gruyère pecorino manchego paneer whey "
    "casein kefir tzatziki emmental provolone brioche gorgonzola stilton roquefort curd burrata "
    "hollandaise edam comté"
)
# "Beef ribs" og "turkey bacon" er ikke svinekød.
_EN_OTHER_MEAT = _words("beef chicken turkey lamb veal venison duck fish short")
# "Burger buns" og "hot dog buns" er brød: ordet tæller kun, når det står sidst.
_EN_LAST = _words("burger burgers dog dogs")
# Ord, der viser, at varen er plantebaseret ("coconut milk", "peanut butter", "bean burger").
_EN_PLANT = _words(
    "vegan vegetarian veggie plant-based coconut oat oats soy soya almond peanut cashew nut nuts "
    "bean beans lentil lentils chickpea chickpeas tofu tempeh mushroom mushrooms vegetable "
    "vegetables seitan quorn cocoa sesame sunflower"
)

_WORD = re.compile(r"[a-zæøåéèüâîñó-]+", re.IGNORECASE)


def _tokens(text: str) -> list[str]:
    return [_HIDDEN.sub("", t.lower()) for t in _WORD.findall(text)]


def _has(token: str, stems: tuple[str, ...], tails: tuple[str, ...] = ()) -> bool:
    if any(stem in token for stem in stems):
        return True
    return any(token == tail or token.endswith(tail) for tail in tails)


def _cheese(token: str) -> bool:
    if token == "ost" or token.startswith("oste"):
        return True
    return token.endswith("ost") and not token.endswith(_NOT_CHEESE)


def _plant_based(token: str, previous: str) -> bool:
    """ "vegetariske frikadeller", "linsepølser" og "lasagne uden kød"."""
    return token.startswith(_VEG_PREFIX) or previous.startswith(_VEG_WORDS) or previous == "uden"


def _text_has_meat(tokens: Iterable[str]) -> str | None:
    before = ""
    for token in tokens:
        previous, before = before, token
        if "tomat" in token or _plant_based(token, previous):
            continue
        if token in _MEAT_EXACT or _has(token, _MEAT, _MEAT_TAIL):
            return token
    return None


def _text_has_fish(tokens: Iterable[str]) -> str | None:
    before = ""
    for token in tokens:
        previous, before = before, token
        if _plant_based(token, previous):
            continue
        if token in _FISH_EXACT or _has(token, _FISH, _FISH_TAIL):
            return token
    return None


def _text_has_pork(tokens: list[str]) -> str | None:
    before = ""
    for token in tokens:
        previous, before = before, token
        if token == "fars" and previous == "blandet":  # gris og kalv
            return "blandet fars"
        chop = any(x in token for x in _CHOP)
        if chop and any(x in " ".join(tokens) for x in _OTHER_CHOP):
            continue
        other = token.startswith(_OTHER_MEAT) and not any(x in token for x in _PIG)
        if other or _plant_based(token, previous):
            continue
        if token in _PORK_EXACT or _has(token, _PORK):
            return token
    return None


def _text_has_dairy_egg(tokens: list[str]) -> str | None:
    before = ""
    for token in tokens:
        previous, before = before, token
        if token.startswith((*_PLANT, *_NOT_DAIRY)):
            continue  # fx kokosmælk, havredrik, peanutsmør
        if previous.startswith(_VEGAN_WORDS) or previous == "uden":
            continue  # "vegansk smør" og "plantebaseret fløde"
        if token == "pasta" and previous == "frisk":  # lavet med æg
            return "frisk pasta"
        if token in _DAIRY_EXACT or _cheese(token) or _has(token, _DAIRY_EGG, _DAIRY_TAIL):
            return token
    return None


def _en_hit(tokens: list[str], words: frozenset[str]) -> str | None:
    """Første engelske ord i ``words`` (også i flertal), hvis navnet ikke er plantebaseret."""
    if any(t in _EN_PLANT for t in tokens):
        return None
    for i, token in enumerate(tokens):
        if token in _EN_LAST and i < len(tokens) - 1:
            continue
        if token in words or token.rstrip("s") in words:
            return token
    return None


def _check_danish(tokens: list[str], wanted: set[Diet]) -> tuple[str, str] | None:
    if Diet.VEGETARIAN in wanted or Diet.VEGAN in wanted:
        found = _text_has_meat(tokens) or _text_has_fish(tokens)
        if found:
            return "diet_not_vegetarian", found
    if Diet.VEGAN in wanted:
        found = _text_has_dairy_egg(tokens)
        if found:
            return "diet_not_vegan", found
    if Diet.NO_PORK in wanted:
        found = _text_has_pork(tokens)
        if found:
            return "diet_has_pork", found
    return None


def _check_english(tokens: list[str], wanted: set[Diet]) -> tuple[str, str] | None:
    if Diet.VEGETARIAN in wanted or Diet.VEGAN in wanted:
        found = _en_hit(tokens, _EN_MEAT) or _en_hit(tokens, _EN_FISH)
        if found:
            return "diet_not_vegetarian", found
    if Diet.VEGAN in wanted:
        found = _en_hit(tokens, _EN_DAIRY_EGG)
        if found:
            return "diet_not_vegan", found
    if Diet.NO_PORK in wanted:
        own = [t for i, t in enumerate(tokens) if i == 0 or tokens[i - 1] not in _EN_OTHER_MEAT]
        found = _en_hit(own, _EN_PORK)
        if found:
            return "diet_has_pork", found
    return None


def violation(dish: Dish, diets: Iterable[Diet | str], language: str = "da") -> str | None:
    """Hvorfor retten ikke passer til kostønskerne, eller ``None`` hvis den gør.

    Er menuen på engelsk, kontrolleres de engelske navne med engelske ord og de danske navne
    (``name_da``) med danske, så en fejl i det ene sprog ikke slipper igennem.
    """
    wanted = {Diet(d) for d in diets}
    for choice, allergen in _STRICT.items():
        if choice in wanted and (hit := allergen_in(dish, (allergen,))):
            return msg(language, f"diet_has_{allergen}", word=hit[1])
    if not wanted & {Diet.VEGETARIAN, Diet.VEGAN, Diet.NO_PORK}:
        return None
    checks: list[tuple[str, str]] = [("name", dish.name)]
    for ingredient in dish.ingredients:
        checks.append(("name", ingredient.name))
        if ingredient.name_da:
            checks.append(("da", ingredient.name_da))
    for kind, text in checks:
        tokens = _tokens(text)
        english = language == "en" and kind == "name"
        hit = _check_english(tokens, wanted) if english else _check_danish(tokens, wanted)
        if hit:
            return msg(language, hit[0], word=hit[1])
    return None


def prompt_lines(
    diets: Iterable[Diet | str],
    spice: Spice | str = Spice.NONE,
    *,
    has_children: bool = False,
    language: str = "da",
) -> list[str]:
    """Linjer til prompten om kost og krydderi."""
    lines = [msg(language, f"diet_{Diet(d).value}") for d in diets]
    level = Spice(spice)
    lines.append(msg(language, f"spice_{level.value}"))
    if has_children and level in _SPICY:
        lines.append(msg(language, "spice_kids"))
    return lines


def valid_diets(values: Iterable[str]) -> tuple[str, ...]:
    """Kun kendte kostvalg, uden dubletter og i fast rækkefølge."""
    wanted = {str(v) for v in values}
    return tuple(d.value for d in Diet if d.value in wanted)


def valid_spice(value: str | None) -> str:
    try:
        return Spice(value or Spice.NONE).value
    except ValueError:
        return Spice.NONE.value
