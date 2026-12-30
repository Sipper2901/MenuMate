"""Hvad der er købt: linjerne fra kvitteringerne som rigtige varer, delt op i kategorier.

Bonen forkorter ("STØDT NELL. 20G"), så AI'en får linjerne som tekst og svarer med varens navn,
mængde og kategori. Resten er almindelig kode: står mængden på linjen, bruges den, og kendes varen,
bestemmer ordene kategorien. Svarer AI'en ikke, er kvitteringen stadig gemt med sine linjer.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from .ai_output import extract_json
from .aisles import classify
from .ingredients import format_amount, normalise_name, package_size, to_base
from .names import same_item
from .pantry import PantryItem, without_thousands

if TYPE_CHECKING:
    from .budget import Ledger

CHUNK = 25  # linjer pr. spørgsmål, så en lille lokal model kan følge med
HOUSEHOLD = "household"
OTHER = "other"

CATEGORIES: dict[str, tuple[str, str]] = {
    "meat": ("Kød", "Meat"),
    "poultry": ("Fjerkræ", "Poultry"),
    "cold_cuts": ("Pålæg", "Cold cuts"),
    "fish": ("Fisk", "Fish"),
    "fruit": ("Frugt", "Fruit"),
    "vegetables": ("Grøntsager", "Vegetables"),
    "dairy": ("Mejeri", "Dairy"),
    "cheese": ("Ost", "Cheese"),
    "eggs": ("Æg", "Eggs"),
    "bread": ("Brød", "Bread"),
    "breakfast": ("Morgenmad", "Breakfast"),
    "cakes": ("Kager", "Cakes"),
    "sauces": ("Dressing og sovs", "Dressings and sauces"),
    "spices": ("Krydderier", "Spices"),
    "grains": ("Pasta, ris og korn", "Pasta, rice and grains"),
    "canned": ("Konserves", "Canned food"),
    "baking": ("Bagning", "Baking"),
    "pantry": ("Kolonial", "Dry goods"),
    "snacks": ("Slik og snacks", "Sweets and snacks"),
    "drinks": ("Drikkevarer", "Drinks"),
    "coffee": ("Kaffe og te", "Coffee and tea"),
    "alcohol": ("Øl, vin og spiritus", "Beer, wine and spirits"),
    "frozen": ("Frost", "Frozen"),
    "ready": ("Færdigretter", "Ready meals"),
    "household": ("Husholdning", "Household"),
    "care": ("Personlig pleje", "Personal care"),
    "baby": ("Baby", "Baby"),
    "pets": ("Dyr", "Pets"),
    "other": ("Andet", "Other"),
}
_AISLE = {
    "produce": "vegetables",
    "bakery": "bread",
    "pantry": "pantry",
    "drinks": "drinks",
    "household": HOUSEHOLD,
    "meat_fish": "meat",
    "dairy": "dairy",
    "frozen": "frozen",
}
NOT_FOOD = frozenset({HOUSEHOLD, "care", "baby", "pets"})  # skal ikke på lageret
# Ord, der er mere præcise end afdelingen i butikken. Første fund vinder.
_WORDS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (category, re.compile(pattern, re.IGNORECASE))
    for category, pattern in (
        ("pantry", r"eddike|\bolie\b|(?<!baby)olie\b"),
        # Ligner noget andet: "babyspinat" er ikke til babyen, og i "rabarber" står der "barber"
        (
            "vegetables",
            r"\bbaby[\s-]?(?:spinat|majs|porre|gulerød|gulerod|kartof|salat|leaf|broccoli|squash"
            r"|peberfrugt|spinach|corn|carrot|potato)|sukkerært|blommetomat|citronmelisse",
        ),
        ("fruit", r"rabarber|honningmelon|rhubarb"),
        ("eggs", r"ægge(?:blomme|hvide)"),
        ("fish", r"karrysild"),
        ("cakes", r"kanelsnegl|kanelstang|kanelgiff"),
        ("dairy", r"yoghurt|yogurt|\bskyr\b"),
        (
            "pets",
            r"katte(?!tunge)|hunde(?!kiks|stejle|drede)|kattegrus|\bfuglefrø|kaninfoder|dyrefoder",
        ),
        (
            "baby",
            r"\bble(?:er|en)?\b|babymos|babygrød|modermælkserstatning|\bbaby",
        ),
        (
            "care",
            r"shampoo|balsam(?!ico)|tandpasta|tandbørste|deodorant|\bbind\b|tamponer"
            r"|barber|sæbe(?!spån)|bodylotion|håndcreme|solcreme|vatpinde|ansigtscreme"
            r"|mundskyl",
        ),
        (
            "household",
            r"(?:bære|plast|affalds|fryse)pose|^pose|serviet|rengøring|lyspære|\bpant\b"
            r"|opvask|vaskepulver|vaskemiddel|skyllemiddel|toiletpapir|køkkenrulle"
            r"|bagepapir|sølvpapir|husholdningsfilm|batteri|stearinlys|fyrfadslys",
        ),
        (
            "cakes",
            r"\bkage|(?<!fiske)(?<!pande)kage\b|wienerbrød|croissant|muffin"
            r"|donut",
        ),
        (
            "frozen",
            r"flødeis|vaniljeis|isvaffel|\bis\b|isterning|\bfros(?:t|ne|sen)\b|\bfrozen\b",
        ),
        (
            "ready",
            r"færdigret|færdig(?:t|e)?\s+(?:ret|mad)|\bpizza\b|forårsrulle"
            r"|\blasagne\b(?!plade)|nudelret|kop\s?nudler|\bsuppe\b(?!.*(?:urter"
            r"|terning))",
        ),
        (
            "alcohol",
            r"(?<![a-zæøå])øl\b|\bpilsner|(?:rød|hvid|rosé)vin\b|\bvin\b|\bcider\b"
            r"|\bgin\b|vodka|\brom\b|whisky|snaps|likør|champagne|prosecco|\bcava\b",
        ),
        (
            "coffee",
            r"kaffe(?!fløde)|\bte\b|tebreve|espresso|\bchai\b",
        ),
        (
            "drinks",
            r"juice|sodavand|\bcola\b|kakaomælk|chokolademælk|saftevand|\bsaft\b|(?:bær|appelsin|æble)saft|most\b|danskvand|energidrik"
            r"|mineralvand",
        ),
        (
            "sauces",
            r"dressing|mayo|ketchup|sennep|remoulade|pesto|sauce|sovs|salsa|aioli|hummus"
            r"|marinade",
        ),
        (
            "cold_cuts",
            r"pålæg(?!schoko)|postej|spegepølse|skinke|salami|pepperoni|chorizo"
            r"|rullepølse|hamburgerryg",
        ),
        (
            "canned",
            r"\bdåse|konserves|hakkede tomater|flåede tomater|tomatkoncentrat|kikærter"
            r"|\bmajs i|kidneybønner|hvide bønner|sorte bønner|kokosmælk"
            r"|i skiver?\b.*(?:dåse|lage)|\bananas i\b|makrel i|tun i|tunfisk|syltede?\s",
        ),
        (
            "fish",
            r"\blaks|torsk|rejer|\btun\b|makrel|\bsild|fisk|\bsalmon|\bshrimp",
        ),
        (
            "spices",
            r"krydderi|^stødt |\b(?:hav)?salt\b|\bpeber\b|nellike|kanel|\bkarry|oregano"
            r"|spidskommen|kardemomme|muskat|bouillon|^gurkemeje",
        ),
        (
            "snacks",
            r"chips|saltkiks|\bslik\b|chokolade(?!knap)|lakrids|vingummi|bolsje|popcorn"
            r"|\bkiks|\bsnack|\bnødder|mandler|peanut|cashew",
        ),
        (
            "baking",
            r"\bmel\b|hvedemel|rugmel|rismel|majsmel|mandelmel|\bgær\b|bagepulver|natron|vaniljesukker|flormelis"
            r"|kokosmel|\bsukker|sukker\b|marcipan|husblas|kakao(?:pulver)?\b|kondenseret"
            r"|chokoladeknap|melis|farin\b",
        ),
        (
            "breakfast",
            r"havregryn|cornflakes|müsli|mysli|granola|morgenmad|marmelade|syltetøj"
            r"|honning|nutella|pålægschokolade|havregrød",
        ),
        (
            "grains",
            r"pasta(?!sauce|sovs)|spaghetti|makaroni|\bpenne|fusilli|tagliatelle"
            r"|lasagneplade|\bris\b|basmati|jasminris|bulgur|couscous|quinoa|nudler"
            r"|perlebyg|\blinser|ravioli|tortellini|boghvede|grødris",
        ),
        (
            "poultry",
            r"kylling|kalkun|\band(?:ebryst|elår)?\b|\bhøne|chicken|turkey",
        ),
        (
            "eggs",
            r"^(?:\w+\s)?\w*æg\b|\beggs?\b",
        ),
        (
            "cheese",
            r"(?<![km])ost\b|cottage cheese|ostehaps|ostepops|mozzarella|parmesan|\bfeta"
            r"|cheddar|\bbrie\b|gouda|havarti|danbo|mascarpone|ricotta|halloumi|skyrost",
        ),
        (
            "fruit",
            r"(?:jord|hind|blå|brom|sol|trane|stikkels|goji)bær|\bribs|\bbær\b|appelsin"
            r"|æble(?!eddike)|banan|\bpære|citron(?!græs)|\blime|\bkiwi|mango|melon"
            r"|\bvindrue|\bdruer|ananas|fersken|nektarin|blomme|abrikos|klementin"
            r"|mandarin|grapefrugt|granatæble|\bfrugt|kirsebær|daddel|dadler|\bfigen"
            r"|\bfigner|\bavocado",
        ),
    )
)


def category_label(key: str, language: str = "da") -> str:
    names = CATEGORIES.get(key, CATEGORIES[OTHER])
    return names[0] if language == "da" else names[1]


def valid_category(category: Any, name: str = "") -> str:
    """En gemt kategori, som den hedder nu. "Frugt og grønt" er blevet til frugt eller grønt."""
    key = str(category or "")
    if key == "produce":
        found = categorise(name)
        return found if found in ("fruit", "vegetables") else "vegetables"
    return key if key in CATEGORIES else OTHER


def categorise(name: str, guess: str = "") -> str:
    """Kategorien for en vare. ``guess`` er AI'ens bud, som bruges, når ordene ikke er nok."""
    for category, pattern in _WORDS:
        if pattern.search(name):
            return category
    if guess == "produce":
        return "vegetables"
    if guess in CATEGORIES and guess != OTHER:
        return guess
    return _AISLE.get(classify(name), OTHER)


@dataclass(slots=True)
class Bought:
    """Én linje på en kvittering."""

    text: str  # som den står på bonen
    price: float
    name: str = ""
    amount: float | None = None
    unit: str | None = None  # kg, l eller stk
    category: str = OTHER
    stored: bool = False  # er den lagt på lageret?
    claimed: str = ""  # varen på listen, der er krydset af bagefter for den her linje
    fixed: bool = False  # rettet af jer selv: må ikke ændres igen
    used: bool = False  # I har sagt, at den er brugt, selv om ingen ret brugte den
    sized: bool = False  # stod vægten eller literne på bonen, eller er mængden et gæt?

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "price": self.price,
            "name": self.name,
            "amount": self.amount,
            "unit": self.unit,
            "category": self.category,
            "stored": self.stored,
            "sized": self.sized,
            "fixed": self.fixed,
            "claimed": self.claimed,
            "used": self.used,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Bought | None:
        try:
            price = float(data["price"])
            amount = float(data["amount"]) if data.get("amount") is not None else None
        except (KeyError, TypeError, ValueError):
            return None
        name = str(data.get("name") or "")
        text = str(data.get("text") or "")
        fixed = bool(data.get("fixed", False))
        category = valid_category(data.get("category"), name or text)
        if name and not fixed:  # sorteret, før der kom flere kategorier
            category = categorise(name, category)
        return cls(
            text=text,
            price=price,
            name=name,
            amount=amount,
            unit=str(data["unit"]) if data.get("unit") else None,
            category=category,
            stored=bool(data.get("stored", False)),
            sized=bool(data.get("sized", False)),
            fixed=fixed,
            claimed=str(data.get("claimed") or ""),
            used=bool(data.get("used", False)),
        )

    def pantry_item(self) -> PantryItem | None:
        """Varen, som den skal ligge på lageret. Husholdning og ukendte linjer skal ikke."""
        if not self.name or self.category in NOT_FOOD or not self.amount or not self.unit:
            return None
        return PantryItem(
            name=self.name,
            amount=self.amount,
            unit=self.unit,
            frozen=self.category == "frozen",
        )


_SIZE = re.compile(
    r"(?<![\d,.])(\d+(?:[.,]\d+)?)\s*(kg|gram|gr|g|ml|cl|dl|ltr|liter|l)\b\.?", re.IGNORECASE
)
_COUNT = re.compile(
    r"^(\d{1,2})\s*(?:x|×|\*|stk\.?)?\s+(?=[^\d\s])|^(\d{1,2})\s*[x×*]\s*(?=\d)", re.I
)
_TIMES = re.compile(r"\b(\d{1,2})\s*[x×*]\s*(?=\d)", re.IGNORECASE)
_PACK = re.compile(r"\b(\d{1,2})\s*-?\s*(?:pak|pk|stk)\b", re.IGNORECASE)
_UNIT = {"gr": "g", "gram": "g", "ltr": "l", "liter": "l"}


def _base(amount: float, unit: str) -> tuple[float, str] | None:
    unit = _UNIT.get(unit.casefold(), unit.casefold())
    if unit == "cl":
        amount, unit = amount * 10, "ml"
    found = to_base(amount, unit)
    if found is None or not 0 < found.value <= 100:
        return None
    return round(found.value, 4), found.unit


def _count_match(text: str) -> re.Match[str] | None:
    # "500 G ..." og "7 UP" begynder med et tal, der ikke er et antal.
    size = _SIZE.search(text)
    if (size and size.start() == 0) or re.match(r"7 ?up\b", text, re.IGNORECASE):
        return None
    return _COUNT.match(text)


def leading_count(text: str) -> int:
    """Antallet forrest på linjen: "6 LURPAK" er 6."""
    first = _count_match(text)
    return max(1, int(first.group(1) or first.group(2))) if first else 1


def pack_size(line: Bought) -> tuple[float, str] | None:
    """Én pakke, som den er købt: "6 LURPAK" på 1,2 kg er 200 g ad gangen. Kun kilo og liter;
    æg, dåser og andet i styk tælles enkeltvis."""
    if not line.amount or line.unit not in ("kg", "l"):
        return None
    text, count = line.text, leading_count(line.text)
    if _SIZE.search(text):
        if inner := _TIMES.search(text):  # "ØL 24 X 33 CL"
            count = int(inner.group(1))
    elif not _count_match(text) and (pack := _PACK.search(text)):
        count = int(pack.group(1))
    size = round(line.amount / max(1, count), 4)
    usual = package_size(line.name)
    if count <= 1 and not line.sized and usual and usual[1] == line.unit:
        packs = size / usual[0]
        if packs > 1 and abs(packs - round(packs)) < 0.001:
            size = usual[0]  # antallet stod ikke på linjen, men det er hele almindelige pakker
    return (size, line.unit) if size >= 0.001 else None


def pack_sizes(ledger: Ledger, names: Iterable[str]) -> dict[str, tuple[float, str]]:
    """Pakkestørrelsen for hver ting fra den nyeste kvittering, den står på."""
    wanted: dict[str, list[str]] = {}
    for name in names:
        for key in {normalise_name(name), normalise_name(same_item(name))}:
            wanted.setdefault(key, []).append(name)
    found: dict[str, tuple[float, str]] = {}
    seen: dict[str, tuple[str, ...]] = {}
    for receipt in reversed(ledger.receipts):
        for line in reversed(receipt.lines):
            if not line.name:
                continue
            if line.name not in seen:
                keys = (normalise_name(line.name), normalise_name(same_item(line.name)))
                seen[line.name] = tuple(n for key in keys for n in wanted.get(key, ()))
            missing = [n for n in seen[line.name] if n not in found]
            if missing and (size := pack_size(line)):
                found.update(dict.fromkeys(missing, size))
    return found


def parse_amount(text: str) -> tuple[float, str] | None:
    """Det, man selv skriver: "200 g", "1,5 l" eller "3"."""
    match = re.fullmatch(
        r"(\d+(?:[.,]\d+)?)\s*([a-zæøå]*)\.?", without_thousands(text).strip().casefold()
    )
    if not match:
        return None
    amount = float(match.group(1).replace(",", "."))
    unit = match.group(2) or "stk"
    return _base(amount, "kg" if unit == "kilo" else unit)


def line_amount(text: str, name: str, amount: Any = None, unit: Any = None) -> tuple[float, str]:
    """Mængden på en linje: det, der står på bonen, så AI'ens bud, og ellers én almindelig pakke."""
    text = without_thousands(text)
    size = _SIZE.search(text)
    first = _count_match(text)
    count = leading_count(text)
    if size and (inner := _TIMES.search(text)):  # "ØL 24 X 33 CL"
        count = max(1, int(inner.group(1)))
    if size:
        found = _base(float(size.group(1).replace(",", ".")), size.group(2))
        if found:
            return round(found[0] * count, 4), found[1]
    pack = _PACK.search(text)
    if not first and pack:
        count = max(1, int(pack.group(1)))
    if count == 1 and not isinstance(amount, bool) and isinstance(amount, int | float) and unit:
        found = _base(float(amount), str(unit))
        if found:
            if found[1] != "stk":
                return found
            count = max(1, round(found[0]))
    package = package_size(name)
    if package:
        return round(package[0] * count, 4), package[1]
    return float(count), "stk"


def sort_prompt(lines: Sequence[str], language: str = "da") -> str:
    """Bed AI'en om at sige, hvad linjerne er. Ét nummer pr. linje, så intet byttes om."""
    listed = "\n".join(f"{i}. {text}" for i, text in enumerate(lines, 1))
    if language == "da":
        return (
            "Her er linjer fra en dansk kassebon, ofte forkortet eller læst lidt forkert. Skriv "
            "for hver linje, hvad varen er. Svar KUN med JSON:\n"
            '{"items": [{"n": 1, "name": "hakket oksekød", "amount": 500, "unit": "g", '
            '"category": "meat"}]}\n'
            "- n: linjens nummer. Alle linjer skal med én gang.\n"
            "- name: varens almindelige danske navn med små bogstaver, uden mærke og mængde. Kan "
            "du ikke se, hvad varen er, så skriv null. Find ikke på noget.\n"
            "- amount og unit (g, kg, ml, l eller stk): kun det, der står på linjen, ellers null. "
            "Gæt ikke.\n"
            f"- category: én af {', '.join(CATEGORIES)}.\n"
            f"Linjer:\n{listed}"
        )
    return (
        "These are lines from a Danish shop receipt, often abbreviated or read slightly wrong. Say "
        "what each item is. Answer ONLY with JSON:\n"
        '{"items": [{"n": 1, "name": "hakket oksekød", "amount": 500, "unit": "g", '
        '"category": "meat"}]}\n'
        "- n: the line number. Include every line once.\n"
        "- name: the ordinary Danish name in lower case, without brand and amount. If you cannot "
        "tell what it is, use null. Do not make anything up.\n"
        "- amount and unit (g, kg, ml, l or stk): only what the line says, otherwise null. "
        "Do not guess.\n"
        f"- category: one of {', '.join(CATEGORIES)}.\n"
        f"Lines:\n{listed}"
    )


def sort_lines(lines: Sequence[tuple[str, float]], answer: str) -> list[Bought]:
    """AI'ens svar lagt oven på linjerne. En linje, AI'en sprang over, får intet navn."""
    try:
        data = extract_json(answer)
    except (ValueError, json.JSONDecodeError):
        data = None
    rows = data.get("items") if isinstance(data, dict) else data
    named: dict[int, dict[str, Any]] = {}
    for raw in rows if isinstance(rows, list) else ():
        if not isinstance(raw, dict):
            continue
        try:
            number = int(raw.get("n") or 0)
        except (TypeError, ValueError):
            continue
        named.setdefault(number, raw)
    result = []
    for i, (text, price) in enumerate(lines, 1):
        raw = named.get(i, {})
        name = " ".join(str(raw.get("name") or "").split()).strip(" .,-")[:60].lower()
        if not re.search(r"[a-zæøå]{2}", name):
            result.append(Bought(text, price, category=categorise(text)))
            continue
        amount, unit = line_amount(text, name, raw.get("amount"), raw.get("unit"))
        category = categorise(name, str(raw.get("category") or "").strip().casefold())
        sized = unit != "stk" and bool(_SIZE.search(text))
        result.append(Bought(text, price, name, amount, unit, category, sized=sized))
    return result


# --- oversigten -----------------------------------------------------------------------------


def _group(rows: Iterable[tuple[str, str, float, float | None, str | None, bool]]) -> dict:
    groups: dict[str, dict[str, dict[str, Any]]] = {}
    for category, name, price, amount, unit, estimated in rows:
        items = groups.setdefault(category, {})
        item = items.setdefault(
            normalise_name(name),
            {"name": name, "count": 0, "total": 0.0, "amounts": {}, "estimated": False},
        )
        item["count"] += 1
        item["total"] = round(item["total"] + price, 2)
        item["estimated"] = item["estimated"] or estimated
        base = to_base(amount, unit) if amount and unit else None
        if base is not None:
            item["amounts"][base.unit] = item["amounts"].get(base.unit, 0.0) + base.value
    return groups


def by_month(ledger: Ledger) -> dict[str, dict[str, float]]:
    """Kategori -> måned ("2026-12") -> kr. Talt op på samme måde som i ``overview``."""
    covered = ledger.covered()
    days = {r.id: r.day for r in ledger.receipts}
    lined = {r.id for r in ledger.receipts if r.lines}
    found: dict[str, dict[str, float]] = {}

    def add(category: str, day: date, amount: float) -> None:
        months, month = found.setdefault(category, {}), day.strftime("%Y-%m")
        months[month] = months.get(month, 0.0) + amount

    for r in ledger.receipts:
        for line in r.lines:
            add(line.category, r.day, line.price)
    for p in ledger.purchases.values():
        receipt = covered.get(p.id)
        if receipt not in lined:
            add(categorise(p.product or p.name), days[receipt] if receipt else p.day, p.amount)
    return found


def overview(ledger: Ledger, first: date, last: date, language: str = "da") -> dict[str, Any]:
    """Alt, der er købt i perioden, pr. kategori, og butikkerne, der er handlet i.

    Summen er den samme som i økonomien: det, linjerne ikke forklarer (rabat, pant og
    kvitteringer, der kun er et beløb), står for sig selv i ``rest``."""
    covered = ledger.covered()
    rows: list[tuple[str, str, float, float | None, str | None, bool]] = []
    total = rest = 0.0
    receipts = [r for r in ledger.receipts if first <= r.day <= last]
    lined = {r.id for r in ledger.receipts if r.lines}
    shown = {r.id for r in receipts}
    explained: dict[str, float] = {r.id: sum(x.price for x in r.lines) for r in receipts}
    for r in receipts:
        rows += [(x.category, x.name or x.text, x.price, x.amount, x.unit, False) for x in r.lines]
    for p in ledger.purchases.values():
        receipt = covered.get(p.id)
        if receipt in lined or (receipt not in shown if receipt else not first <= p.day <= last):
            continue
        if receipt:
            explained[receipt] += p.amount
        else:
            total += p.amount
        name = p.product or p.name
        rows.append((categorise(name), name, p.amount, p.qty, p.unit, p.estimated))
    stores: dict[str, dict[str, Any]] = {}
    for r in receipts:
        total += r.amount
        rest += r.amount - explained[r.id]
        store = stores.setdefault(r.store, {"name": r.store, "dates": set(), "total": 0.0})
        store["total"] = round(store["total"] + r.amount, 2)
        if not r.no_date:
            store["dates"].add(r.day.isoformat())
    categories = []
    for key, items in _group(rows).items():
        listed = sorted(items.values(), key=lambda i: (-i["total"], i["name"]))
        for item in listed:
            amounts = item.pop("amounts")
            item["amount"] = " + ".join(format_amount(v, u, language) for u, v in amounts.items())
        categories.append(
            {
                "key": key,
                "name": category_label(key, language),
                "total": round(sum(i["total"] for i in listed), 2),
                "count": sum(i["count"] for i in listed),
                "items": listed,
            }
        )
    oldest = min((x.day for x in (*ledger.receipts, *ledger.purchases.values())), default=None)
    categories.sort(key=lambda c: (-c["total"], c["name"]))
    return {
        "from": first.isoformat(),
        "to": last.isoformat(),
        "total": round(total, 2),
        "actual": round(sum(r.amount for r in receipts), 2),
        "oldest": oldest.isoformat() if oldest else None,
        "rest": round(rest, 2),
        "categories": categories,
        "store_count": sum(1 for name in stores if name),
        "trips": sum(max(1, len(s["dates"])) for s in stores.values()),
        "stores": [
            {**s, "dates": sorted(s["dates"])}
            for s in sorted(stores.values(), key=lambda s: (-s["total"], s["name"]))
        ],
        "missing_dates": sum(1 for r in receipts if r.no_date),
    }
