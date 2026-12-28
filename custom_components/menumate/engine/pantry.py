"""Lageret: ting man har hjemme og gerne vil have brugt."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Any

from .i18n import msg
from .ingredients import (
    SMALL_UNITS,
    UNIT_TABLE,
    Amount,
    format_amount,
    normalise_name,
    package_size,
    plain_fractions,
    to_base,
)
from .matcher import name_matches

MAX_PROMPT_ITEMS = 30  # så mange ting på lageret fortæller vi AI'en om

_NUMBER = r"\d+(?:[.,]\d+)?"
_UNITS = "|".join(re.escape(u) for u in sorted(UNIT_TABLE, key=len, reverse=True))
_LETTER = "A-Za-zÆØÅæøåéÉüÜöÖäÄ"
# "2 kg kartofler", "2kg kartofler", "6 æg", "1,5 l mælk" (enheden må udelades)
_LEADING = re.compile(
    rf"^(?P<n>{_NUMBER})\s*(?:(?P<u>{_UNITS})(?![{_LETTER}])\.?)?\s+(?P<name>.+)$", re.IGNORECASE
)
# "kartofler 2 kg", "æg 6"
_TRAILING = re.compile(
    rf"^(?P<name>.+?)\s+(?P<n>{_NUMBER})\s*(?:(?P<u>{_UNITS})(?![{_LETTER}])\.?)?$", re.IGNORECASE
)
# "500 g hakket oksekød (frost)", "kylling på frost", "laks i fryseren". Ikke "frosne ærter".
_FROZEN = re.compile(
    r"\s*(?:\((?:på |i |fra )?(?:frost|fryser(?:en)?|frozen|freezer)\)"
    r"|\b(?:på frost|i fryseren|fra fryseren|in the freezer|from the freezer))\s*$",
    re.IGNORECASE,
)
_NUMBER_WORDS = {
    "en halv": "0,5", "et halvt": "0,5", "en": "1", "et": "1", "to": "2", "tre": "3",
    "fire": "4", "fem": "5", "seks": "6", "syv": "7", "otte": "8", "ni": "9", "ti": "10",
}  # fmt: skip
_WORDY = re.compile(rf"^({'|'.join(_NUMBER_WORDS)})\s+(?=\S)", re.IGNORECASE)
_ABOUT = re.compile(r"^(?:ca\.?|cirka|omkring|about|approx\.?)\s+(?=\d)", re.IGNORECASE)
_RANGE = re.compile(rf"^({_NUMBER})\s*(?:-|–)\s*{_NUMBER}(?=\s*[{_LETTER}])")
# "2 x 400 g hakket oksekød": to bakker. "2 x mælk": to af det, man plejer at købe.
_TIMES = re.compile(r"^(\d{1,2})\s*(?:[x×*]\s+|[x×*](?=\d))(\S.*)$", re.IGNORECASE)
_ONLY_AMOUNT = re.compile(rf"^(?P<n>{_NUMBER})\s*(?P<u>{_UNITS})\.?$", re.IGNORECASE)
# "cola 6 x 33 cl": antallet står efter navnet
_TIMES_LAST = re.compile(
    rf"^(?P<name>.+?)\s+(?P<c>\d{{1,2}})\s*[x×*]\s*(?P<n>{_NUMBER}\s*(?:{_UNITS}))\.?$",
    re.IGNORECASE,
)
_THOUSANDS = re.compile(r"\b([1-9]\d{0,2})\.(\d{3})(?=\s*(?:g|gram|ml)\b)", re.IGNORECASE)
# Et komma mellem to tal er et decimaltal ("1,5 l"); alle andre deler teksten op.
_SPLIT = re.compile(r"(?<!\d),|,(?!\d)|[;\n]")


def _without_unit(name: str, amount: float) -> PantryItem:
    """Et tal uden enhed: "2 mælk" er 2 l, "2 mel" 2 kg og "500 mælk" 500 ml. Ellers stk."""
    size = package_size(name)
    if size is None:
        return PantryItem(name=name, amount=amount, unit="stk")
    per_package, unit = size
    if amount >= 20:  # "500 mælk", "750 mel": så store tal er ml eller g
        return PantryItem(name=name, amount=round(amount / 1000, 4), unit=unit)
    return PantryItem(name=name, amount=round(amount * per_package, 4), unit=unit)


def without_thousands(text: str) -> str:
    """ "1.000 g" er et kilo, ikke et gram."""
    return _THOUSANDS.sub(r"\1\2", text)


def split_commas(text: str) -> list[str]:
    """Navne delt ved komma. "Mælk 1,5%" er ét navn."""
    return [part.strip() for part in re.split(r"(?<!\d),|,(?!\d)", text) if part.strip()]


def split_pantry_text(text: str) -> list[str]:
    """Del en tekst med flere ting op: "2 kg kartofler, 6 æg" bliver til to."""
    return [part.strip() for part in _SPLIT.split(text) if part.strip()]


def tidy_amount(text: str) -> str:
    """ "et halvt kilo mel" -> "0,5 kg mel", så resten kan læses som en almindelig mængde."""
    text = " ".join(text.split())
    text = _WORDY.sub(lambda m: f"{_NUMBER_WORDS[m.group(1).casefold()]} ", text)
    text = re.sub(r"(?<![^\W\d_])(?:kilo|kilogram)\b", "kg", text, flags=re.IGNORECASE)
    return re.sub(r"^antal\s+(?=\d)", "", text, flags=re.IGNORECASE)


def parse_pantry_text(text: str) -> PantryItem:
    """Læs en ting skrevet i fri tekst. Rejser ``ValueError``, hvis der ikke er noget navn.

    Eksempler: "2 kg kartofler", "6 æg" (stk), "1,5 l mælk", "kartofler 2 kg", "hakket oksekød".
    """
    raw = plain_fractions(without_thousands(" ".join(text.split())))
    raw = tidy_amount(_ABOUT.sub("", raw))
    raw = _RANGE.sub(r"\1", raw)  # "3-4 gulerødder": regn ikke med mere, end der er
    thawless = _FROZEN.sub("", raw).strip(" ,.-")
    if thawless != raw and re.search(rf"[{_LETTER}]", thawless):
        return replace(parse_pantry_text(thawless), frozen=True)
    # "200 g + 1 pose ærter", som den står på lageret
    amount, plus, rest = raw.partition(" + ")
    if plus and (first := _ONLY_AMOUNT.match(amount)):
        other = parse_pantry_text(rest)
        if other.amount is None or not other.unit:
            raise ValueError("no amount")
        parts = [
            replace(other, amount=float(first["n"].replace(",", ".")), unit=first["u"].casefold())
        ]
        for new in other.parts():
            _add_part(parts, replace(new, more=()))
        return replace(other, more=()).with_parts(parts) or other
    if last := _TIMES_LAST.match(raw):
        raw = f"{last['c']} x {last['n']} {last['name']}"
    if times := _TIMES.match(raw):
        count, rest = int(times.group(1)), times.group(2)
        inner = parse_pantry_text(rest)
        if inner.amount is None:
            return parse_pantry_text(f"{count} {rest}")
        return replace(inner, amount=round(inner.amount * count, 4))
    for pattern in (_LEADING, _TRAILING):
        match = pattern.match(raw)
        if match is None:
            continue
        name = match.group("name").strip(" ,.-")
        if not name or not re.search(rf"[{_LETTER}]", name) or name.casefold() in UNIT_TABLE:
            continue
        amount = float(match.group("n").replace(",", "."))
        unit = (match.group("u") or "").casefold().rstrip(".")
        if unit and not (unit == "stk" and package_size(name)):
            return PantryItem(name=name, amount=amount, unit=match.group("u").casefold())
        return _without_unit(name, amount)
    words = [w for w in raw.casefold().split() if w.rstrip(".") not in UNIT_TABLE]
    if not any(re.search(rf"[{_LETTER}]", w) for w in words):
        raise ValueError("no name")
    return PantryItem(name=raw)


@dataclass(frozen=True, slots=True)
class PantryItem:
    name: str
    amount: float | None = None  # None = "har noget", mængde ukendt
    unit: str | None = None
    use_first: bool = True  # skal bruges først
    expires: date | None = None
    frozen: bool = False  # ligger i fryseren og skal tages op dagen før

    # Samme vare i en enhed, der ikke kan regnes om: "200 g + 1 pose ærter" -> ((1, "pose"),)
    more: tuple[tuple[float, str], ...] = ()

    def parts(self) -> list[PantryItem]:
        """Hver mængde for sig. Den første er tingens egen."""
        return [
            replace(self, more=()),
            *(replace(self, amount=a, unit=u, more=()) for a, u in self.more),
        ]

    def with_parts(self, parts: Iterable[PantryItem]) -> PantryItem | None:
        """Tingen med netop de mængder. None, når der ikke er flere."""
        kept = list(parts)
        if not kept:
            return None
        more = tuple((p.amount, p.unit) for p in kept[1:] if p.amount is not None and p.unit)
        return replace(self, amount=kept[0].amount, unit=kept[0].unit, more=more)

    def part_for(self, unit: str | None, name: str = "") -> int | None:
        """Den mængde, der kan regnes om til ``unit`` (kg, l eller stk). Samme enhed først."""
        bases = [p.base_amount() for p in self.parts()]
        if unit is None:
            return None
        for i, base in enumerate(bases):
            if base is not None and base.unit == unit:
                return i
        for i, base in enumerate(bases):
            if base and in_unit(name or self.name, base.value, base.unit, unit) is not None:
                return i
        return None

    def in_part(self, unit: str | None) -> PantryItem:
        """Tingen med kun den mængde, der passer til ``unit``, ellers dens egen."""
        base = to_base(1.0, unit) if unit else None
        return self.parts()[(self.part_for(base.unit) if base else None) or 0]

    def amount_text(self, language: str = "da") -> str:
        """Mængden som tekst, fx "2 kg" eller "200 g + 1 pose". Tom, når den ikke er kendt."""
        return " + ".join(t for p in self.parts() if (t := p._one_text(language)))

    def _one_text(self, language: str) -> str:
        base = self.base_amount()
        if base is not None and self.unit and self.amount is not None:
            plain = self.unit.casefold().rstrip(".") in {"stk", "stykke", "stykker", "pcs", "pc"}
            if base.unit == "stk" and not plain:
                return f"{self.amount:g} {self.unit}"  # "3 dåser", "1 pose"
            if base.unit == "l" and base.value < 1:
                return f"{round(base.value * 1000):g} ml"  # på lageret: liter eller ml, ikke dl
            return format_amount(base.value, base.unit, language)
        if self.amount is not None and self.unit:
            return f"{self.amount:g} {self.unit}"
        return ""

    def text(self, language: str = "da") -> str:
        """Hele tingen som tekst, fx "2 kg kartofler"."""
        amount = self.amount_text(language)
        return f"{amount} {self.name}" if amount else self.name

    def base_amount(self) -> Amount | None:
        if self.amount is None or not self.unit:
            return None
        return to_base(self.amount, self.unit)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "amount": self.amount,
            "unit": self.unit,
            "use_first": self.use_first,
            "expires": self.expires.isoformat() if self.expires else None,
            "frozen": self.frozen,
            **({"more": [list(m) for m in self.more]} if self.more else {}),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PantryItem:
        expires = data.get("expires")
        amount = float(data["amount"]) if data.get("amount") is not None else None
        unit = data.get("unit")
        name = str(data["name"])
        return cls(
            name=name,
            amount=amount,
            unit=unit,
            use_first=bool(data.get("use_first", True)),
            expires=date.fromisoformat(expires) if expires else None,
            frozen=bool(data.get("frozen", False)),
            more=tuple((float(a), str(u)) for a, u in data.get("more") or ()),
        ).measured()  # ældre lagre har "2 stk mælk"

    def measured(self) -> PantryItem:
        """Mælk og mel måles i liter og kilo, også når der står "2 stk mælk"."""
        if self.amount is None or self.unit != "stk" or not package_size(self.name):
            return self
        converted = _without_unit(self.name, self.amount)
        return replace(self, amount=converted.amount, unit=converted.unit)

    def step(self, pack: tuple[float, str] | None = None) -> tuple[float, str]:
        """Hvor meget "+" og "−" lægger til eller trækker fra.

        ``pack`` er pakken fra kvitteringen (kg eller l). Uden den: ½ l, ½ kg, 100 g/ml, 1 stk."""
        if pack is not None:
            own = to_base(1.0, self.unit) if self.unit else None
            if own is None and not self.unit:
                return pack
            if own is not None and own.unit == pack[1]:
                return round(pack[0] / own.value, 4), self.unit or pack[1]
        unit = (self.unit or "").casefold()
        if unit in ("l", "liter", "kg"):
            return 0.5, unit
        if unit in ("g", "gram", "ml"):
            return 100.0, unit
        if unit == "dl":
            return 1.0, unit
        if unit:
            return 1.0, unit
        size = package_size(self.name)
        return (size[0], size[1]) if size else (1.0, "stk")


def _add_part(parts: list[PantryItem], new: PantryItem) -> None:
    """Læg ``new`` til den mængde, den kan regnes om til, eller som en ny mængde."""
    more = new.base_amount()
    if more is None:
        return
    for i, part in enumerate(parts):
        base = part.base_amount()
        value = in_unit(new.name, more.value, more.unit, base.unit) if base else None
        if base is not None and value is not None:
            # To dåser mere er stadig dåser, ikke stk.
            keep = base.unit == "stk" and part.amount == base.value
            parts[i] = replace(
                part, amount=base.value + value, unit=part.unit if keep else base.unit
            )
            return
    parts.append(new)


@dataclass(slots=True)
class Pantry:
    items: list[PantryItem] = field(default_factory=list)

    def add(self, item: PantryItem) -> None:
        """Læg til lageret. Findes varen allerede, lægges mængden sammen. Kan de to enheder ikke
        regnes om til hinanden, står begge mængder der."""
        key = normalise_name(item.name)
        for i, existing in enumerate(self.items):
            if normalise_name(existing.name) != key:
                continue
            a, b = existing.base_amount(), item.base_amount()
            # Kommer der mere til af noget, der ligger i fryseren, regnes det hele for frosset,
            # og det friske kød får ikke fryserens indhold til at udløbe.
            frozen = existing.frozen or item.frozen
            dates = [existing.expires] if frozen else [existing.expires, item.expires]
            expires = min((d for d in dates if d), default=None)
            if a is not None and b is not None:
                parts = existing.parts()
                for new in item.parts():
                    _add_part(parts, new)
                merged = replace(
                    existing.with_parts(parts) or existing,
                    use_first=existing.use_first or item.use_first,
                    expires=expires,
                    frozen=frozen,
                )
            elif a is not None and b is None:
                # "kartofler" uden mængde siger ikke noget nyt om de 2 kg, der står der.
                merged = replace(
                    existing,
                    use_first=existing.use_first or item.use_first,
                    expires=expires,
                    frozen=frozen,
                )
            else:
                merged = replace(
                    item,
                    expires=expires,
                    frozen=frozen,
                )
            self.items[i] = merged
            return
        self.items.append(item)

    def get(self, name: str) -> PantryItem | None:
        """Tingen med præcis dette navn (store/små bogstaver er ligegyldige)."""
        key = normalise_name(name)
        return next((i for i in self.items if normalise_name(i.name) == key), None)

    def set_item(self, name: str, item: PantryItem | None) -> None:
        """Erstat tingen ``name`` med ``item``, eller fjern den, hvis ``item`` er None."""
        key = normalise_name(name)
        for i, existing in enumerate(self.items):
            if normalise_name(existing.name) == key:
                if item is None:
                    del self.items[i]
                else:
                    self.items[i] = item
                return
        if item is not None:
            self.items.append(item)

    def remove(self, name: str) -> bool:
        key = normalise_name(name)
        before = len(self.items)
        self.items = [i for i in self.items if normalise_name(i.name) != key]
        return len(self.items) < before

    def use_first(self, today: date, *, freezer: bool = False) -> list[PantryItem]:
        """Det, der skal bruges først: udløber snarest, derefter resten.

        Det i fryseren holder længe og haster ikke, så det er kun med, når det har en
        udløbsdato, eller når ``freezer`` er slået til."""
        wanted = [i for i in self.items if i.use_first and (freezer or not i.frozen or i.expires)]
        return sorted(wanted, key=lambda i: (i.expires or date.max, i.name.casefold()))

    def expiring(self, today: date, days: int) -> list[PantryItem]:
        """Ting, der er udløbet eller udløber inden for ``days`` dage. Snarest først."""
        if days < 0:
            return []
        limit = today + timedelta(days=days)
        found = [i for i in self.items if i.expires is not None and i.expires <= limit]
        return sorted(found, key=lambda i: (i.expires or date.max, i.name.casefold()))

    def prompt_items(
        self,
        today: date,
        language: str = "da",
        limit: int = MAX_PROMPT_ITEMS,
        *,
        freezer: bool = False,
    ) -> list[str]:
        """Det, der skal bruges først, som tekst til AI'en: "kartofler (2 kg)", udløb først."""
        lines: list[str] = []
        for item in self.use_first(today, freezer=freezer)[:limit]:
            details = [d for d in (item.amount_text(language),) if d]
            if item.expires:
                stamp = item.expires.strftime("%d.%m" if language == "da" else "%d/%m")
                details.append(msg(language, "pantry_expires", date=stamp))
            lines.append(f"{item.name} ({', '.join(details)})" if details else item.name)
        return lines

    def in_freezer(self, today: date, language: str = "da") -> list[str]:
        """Det i fryseren, der gerne må bruges, men ikke haster, som tekst til AI'en."""
        urgent = {normalise_name(i.name) for i in self.use_first(today)}
        return [
            i.text(language)
            for i in self.items
            if i.frozen and normalise_name(i.name) not in urgent
        ][:MAX_PROMPT_ITEMS]

    def without_freezer(self) -> Pantry:
        return Pantry([i for i in self.items if not i.frozen])

    def unused(
        self, today: date, ingredients: Iterable[str], *, freezer: bool = False
    ) -> list[PantryItem]:
        """Ting, der skulle bruges først, men ikke er i nogen af ingredienserne."""
        names = list(ingredients)
        return [
            item
            for item in self.use_first(today, freezer=freezer)
            if not any(name_matches(name, item.name) for name in names)
        ]

    def find(self, ingredient: str) -> PantryItem | None:
        from .names import same_item  # undgå ring-import

        wanted = same_item(ingredient)
        # Den helt rigtige vare går forud for en, der bare ligner.
        exact = {normalise_name(ingredient), normalise_name(wanted)}
        for item in self.items:
            if exact & {normalise_name(item.name), normalise_name(same_item(item.name))}:
                return item
        for item in self.items:
            if name_matches(ingredient, item.name) or name_matches(wanted, same_item(item.name)):
                return item
        return None

    def to_list(self) -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.items]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]] | None) -> Pantry:
        return cls([PantryItem.from_dict(d) for d in data or []])


def step_pantry_item(item: PantryItem, delta: float, unit: str | None = None) -> PantryItem:
    """Læg ``delta`` til (eller træk fra) en ting på lageret.

    ``unit`` er enheden for ``delta``; uden den gælder tingens egen enhed. "+½ l" på "1 l mælk"
    giver 1,5 l, og "-250 ml" giver 750 ml. En ting uden mængde ("rugbrød") kan også ændres:
    "−" betyder, at den er brugt op (mængden bliver 0, så tingen fjernes), og "+" giver den en
    mængde fra 0, i stk eller i varens normale enhed (liter for mælk)."""
    if item.amount is None or not item.unit:
        if delta <= 0:
            return replace(item, amount=0.0, unit=item.unit or "stk")
        return replace(item, amount=round(delta, 4), unit=unit or item.step()[1])
    if unit and unit.casefold() != item.unit.casefold():
        have, change = item.base_amount(), to_base(delta, unit)
        own = to_base(1.0, item.unit)
        if have is None or change is None or own is None or have.unit != change.unit:
            raise ValueError("unit")
        return replace(item, amount=round((have.value + change.value) / own.value, 4))
    return replace(item, amount=round(item.amount + delta, 4))


# Under så meget regnes en ting for brugt op og fjernes fra lageret.
_EMPTY = {"kg": 0.005, "l": 0.005, "stk": 0.05}


@dataclass(frozen=True, slots=True)
class Use:
    """Noget, en ret bruger: navnet, som varen hedder, og mængden i opskriftens enhed."""

    name: str
    amount: float
    unit: str


def in_unit(name: str, value: float, unit: str, wanted: str) -> float | None:
    """``value`` i ``unit`` omregnet til ``wanted`` (kg, l eller stk). None, hvis det ikke går."""
    if unit == wanted:
        return value
    from .shopping import piece_weight  # shopping bruger lageret: undgå ring-import

    weight = piece_weight(name)
    if weight:
        if unit == "stk" and wanted == "kg":
            return value * weight
        if unit == "kg" and wanted == "stk":
            return value / weight
    return None


def scale_item(item: PantryItem, base_left: float) -> PantryItem | None:
    """``item`` med ``base_left`` tilbage (i grundenhed). None, hvis den er brugt op."""
    base = item.base_amount()
    if base is None or item.amount is None:
        return item
    if base_left <= _EMPTY.get(base.unit, 0.0):
        return None
    ratio = base_left / base.value if base.value else 0.0
    return replace(item, amount=round(item.amount * ratio, 3))


def consume(pantry: Pantry, uses: Iterable[Use]) -> list[PantryItem]:
    """Træk det, der er brugt, fra lageret. Returnerer det, der blev trukket (så det kan lægges
    tilbage igen med ``Pantry.add``).

    Kun ting med en kendt mængde trækkes fra. "Vi har noget mel" bliver ved med at stå der,
    for vi ved ikke, hvornår det slipper op. Det samme gælder små mængder som "1 tsk salt".
    """
    taken: list[PantryItem] = []
    for use in uses:
        if use.unit.casefold() in SMALL_UNITS or use.amount <= 0:
            continue
        need = to_base(use.amount, use.unit)
        item = pantry.find(use.name)
        if need is None or item is None:
            continue
        index = item.part_for(need.unit, use.name)
        if index is None:
            continue
        parts = item.parts()
        have = parts[index].base_amount()
        wanted = in_unit(use.name, need.value, need.unit, have.unit) if have else None
        if have is None or wanted is None:
            continue
        used = min(wanted, have.value)
        if used <= 0:
            continue
        rest = scale_item(parts[index], have.value - used)
        taken.append(replace(parts[index], amount=round(used, 4), unit=have.unit))
        parts[index : index + 1] = [rest] if rest is not None else []
        pantry.set_item(item.name, item.with_parts(parts))
    return taken
