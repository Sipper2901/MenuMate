"""Opskriftssamlingen: typer, mærker og kilde til jeres egne opskrifter, og opskrifter på en dag.

Selve retten er en ``Dish`` (se ``recipes``). Her ligger det, der hører til samlingen: om det er
en kage eller aftensmad, mærkerne, linket og de dele, opskriften består af. En ``Extra`` er en
opskrift, der er lagt på en dag ved siden af aftensmaden, til det antal, man selv har skrevet."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .ai_output import Dish, Ingredient
from .ingredients import normalise_name
from .pictures import clean_picture

DINNER = "dinner"
# Rækkefølgen er den, kortet viser.
KINDS: dict[str, tuple[str, str]] = {
    DINNER: ("Aftensmad", "Dinner"),
    "lunch": ("Frokost og madpakke", "Lunch"),
    "breakfast": ("Morgenmad", "Breakfast"),
    "dessert": ("Dessert", "Dessert"),
    "cake": ("Kage og småkager", "Cakes and cookies"),
    "bread": ("Brød og boller", "Bread and buns"),
    "side": ("Tilbehør, salat og sovs", "Sides, salads and sauces"),
    "drink": ("Drikke og snacks", "Drinks and snacks"),
}
# Mærkerne gemmes på dansk. De kan altid suppleres med jeres egne.
TAGS: tuple[tuple[str, str], ...] = (
    ("jul", "Christmas"),
    ("påske", "Easter"),
    ("fødselsdag", "birthday"),
    ("gæster", "guests"),
    ("weekend", "weekend"),
    ("kylling", "chicken"),
    ("okse", "beef"),
    ("gris", "pork"),
    ("fisk", "fish"),
    ("vegetar", "vegetarian"),
    ("kan fryses", "freezer friendly"),
    ("kan laves dagen før", "make ahead"),
    ("airfryer", "air fryer"),
    ("pizzaovn", "pizza oven"),
    ("sous vide", "sous vide"),
)
QUICK_MINUTES = 30
MAX_TAGS = 12
MAX_TAG = 30
MAX_PEOPLE = 200
MAX_AHEAD_DAYS = 90
BIN_DAYS = 30  # så længe ligger en slettet opskrift i skraldespanden
MAX_BINNED = 200
EXTRA_PREFIX = "extra:"  # foran id'et i priser og portioner, så navnet aldrig rammer en ret

# Første type, hvis ord findes i navnet, vinder. Så prøves sidens egne kategorier.
_KIND_WORDS: tuple[tuple[str, str], ...] = (
    (
        "side",
        r"tilbehør|dressing|dyppelse|\bdip\b|\bsovs|sauce\b|sovs\b|pesto|marinade|"
        r"\bsalat|salat\b|\bside dish|\bsalad",
    ),
    (
        "cake",
        r"(?<!pande)kage|tærte med (?:æble|bær|rabarber|jordbær|citron)|brownie|muffin|cupcake|"
        r"småkage|cookie|vanillekrans|vaniljekrans|pebernød|honninghjerte|lagkage|cheesecake|roulade|"
        r"romkugle|\bcake|\btart\b|kransekage|marcipan|konfekt|macaron",
    ),
    (
        "dessert",
        r"dessert|\bis\b|\bparfait|mousse|fromage|risalamande|ris a la mande|ris à l|panna cotta|"
        r"tiramisu|trifli|crumble|pandekage|sorbet|budding|pavlova|creme br|crème br|gelato",
    ),
    ("bread", r"\bbrød|brød\b|boller\b|\bbolle|focaccia|baguette|ciabatta|\bbread|\bbuns?\b"),
    ("breakfast", r"morgenmad|\bgrød|grød\b|granola|müsli|mysli|breakfast|porridge|brunch"),
    ("drink", r"smoothie|gløgg|cocktail|\bdrink|lemonade|limonade|\bsaft\b|snack|\bjuice\b"),
    ("lunch", r"frokost|madpakke|sandwich|\blunch|smørrebrød|\bwrap"),
)
# "Pastasalat" og "kødboller" er aftensmad, og "fiskekage" er ikke en kage.
_NOT_KIND = re.compile(
    r"kødbolle|melbolle|fiskebolle|boller i karry|frikadelle|fiskekage|pandekager med kød|"
    r"kartoffelkage|pastasalat|smørrebrødskage|brødkage",
    re.IGNORECASE,
)
_TAG_WORDS: tuple[tuple[str, str], ...] = (
    ("jul", r"\bjul|risalamande|gløgg|pebernød|vaniljekrans|brunkage|\bchristmas"),
    ("påske", r"\bpåske|\beaster"),
    ("fødselsdag", r"fødselsdag|lagkage|kagemand|\bbirthday"),
    ("airfryer", r"air ?fryer"),
    ("sous vide", r"sous[ -]?vide"),
    ("pizzaovn", r"pizzaovn|\booni\b"),
)
_MEAT: tuple[tuple[str, str], ...] = (
    ("kylling", r"kylling|\bhøne|kalkun|chicken|turkey"),
    ("okse", r"okse|\bkalv|\bbøf|entrecote|\bbeef|\bveal"),
    ("gris", r"svine|\bgris|bacon|skinke|flæsk|pancetta|chorizo|\bpork|\bham\b"),
    ("fisk", r"\bfisk|laks|torsk|\btun\b|rejer|makrel|\bsild|rødspætte|salmon|\bcod\b|shrimp"),
)
_ANY_MEAT = re.compile(
    "|".join(w for _, w in _MEAT) + r"|\blam|\band\b|andebryst|pølse|kød|\bfond\b", re.IGNORECASE
)


def valid_kind(value: Any) -> str:
    return value if isinstance(value, str) and value in KINDS else DINNER


def clean_kinds(value: Any) -> tuple[str, ...]:
    """Typerne i den rækkefølge, kortet viser dem. En opskrift har altid mindst én."""
    given = [value] if isinstance(value, str) else value or ()
    chosen = {k for k in given if isinstance(k, str)} if isinstance(given, Iterable) else set()
    return tuple(k for k in KINDS if k in chosen) or (DINNER,)


def clean_tags(tags: Iterable[Any]) -> tuple[str, ...]:
    """Mærker uden dubletter, i små bogstaver og højst ``MAX_TAGS``."""
    found: dict[str, None] = {}
    for tag in tags or ():
        text = " ".join(str(tag).split()).strip(" ,.#").casefold()[:MAX_TAG].strip()
        if text:
            found.setdefault(text)
    return tuple(found)[:MAX_TAGS]


def guess_kind(name: str, hints: Iterable[str] = ()) -> str:
    """Typen ud fra navnet og ellers sidens egne kategorier. Er der tvivl, er det aftensmad."""
    if _NOT_KIND.search(name):
        return DINNER
    # "Pasta med tomatsauce" er ikke tilbehør, og "suppe med brød" er ikke et brød.
    main = re.split(r"\s+(?:med|i|på|og|with|in|on|and)\s+", name, maxsplit=1)[0]
    hint = " ".join(hints)
    for text, head in ((name, main), (hint, hint)):
        for kind, words in _KIND_WORDS:
            if re.search(words, head if kind in ("side", "bread") else text, re.IGNORECASE):
                return kind
    return DINNER


def guess_tags(
    name: str, ingredients: Iterable[str], kinds: str | Iterable[str] = DINNER
) -> tuple[str, ...]:
    """Mærker, der kan ses direkte af opskriften. Resten vælger I selv."""
    items = [str(i) for i in ingredients]
    tags = [tag for tag, words in _TAG_WORDS if re.search(words, name, re.IGNORECASE)]
    if {DINNER, "lunch"} & set(clean_kinds(kinds)) and items:
        text = " | ".join([name, *items])
        meat = [tag for tag, words in _MEAT if re.search(words, text, re.IGNORECASE)]
        tags += meat
        if not meat and not _ANY_MEAT.search(text):
            tags.append("vegetar")
    return clean_tags(tags)


@dataclass(frozen=True, slots=True)
class RecipeInfo:
    """Det om en opskrift, der ikke hører til selve retten."""

    kinds: tuple[str, ...] = (DINNER,)  # fx både aftensmad og dessert
    tags: tuple[str, ...] = ()
    favorite: bool = False
    source: str = ""  # linket eller fx "Kogebog: ... side 42"
    picture: str = ""
    makes: str = ""  # det, portionerne er, fx "stykker"; tom = personer
    # Overskriften over hver ingrediens ("Bund", "Creme"), i samme rækkefølge. Tom = ingen dele.
    sections: tuple[str, ...] = ()

    @property
    def kind(self) -> str:
        """Den første type: den, der giver ikonet, når der ikke er et billede."""
        return self.kinds[0]

    @property
    def is_dinner(self) -> bool:
        return DINNER in self.kinds

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,  # læses af kort og versioner fra før 0.38
            "kinds": list(self.kinds),
            "tags": list(self.tags),
            "favorite": self.favorite,
            "source": self.source,
            "picture": self.picture,
            "makes": self.makes,
            "sections": list(self.sections),
        }

    @classmethod
    def from_dict(cls, data: Any) -> RecipeInfo:
        if not isinstance(data, dict):
            return cls()
        return cls(
            kinds=clean_kinds(data.get("kinds") or data.get("kind")),
            tags=clean_tags(data.get("tags") or ()),
            favorite=bool(data.get("favorite")),
            source=str(data.get("source") or ""),
            picture=clean_picture(data.get("picture")),
            makes=str(data.get("makes") or "")[:30],
            sections=tuple(str(s) for s in data.get("sections") or ()),
        )


@dataclass(frozen=True)
class Binned:
    """En slettet opskrift. Den kan hentes tilbage, til den har ligget der i ``BIN_DAYS``."""

    id: str
    recipe: Dish
    info: RecipeInfo
    deleted: date

    def days_left(self, today: date) -> int:
        return min(BIN_DAYS, BIN_DAYS - (today - self.deleted).days)


_WHITES = frozenset({"æggehvide", "æggehvider", "egg white", "egg whites"})
_YOLKS = frozenset({"æggeblomme", "æggeblommer", "egg yolk", "egg yolks"})


def whole_eggs(items: Iterable[Ingredient]) -> tuple[Ingredient, ...]:
    """Til indkøb: 3 blommer og 2 hvider kommer fra de samme 3 æg."""
    rest: list[Ingredient] = []
    parts = {"whites": 0.0, "yolks": 0.0}
    for item in items:
        name = normalise_name(item.match_name)
        part = "whites" if name in _WHITES else "yolks" if name in _YOLKS else ""
        if part and item.unit == "stk":
            parts[part] += item.amount
        else:
            rest.append(item)
    eggs = math.ceil(max(parts.values()) - 1e-9)
    return (*rest, Ingredient("æg", float(eggs), "stk")) if eggs else tuple(rest)


@dataclass
class Extra:
    """En opskrift på en dag ved siden af menuen, til det antal, man selv har skrevet."""

    id: str
    day: date
    dish: Dish
    people: float
    kind: str = DINNER
    makes: str = ""
    done: bool = False  # lavet: skal ikke købes ind til mere
    shopped: bool = False  # alt er købt til den, og en ny menu skal ikke købe det igen
    taken: list[dict[str, Any]] = field(default_factory=list)  # det, der blev taget fra lageret
    # Varer, man har svaret på i "Har I det hjemme?": navn -> True (har vi) / False (på listen)
    answers: dict[str, bool] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return EXTRA_PREFIX + self.id

    @property
    def factor(self) -> float:
        base = self.dish.base_servings
        return self.people / base if base > 0 and self.people > 0 else 1.0

    def scaled(self) -> Dish:
        """Retten med mængderne til netop dette antal. Én "portion" er hele opskriften."""
        return replace(
            self.dish,
            name=self.key,
            base_servings=1.0,
            ingredients=whole_eggs(
                replace(i, amount=i.amount * self.factor) for i in self.dish.ingredients
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "day": self.day.isoformat(),
            "dish": self.dish.to_dict(),
            "people": self.people,
            "kind": self.kind,
            "makes": self.makes,
            "done": self.done,
            "shopped": self.shopped,
            "taken": self.taken,
            "answers": self.answers,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Extra:
        return cls(
            id=str(data["id"]),
            day=date.fromisoformat(data["day"]),
            dish=Dish.from_dict(data["dish"]),
            people=float(data["people"]),
            kind=valid_kind(data.get("kind")),
            makes=str(data.get("makes") or ""),
            done=bool(data.get("done")),
            shopped=bool(data.get("shopped")),
            taken=list(data.get("taken") or []),
            answers={str(k): bool(v) for k, v in (data.get("answers") or {}).items()},
        )


_FRACTIONS = {0.25: "¼", 0.5: "½", 0.75: "¾"}
_WHOLE_UNITS = frozenset({"g", "ml"})


def exact_amount(amount: float, unit: str, lang: str = "da") -> str:
    """Mængden præcis nok til at bage efter: 125 g er 125 g og 2,5 dl er 2,5 dl.

    Indkøbslisten runder til noget, man kan købe. Det må en opskrift ikke."""
    if unit in _WHOLE_UNITS and amount >= 10:
        value = math.floor(amount + 0.5)
        return f"{value} {unit}"
    whole = math.floor(amount + 1e-6)
    rest = round(amount - whole, 3)
    if unit not in {"kg", "g", "l", "ml"} and rest in _FRACTIONS:
        number = f"{whole or ''}{_FRACTIONS[rest]}"
    else:
        number = f"{round(amount, 2) or 0.01:g}"
        if lang == "da":
            number = number.replace(".", ",")
    if unit == "stk":
        return number  # "3 æg", ikke "3 stk æg"
    return f"{number} {unit}"


def exact_text(item: Ingredient, factor: float = 1.0, lang: str = "da") -> str:
    """En linje i en opskrift, som den vises på kortet."""
    if item.unit == "knsp":
        return item.name
    return f"{exact_amount(item.amount * factor, item.unit, lang)} {item.name}"


def base_text(value: float, unit: str, lang: str = "da") -> str:
    """En samlet mængde i kg, l eller stk, vist præcist: 0,125 kg er 125 g og 0,25 l 2½ dl."""
    if unit == "kg" and value < 1:
        return exact_amount(value * 1000, "g", lang)
    if unit == "l" and value < 1:
        return exact_amount(*((value * 10, "dl") if value >= 0.05 else (value * 1000, "ml")), lang)
    return exact_amount(value, unit, lang)
