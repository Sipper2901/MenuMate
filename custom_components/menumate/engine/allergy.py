"""Allergier: det, en ret aldrig må indeholde.

"Undgå" er en smagssag. En allergi er en spærring: retten bliver afvist, uanset om den kommer fra
AI'en, jeres egne opskrifter eller en ændring af en ret. Navn, ingredienser, beskrivelse og trin
læses, og er der tvivl, bliver retten afvist.

Koden kan kun læse det, der står i opskriften. Den kan ikke se, hvad der er i en færdigvare, eller
om noget indeholder spor. Derfor skal varedeklarationen altid læses."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

from .ai_output import Dish
from .avoid import EXCLUDE, GROUPS
from .i18n import msg
from .ingredients import normalise_name

MAX_PER_PERSON = 20
MAX_NAME = 40

# De 14 allergener, der skal fremhæves på varer i EU, og laktose, som mange spørger om.
ALLERGENS: dict[str, tuple[str, str]] = {
    "milk": ("mælk", "milk"),
    "lactose": ("laktose", "lactose"),
    "gluten": ("gluten", "gluten"),
    "egg": ("æg", "egg"),
    "nuts": ("nødder", "tree nuts"),
    "peanut": ("peanuts", "peanuts"),
    "fish": ("fisk", "fish"),
    "shellfish": ("krebsdyr", "crustaceans"),
    "molluscs": ("bløddyr", "molluscs"),
    "soy": ("soja", "soy"),
    "sesame": ("sesam", "sesame"),
    "celery": ("selleri", "celery"),
    "mustard": ("sennep", "mustard"),
    "sulphite": ("sulfitter", "sulphites"),
    "lupin": ("lupin", "lupin"),
}

# Det, man selv kan finde på at skrive -> listen ovenfor
_ALIASES: dict[str, tuple[str, ...]] = {
    "milk": ("mælk", "mælkeprotein", "komælk", "komælksprotein", "milk", "dairy", "mælkeprodukter"),
    "lactose": ("laktose", "lactose", "laktoseintolerance"),
    "gluten": ("gluten", "hvede", "cøliaki", "wheat", "coeliac", "celiac", "korn med gluten"),
    "egg": ("æg", "egg", "eggs", "hønseæg"),
    "nuts": ("nødder", "nød", "trænødder", "nuts", "tree nuts", "mandler", "hasselnødder"),
    "peanut": ("peanut", "peanuts", "jordnød", "jordnødder", "peanutter"),
    "fish": ("fisk", "fish"),
    "shellfish": ("krebsdyr", "rejer", "crustaceans", "shrimp", "krabbe"),
    "molluscs": ("bløddyr", "muslinger", "molluscs", "blæksprutte", "mussels"),
    "soy": ("soja", "soya", "soy", "sojabønner"),
    "sesame": ("sesam", "sesamfrø", "sesame"),
    "celery": ("selleri", "celery", "bladselleri", "knoldselleri"),
    "mustard": ("sennep", "mustard"),
    "sulphite": ("sulfitter", "sulfit", "sulphites", "sulfites"),
    "lupin": ("lupin", "lupiner"),
}
# "Skaldyr" er to slags i loven, så begge spærres.
_BOTH = {"skaldyr": ("shellfish", "molluscs"), "seafood": ("fish", "shellfish", "molluscs")}

_DAIRY = (
    "mælk", "fløde", "smør", "yoghurt", "yogurt", "skyr", "kvark", "parmesan", "mozzarella",
    "feta", "cheddar", "ricotta", "mascarpone", "fraiche", "halloumi", "burrata", "camembert",
    "gouda", "havarti", "danbo", "emmentaler", "gruyere", "gruyère", "pecorino", "manchego",
    "gorgonzola", "roquefort", "skimmelost", "ghee", "valle", "kasein", "casein", "laktose",
    "lactose", "bechamel", "béchamel", "mornay", "hollandaise", "bearnaise", "pesto", "tzatziki",
    "paneer", "friskost", "gammelost", "blåskimmel", "koldskål",
    "panna cotta", "risalamande", "vaniljeis", "softice", "nutella", "nougat", "milk",
    "cream", "butter", "cheese", "whey", "custard", "grana padano", "taleggio", "provolone",
    "stracciatella", "kærnemælk", "ymer", "crème", "raita", "tzaziki", "philadelphia",
    "kefir", "labne", "quark", "kvarg", "fromage", "cappuccino", "dulce de leche", "queso",
    "appenzeller", "edamer", "tilsiter", "boursin", "raclette", "esrom", "mozarella", "mascapone",
    "vaniljecreme", "kagecreme", "bagecreme", "cremefine", "iscreme", "karamelsauce",
    "caramel sauce", "kulfi", "ayran", "stilton", "asiago", "jarlsberg", "västerbotten",
    "ranchdressing", "ranch dressing", "half and half", "parmigiano", "reblochon", "port salut",
    "danablu", "mimolette", "scamorza", "caciotta", "fontina", "wensleydale", "cotija",
    "béarnaise", "proteinpulver", "protein powder", "lurpak", "kærgården", "tiramisu",
    "creme brulee", "brûlée",
)  # fmt: skip

_DAIRY_WORDS = ("latte", "lassi", "grana", "comté", "comte")

# allergen -> (dele af ord, hele ord, sidst i et ord)
_WORDS: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    "milk": (_DAIRY, ("ost", "brie", "a38", *_DAIRY_WORDS), ("ost", "osten")),
    "lactose": (_DAIRY, ("ost", "brie", "a38", *_DAIRY_WORDS), ("ost", "osten")),
    "gluten": (
        (
            "hvede", "brød", "pasta", "spaghetti", "penne", "lasagne", "makaroni", "macaroni",
            "fusilli", "tagliatelle", "fettuccine", "linguine", "pappardelle", "rigatoni",
            "farfalle", "cannelloni", "ravioli", "tortellini", "gnocchi", "orzo", "nudler",
            "noodle", "udon", "ramen", "spelt", "durum", "bulgur", "couscous", "semulje",
            "semolina", "tortilla", "croutoner", "crouton", "croissant", "baguette", "focaccia",
            "ciabatta", "brioche", "filodej", "seitan", "panko", "havre", "sojasauce",
            "sojasovs", "soyasauce", "soy sauce", "soya sauce", "wheat", "bread", "barley",
            "breadcrumb", "byggryn", "perlebyg", "bygmel", "rugmel", "rugkerne",
            "kiks", "cracker", "tærtebund", "pizzabund", "burgerbolle", "melbolle", "teriyaki",
            "hoisin", "vaffel", "pandekage", "pancake", "waffle", "pastry", "gluten", "triticale",
            "müsli", "muesli", "granola", "cornflakes", "matzo", "matza", "vermicelli",
            "bucatini", "conchigli", "ditali", "mafald", "capellini", "strozzapreti", "casarecce",
            "orecchiette", "maniche", "trofie", "paccheri", "tagliolini", "manicotti",
            "campanelle", "cavatappi", "cavatelli", "gemelli", "fregola", "phyllo", "wonton",
            "gyoza", "dumpling", "forårsrulleplade", "forårsrulledej", "grissini", "chapati",
            "freekeh", "bagel", "cookies", "brownie", "lagkagebund", "kagebund", "kringle",
            "crostini", "bruschetta", "crepe", "crêpe", "tempura", "chow mein",
            "spätzle", "spaetzle", "einkorn", "enkorn", "svedjerug", "ketjap", "kecap",
            "malteddike", "maltekstrakt",
            "maltsirup", "maltøl", "vafler", "pretzel", "tvebak", "yakisoba", "gochujang",
            "østerssauce", "oyster sauce",
        ),
        (
            "mel", "melet", "rasp", "rug", "byg", "øl", "emmer", "beer", "flour", "rye",
            "oat", "oats", "malt", "dough", "pita", "naan", "boller", "bolle", "bun",
            "buns", "farro", "kamut", "wrap",
            "wraps", "toast", "sandwich", "mie", "soba", "filo", "flute", "flutes", "roti",
            "porter",
        ),
        ("mel", "dej", "rasp", "boller"),
    ),
    "egg": (
        (
            "mayonnaise", "mayo", "remoulade", "aioli", "marengs", "meringue",
            "hollandaise", "bearnaise", "omelet", "pandekage", "pancake", "carbonara", "frittata",
            "tartarsauce", "tartare sauce", "tartar sauce", "majonæse", "majonnaise", "brioche",
            "tiramisu", "brulee", "brûlée", "custard", "citronfromage", "lemon curd", "lemoncurd",
            "anglaise", "albumin", "spätzle", "spaetzle", "béarnaise", "caesardressing",
            "caesar dressing", "ranchdressing", "ranch dressing", "vaniljecreme", "kagecreme",
            "zabaglione", "sabayon", "eggnog", "kransekage", "frisk pasta", "fresh pasta",
        ),
        ("egg", "eggs", "quiche", "macaron", "macarons"),
        (),  # "æg" er i så mange andre ord ("læg", "vægt"), at det har sin egen regel
    ),
    "nuts": (
        (
            "nød", "mandel", "mandler", "marcipan", "marzipan", "cashew", "pekan", "pecan",
            "pistacie", "pistachio", "macadamia", "nougat", "nutella", "pesto", "amaretti",
            "amaretto", "frangipane", "praline", "almond", "walnut", "hazelnut", "brazil nut",
            "pinjekerne", "pine nut", "dukkah", "mazarin", "baklava",
            "gianduja", "romesco", "kransekage", "müsli", "muesli", "granola", "turron", "turrón",
        ),
        ("nut", "nuts", "macaron", "macarons"),
        (),
    ),
    "peanut": (("peanut", "jordnød", "groundnut", "satay", "saté", "sate sauce", "mixed nuts",
                "monkey nut",
                "blandede nødder", "nøddeblanding", "arachis"), (), ()),
    "fish": (
        (
            "fisk", "laks", "torsk", "rødspætte", "makrel", "sardin", "ansjos", "ørred",
            "hellefisk", "kuller", "havtaske", "havbars", "havaborre", "pighvar", "kulmule",
            "brosme", "pangasius", "tilapia", "kaviar", "stenbider", "tunfisk", "fish", "salmon",
            "plaice", "mackerel", "herring", "anchov", "tuna", "trout", "halibut", "haddock",
            "pollock", "caviar", "monkfish", "turbot", "worcester", "caesardressing", "surimi",
            "caesar dressing", "dashi", "bonito", "nuoc mam", "sushi", "sildefilet", "skrubbe",
            "søtunge", "rødtunge", "ålefilet", "tungefilet", "tunsteak", "tunbøf", "tunsalat",
            "tunmousse",
            "nam pla", "helleflynder", "sejfilet", "havkat", "aborre", "gedde", "sandart",
            "skærising", "snapper", "seabass", "seabream", "dorade", "guldbrasen", "brisling",
            "grouper", "mahi", "knurhane", "barramundi", "hvilling", "sardel", "matjes",
            "rollmops", "bottarga", "tapenade", "kimchi", "bouillabaisse", "langefilet",
        ),
        ("sej", "tun", "sild", "ål", "cod", "sole", "hake", "bass", "bakskuld", "rogn", "ising",
         "multe", "bream", "kipper", "kippers", "sprat", "eel", "eels", "pike", "perch", "rokke"),
        ("sej", "tun", "sild", "rogn"),
    ),
    "shellfish": (
        (
            "reje", "krabbe", "hummer", "scampi", "languster", "shrimp", "prawn", "lobster",
            "crayfish", "surimi", "krebsehale", "belacan", "skaldyr", "shellfish", "seafood",
            "langoust", "gambas", "kammerjomfru", "camaron", "crabmeat", "crabstick",
            "kimchi", "bouillabaisse", "xo sauce",
        ),
        ("krebs", "crab", "crabs", "krill"),
        (),
    ),
    "molluscs": (
        (
            "musling", "blæksprutte", "squid", "octopus", "mussel", "oyster", "østers", "scallop",
            "vongole", "escargot", "vinbjergsnegl", "calamar", "skaldyr", "shellfish", "seafood",
            "cuttlefish", "abalone", "bouillabaisse",
        ),
        ("clam", "clams", "østers", "snail", "snails", "conch", "cockle", "cockles", "sepia"),
        (),
    ),
    "soy": (
        (
            "soja", "soya", "tofu", "edamame", "tempeh", "tamari", "teriyaki", "hoisin", "ponzu",
            "soy sauce", "soybean", "miso", "gochujang", "doubanjiang", "doenjang", "yakisoba",
            "ketjap", "kecap", "bønnesauce", "black bean sauce", "sukiyaki", "aburaage", "shoyu",
            "østerssauce", "oyster sauce", "lecithin",
        ),
        ("soy", "natto", "yuba"),
        (),
    ),
    "sesame": (
        ("sesam", "tahin", "hummus", "houmous", "halva", "zaatar", "za'atar", "gomasio", "dukkah",
         "furikake", "ganoush", "shichimi", "togarashi", "zatar", "houmus", "bagel"),
        ("humus",),
        (),
    ),
    # Bouillon og fond er næsten altid kogt på selleri.
    "celery": (
        ("selleri", "celery", "celeriac", "bouillon", "mirepoix", "waldorf", "suppevisk",
         "suppeterning"),
        ("suppeurter", "fond", "fonden", "stock", "broth"),
        ("fond",),
    ),
    "mustard": (("sennep", "mustard", "dijon", "remoulade", "piccalilli", "mostarda",
                 "mayonnaise", "mayo", "majonæse", "majonnaise", "vinaigrette",
                 "fransk dressing"), (), ()),
    "sulphite": (
        (
            "hvidvin", "rødvin", "vineddike", "balsamic", "portvin", "sherry", "champagne",
            "prosecco", "madeira", "marsala", "tørrede abrikoser", "tørret frugt", "rosin",
            "raisin", "dried fruit", "sultana", "wine", "sulfit", "sulphite", "sulfite",
            "tørrede figner", "tørrede tranebær", "tørrede dadler", "svesk", "dried apricot",
            "dried cranberr", "dried fig", "dried date", "prunes", "vermouth", "vermut",
            "sauternes", "cremant", "crémant", "cidereddike",
        ),
        ("vin", "vinen", "cider", "cava"),
        (),
    ),
    "lupin": (("lupin",), (), ()),
}  # fmt: skip

# Ord, der ligner, men er noget andet
_PLANT_MILK = (
    "kokos", "havre", "soja", "soya", "mandel", "rismælk", "risfløde", "risdrik",
    "cashew", "ærte", "hampe", "plante",
    "vegansk", "vegan", "peanut", "jordnød", "nødde", "hasselnød", "sesam", "kakaosmør", "oat",
    "almond", "coconut", "smørbønne", "mælkebøtte", "butternut", "butterbean", "æblesmør",
)  # fmt: skip
_NOT: dict[str, tuple[str, ...]] = {
    "gluten": (
        "boghvede", "majs", "rismel", "risnud", "risvermicelli", "glasnud", "kartoffelmel",
        "mandelmel",
        "kikærtemel", "kokosmel", "tapiokamel", "quinoamel", "karamel", "tomatpasta",
        "chilipasta", "karrypasta", "misopasta", "sesampasta", "peberpasta", "paprikapasta",
        "kødbolle", "fiskebolle", "antipasta", "sukkerbrød", "linsepasta", "buckwheat",
    ),
    "egg": ("eggplant", "veggie"),
    "nuts": ("jordnød", "muskatnød", "kokosnød", "nødven", "nødt", "nødig", "fornød", "doughnut",
             "tigernød"),
    "molluscs": ("østershat",),
    "fish": ("tørred", "skrubbed"),  # "soltørrede tomater" er ikke ørred
}  # fmt: skip
# Dem, man bruger i stedet: står "majsmel" i ingredienserne, må der stå "mel" i trinene.
_INSTEAD = {
    "gluten": (
        "boghvede", "majs", "rismel", "risnud", "risvermicelli", "glasnud", "kartoffelmel",
        "mandelmel",
        "kikærtemel", "kokosmel", "tapiokamel", "quinoamel", "linsepasta", "buckwheat",
    ),
    "milk": _PLANT_MILK,
    "lactose": _PLANT_MILK,
}  # fmt: skip
_EGG = re.compile(
    r"^æg(?!te|t\b|thed)|(?:hønse|vagtel|spejl|røre?|smile|blød|kogte?|ande|gåse|skrabe)æg"
    r"|(?<![lvksit])æg(?:get|gene|gens|s)?$"
)
_NOT_DAIRY = frozenset(
    {"smøre", "smøres", "smøring", "smurt", "creamy", "buttery", "milky", "butterfly", "buttered"}
)
# Ting uden for de 14, som folk skriver med ét ord
_GROUPS = {
    "citrus": ("citron", "lime", "appelsin", "mandarin", "klementin", "grapefrugt", "lemon",
               "orange", "citrus"),
    "bælgfrugter": ("bønne", "linse", "kikært", "ærte", "soja", "peanut", "lupin", "bælg"),
}  # fmt: skip
_GROUPS["citrusfrugter"] = _GROUPS["citrus"]
_NOT_CHEESE = ("frost", "kost", "rost", "post", "most", "kompost", "cost")
# To engelske eller danske ord, der hører sammen
_PHRASES_OK: dict[str, tuple[str, ...]] = {
    "milk": (
        "coconut milk", "coconut cream", "oat milk", "oat cream", "almond milk", "soy milk",
        "soya milk", "rice milk", "peanut butter", "almond butter", "cashew butter", "nut butter",
        "cocoa butter", "butter bean", "butter beans", "cream of tartar", "creamed corn",
        "apple butter", "plant butter", "plant cream", "plant milk", "sesame butter",
    ),
    "gluten": (
        "rice noodle", "rice noodles", "rice vermicelli", "ris vermicelli", "glass noodles",
        "rice flour", "corn flour", "corn starch",
        "almond flour", "coconut flour", "potato flour", "buckwheat flour", "chickpea flour",
        "corn tortilla", "corn tortillas", "tomato pasta", "ris nudler", "corn bread",
    ),
    "molluscs": ("oyster mushroom", "oyster mushrooms"),
    "fish": ("fish out",),
}  # fmt: skip
_PHRASES_OK["lactose"] = _PHRASES_OK["milk"]

# "glutenfri pasta", "laktosefri mælk", "vegansk mayonnaise"
_FREE: dict[str, re.Pattern[str]] = {
    "gluten": re.compile(r"gluten[\s-]?(?:fri|free)"),
    "lactose": re.compile(
        r"la[ck]tose[\s-]?(?:fri|free)|mælkefri|dairy[\s-]?free|milk[\s-]?free|\bvegan|plantebaser"
        r"|plant[\s-]based"
    ),
    "milk": re.compile(
        r"mælkefri|dairy[\s-]?free|milk[\s-]?free|\bvegan|plantebaser|plant[\s-]based"
    ),
    "egg": re.compile(r"\bægfri|egg[\s-]?free|\bvegan|plantebaser|plant[\s-]based"),
    "nuts": re.compile(r"nøddefri|nut[\s-]?free"),
    "fish": re.compile(r"\bvegan|\bvegetar|plantebaser|plant[\s-]based"),
    "shellfish": re.compile(r"\bvegan|\bvegetar|plantebaser|plant[\s-]based"),
    "soy": re.compile(r"sojafri|soy[\s-]?free"),
}
_WITHOUT = re.compile(r"\b(?:uden|without|no)\s+(?:\w+\s+(?:og|eller|and|or)\s+)?[\w-]+")
_MARKED = re.compile(
    r"[\w-]*(?:fri|free|vegan\w*|vegetar\w*|baserede?|baseret|based)\s+\w+(?:\s+\w*(?:milk|butter|cream|cheese))?"
)
_WORD = re.compile(r"[^\W\d_][\w'-]*")
# "Smør fadet" er noget, man gør. "Smelt smør på panden" er en vare.
_SPREAD = re.compile(
    r"(?:(?<=^)|(?<=[.!:;,]\s)|(?<=\bog\s)|(?<=\bså\s)|(?<=\beller\s))smør\s+"
    r"(?!sammen\b)(?=(?:\w*(?:en|et|ne)|dem|den|to|2)\b)"
)


def resolve(name: Any) -> tuple[str, ...]:
    """Det skrevne som nøgler: "Jordnødder" -> ("peanut",). Alt andet er sit eget navn."""
    text = " ".join(str(name or "").split())[:MAX_NAME].strip(" .,;").casefold()
    if not text:
        return ()
    if text in ALLERGENS:
        return (text,)
    if text in _BOTH:
        return _BOTH[text]
    return next(((key,) for key, words in _ALIASES.items() if text in words), (text,))


def clean_allergies(raw: Any) -> dict[str, tuple[str, ...]]:
    """{person-id: ("nuts", "kiwi")} uden dubletter og tomme."""
    found: dict[str, tuple[str, ...]] = {}
    for person, items in raw.items() if isinstance(raw, Mapping) else ():
        given = [items] if isinstance(items, str) else items if isinstance(items, Iterable) else ()
        keys = tuple(dict.fromkeys(k for item in given for k in resolve(item)))[:MAX_PER_PERSON]
        if keys:
            found[str(person)] = keys
    return found


def allergen_name(key: str, language: str = "da") -> str:
    names = ALLERGENS.get(key)
    return (names[1] if language == "en" else names[0]) if names else key


def _own_words(key: str) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Ord for noget, der ikke er på listen, fx "kiwi" eller "tomater"."""
    name = normalise_name(key)
    stems = [name, *GROUPS.get(name, ()), *_GROUPS.get(name, ())]
    if len(name) > 5 and name.endswith("er"):
        stems.append(name[:-2])
    elif len(name) > 4 and name.endswith(("e", "r")):
        stems.append(name[:-1])
    long = tuple(dict.fromkeys(s for s in stems if len(s) > 3))
    short = tuple(dict.fromkeys(s for s in stems if len(s) <= 3))
    # "løg" skal også fange rødløg og hvidløg: ved en allergi er det hellere for meget
    return long, short, short


def _hits(text: str, key: str) -> list[str]:
    """Alle ord i teksten, der peger på allergenet."""
    text = text.casefold()
    for phrase in _PHRASES_OK.get(key, ()):
        text = re.sub(rf"\b{re.escape(phrase)}\b", " ", text)
    parts, whole, tails = _WORDS[key] if key in _WORDS else _own_words(key)
    dairy = key in ("milk", "lactose")
    skip = _PLANT_MILK if dairy else _NOT.get(key, ())
    if key not in _WORDS and key != "løg":  # "ris" er ikke "gris", men løg er også rødløg
        skip = EXCLUDE.get(key, ()) if len(key) <= 5 else ()
    found = []
    kept = []
    for word in _WORD.findall(text):
        # "havrefløde" og "peanutbutter" er ikke mælk, men "smørristede mandler" er
        if any(word.startswith(s) for s in skip) if dairy else any(s in word for s in skip):
            kept.append(" ")
            continue
        kept.append(word)
        if dairy and word in _NOT_DAIRY:
            continue
        if (
            word in whole
            or (key == "egg" and _EGG.search(word))
            or (word.endswith(tails) and not (dairy and word.endswith(_NOT_CHEESE)))
            or (dairy and word.startswith("oste"))
        ):
            found.append(word)
        elif hit := next((p for p in parts if p in word), None):
            found.append(hit if " " in hit else word)
    if dairy and text.strip() == "is":  # varen "is". I en engelsk sætning er ordet noget andet
        found.append("is")
    joined = " ".join(kept)
    found += [p for p in parts if " " in p and p in joined]
    return found


def _free(text: str, key: str) -> bool:
    pattern = _FREE.get(key)
    return pattern is not None and pattern.search(text.casefold()) is not None


def allergens_in_name(name: str, allergies: Iterable[str]) -> bool:
    """Er varen selv noget, der ikke tåles?"""
    return any(_hits(name, key) for key in allergies)


def allergen_in(dish: Dish, allergies: Iterable[str]) -> tuple[str, str] | None:
    """(allergen, ordet der afslørede det) for det første, retten indeholder, ellers None."""
    for key in allergies:
        safe: set[str] = set()  # fx "glutenfri pasta": så må der også stå "pasta" i trinene
        for ingredient in dish.ingredients:
            names = [n for n in (ingredient.name, ingredient.name_da) if n]
            if any(_free(n, key) for n in names):
                safe |= {w for n in names for w in _WORD.findall(n.casefold())}
                continue
            for name in names:
                if hits := _hits(name, key):
                    return key, hits[0]
                safe |= _instead(name, key)
        # Navnet og teksten: noget, der kun er nævnt i trinene, skal også fanges.
        for text in (dish.name, dish.description, *dish.steps):
            text = _SPREAD.sub(" ", _WITHOUT.sub(" ", text.casefold()))
            text = _MARKED.sub(" ", text) if _free(text, key) else text
            for word in _hits(text, key):
                if not _same_thing(word, safe, key):
                    return key, word
    return None


def _instead(name: str, key: str) -> set[str]:
    """Ord i en sikker vare, der ligner allergenet: "kokosmælk", "majsmel", "oat milk"."""
    text = name.casefold()
    found = {w for w in _WORD.findall(text) if any(x in w for x in _INSTEAD.get(key, ()))}
    for phrase in _PHRASES_OK.get(key, ()):
        if phrase in text:
            found |= set(phrase.split())
    return found


def _same_thing(word: str, safe: set[str], key: str) -> bool:
    """Er ordet i teksten bare den sikre vare igen? "pastaen" er "glutenfri pasta"."""
    stem = re.sub(r"(?:erne|rne|ene|en|et|er|ne|n|t|e)$", "", word) if len(word) > 4 else word
    if len(stem) > 3 and stem[-1] == stem[-2]:
        stem = stem[:-1]  # "smørret" -> "smør"
    return any(stem in w or (len(w) > 3 and w in word and _hits(w, key)) for w in safe)


def violation(dish: Dish, allergies: Iterable[str], language: str = "da") -> str | None:
    """Hvorfor retten ikke må komme på menuen, eller None."""
    hit = allergen_in(dish, allergies)
    if hit is None:
        return None
    return msg(language, "rej_allergy", item=allergen_name(hit[0], language), word=hit[1])


def prompt_line(allergies: Iterable[str], language: str = "da") -> str | None:
    """Til AI'en: kun hvad, aldrig hvem."""
    items = ", ".join(allergen_name(a, language) for a in allergies)
    return msg(language, "prompt_allergy", items=items) if items else None
