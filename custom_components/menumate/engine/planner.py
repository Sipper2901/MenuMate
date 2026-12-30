"""Ugens menu: bed AI'en om retter, kontrollér dem, og sæt dem på ugens dage."""

from __future__ import annotations

import math
import re
from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .ai_output import BASE_SERVINGS, Dish, parse_dishes
from .allergy import prompt_line as allergy_line
from .allergy import violation as allergy_violation
from .avoid import avoided_in
from .cold import is_cold
from .diet import Diet, prompt_lines
from .diet import violation as diet_violation
from .doneness import safe_temps
from .history import History, RepeatRules, same_dish
from .i18n import msg
from .kitchen import missing_machine
from .kitchen import prompt_lines as kitchen_lines
from .matcher import name_matches
from .progress import report
from .similarity import protein_of, too_similar
from .themes import fits

AskFn = Callable[[str], Awaitable[str]]


@dataclass(frozen=True, slots=True)
class PlanRequest:
    dinners: int = 7
    max_minutes: int = 45
    adults: int = 2
    children_ages: tuple[int, ...] = ()
    use_first: tuple[str, ...] = ()  # fra lageret
    freezer: tuple[str, ...] = ()  # i fryseren: må gerne bruges, men haster ikke
    # Ting på lageret, der bliver for gamle: retter med dem må gerne komme igen
    stock: tuple[str, ...] = ()
    liked: tuple[str, ...] = ()  # retter, der var hits
    featured_offers: tuple[str, ...] = ()  # fx "Kartofler 3,00 kr/kg (Netto)"
    regular_prices: tuple[str, ...] = ()  # det samme, men til normalpris: ikke på tilbud
    staples: tuple[str, ...] = ()  # det, der altid er i skabet
    wishes: str = ""  # fri tekst fra brugeren, fx "ingen fisk"
    diets: tuple[str, ...] = ()  # kostvalg, se ``diet.Diet``
    spice: str = "none"  # se ``diet.Spice``
    prefer_offers: bool = False  # sparemodus: byg retterne over de billige varer
    favorite_stores: tuple[str, ...] = ()  # faste butikker, hvor der altid skal handles
    only_stores: tuple[str, ...] = ()  # er sat, når indkøbet skal holdes til få butikker
    language: str = "da"  # sprog for hele menuen, også AI'ens svar
    organic: str = "off"  # "off" | "prefer" | "only"
    detail: str = "normal"  # "normal" | "detailed"
    avoid: tuple[str, ...] = ()  # ting, der ikke må være i maden, fx "svampe"
    soft_avoid: tuple[str, ...] = ()  # lært af bedømmelserne: bruges helst ikke
    max_cold: int | None = None  # højst så mange kolde retter (smørrebrød, salat); None = frit
    food_waste: tuple[str, ...] = ()  # nedsat i dag på grund af kort dato
    favorites: tuple[str, ...] = ()  # ting, I gerne vil have i maden tit, fx "kylling"
    always: tuple[str, ...] = ()  # ting, der skal i alle retter, hvor det passer, fx "hvidløg"
    seasoning: str = (
        "normal"  # hvor krydret (smag, ikke chili): "light" | "normal" | "rich" | "bold"
    )
    # Når tiden er forskellig fra dag til dag: ((minutter, antal retter), ...). Tom = kun max.
    time_limits: tuple[tuple[int, int], ...] = ()
    kitchen: tuple[str, ...] = ()  # køkkenmaskiner; tom = ingen kontrol
    feedback: tuple[str, ...] = ()  # færdige linjer om tidligere retter
    allergies: tuple[str, ...] = ()  # må aldrig være i maden, se ``allergy``
    season: tuple[str, ...] = ()  # frugt og grønt i sæson lige nu
    must: str = ""  # alle retterne skal være dette, fx "pizza" (en fast dag) eller "fisk"


@dataclass(frozen=True, slots=True)
class PlannedDinner:
    day: date
    dish: Dish
    # Ændringer til netop denne dag, når der kommer gæster, eller nogen ikke er med
    extra_adults: int = 0
    extra_children: int = 0
    absent: tuple[str, ...] = ()  # id'er på personer i husstanden, der ikke spiser med
    # Rester: dagen, retten blev lavet. Så laves der ikke mad, og der købes ikke ind til dagen,
    # men der laves mere den dag, retten blev lavet.
    leftovers_from: date | None = None
    # Så mange ekstra måltider til hele husstanden laves der til fryseren den dag
    freeze: int = 0
    # Et færdigt måltid fra fryseren (id). Så er ``leftovers_from`` dagen, det blev lavet.
    frozen: str = ""

    @property
    def has_changes(self) -> bool:
        return bool(self.extra_adults or self.extra_children or self.absent)

    @property
    def is_leftovers(self) -> bool:
        return self.leftovers_from is not None

    @property
    def counts(self) -> bool:
        """Skal dagen med i "det har vi spist"? Rester er en del af gårsdagens ret, men et måltid
        fra fryseren er spist den dag, det kommer på bordet."""
        return not self.is_leftovers or bool(self.frozen)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"day": self.day.isoformat(), "dish": self.dish.to_dict()}
        if self.has_changes:
            data["extra_adults"] = self.extra_adults
            data["extra_children"] = self.extra_children
            data["absent"] = list(self.absent)
        if self.leftovers_from is not None:
            data["leftovers_from"] = self.leftovers_from.isoformat()
        if self.freeze:
            data["freeze"] = self.freeze
        if self.frozen:
            data["frozen"] = self.frozen
        return data

    def eats_from(self, day: date) -> bool:
        """Er det rester fra ``day``? Et måltid fra fryseren er allerede lavet og tæller ikke."""
        return self.leftovers_from == day and not self.frozen

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlannedDinner:
        return cls(
            date.fromisoformat(data["day"]),
            Dish.from_dict(data["dish"]),
            int(data.get("extra_adults", 0)),
            int(data.get("extra_children", 0)),
            tuple(str(a) for a in data.get("absent", ())),
            date.fromisoformat(data["leftovers_from"]) if data.get("leftovers_from") else None,
            max(0, int(data.get("freeze") or 0)),
            str(data.get("frozen") or ""),
        )


@dataclass(slots=True)
class GenerationResult:
    dishes: list[Dish] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)
    attempts: int = 0
    complete: bool = False
    last_error: str | None = None
    cut_short: bool = False  # AI'en gik ned undervejs, men der var retter nok til en menu


def build_prompt(
    request: PlanRequest,
    count: int,
    *,
    avoid: list[str],
    already: list[str],
    recent: list[str] | None = None,
) -> str:
    """Prompten er på menuens sprog og beder om kun JSON. Ingen navne eller køn sendes."""
    lang = request.language
    family = ""
    if request.adults:
        family = msg(lang, "adult_one" if request.adults == 1 else "adult_many", n=request.adults)
    if request.children_ages:
        ages = ", ".join(str(a) for a in sorted(request.children_ages))
        n_children = len(request.children_ages)
        children = msg(lang, "child_one" if n_children == 1 else "child_many", n=n_children)
        joined = f"{family} {'og' if lang == 'da' else 'and'} {children}" if family else children
        family = msg(lang, "household_ages", family=joined, ages=ages)

    diets = {Diet(d) for d in request.diets}
    kids = bool(request.children_ages) or Diet.KID_FRIENDLY in diets
    meat_free = bool(diets & {Diet.VEGETARIAN, Diet.VEGAN})
    lines = [
        msg(lang, "prompt_role"),
        msg(lang, "prompt_ask", count=count, family=family),
        _time_line(request),
        msg(
            lang,
            "prompt_style",
            kids=msg(lang, "prompt_kids") if kids else "",
            variety=msg(lang, "variety_veg" if meat_free else "variety_all"),
        ),
        msg(lang, "prompt_units", servings=f"{BASE_SERVINGS:g}"),
        msg(lang, "prompt_variety"),
        msg(lang, "prompt_title_match"),
        msg(lang, "prompt_core_temp"),
    ]
    lines.extend(
        prompt_lines(
            request.diets, request.spice, has_children=bool(request.children_ages), language=lang
        )
    )
    if allergy := allergy_line(request.allergies, lang):
        lines.append(allergy)
    lines.extend(kitchen_lines(request.kitchen, lang))
    if request.must:
        lines.append(msg(lang, "prompt_must", text=request.must))
    if request.organic in ("prefer", "only"):
        lines.append(msg(lang, f"prompt_organic_{request.organic}"))
    if request.detail == "detailed":
        lines.append(msg(lang, "prompt_detailed"))
    if request.seasoning in ("light", "rich", "bold"):
        lines.append(msg(lang, f"prompt_seasoning_{request.seasoning}"))
    if request.favorites:
        lines.append(msg(lang, "prompt_like_items", items=", ".join(request.favorites)))
    if request.always:
        lines.append(msg(lang, "prompt_always", items=", ".join(request.always)))
    if request.avoid:
        lines.append(msg(lang, "prompt_avoid_items", items=", ".join(request.avoid)))
    if request.max_cold is not None:
        if request.max_cold <= 0:
            lines.append(msg(lang, "prompt_cold_none"))
        else:
            lines.append(msg(lang, "prompt_cold_max", n=request.max_cold))
    if request.soft_avoid:
        lines.append(msg(lang, "prompt_soft_avoid", items=", ".join(request.soft_avoid)))
    if request.use_first:
        # Det, brugeren selv har skrevet ind, går forud for alt andet.
        lines.append(msg(lang, "prompt_use_first", items=", ".join(request.use_first)))
    if request.freezer:
        lines.append(msg(lang, "prompt_freezer", items=", ".join(request.freezer)))
    if request.season:
        lines.append(msg(lang, "prompt_season", items=", ".join(request.season)))
    if request.featured_offers:
        lines.append(
            msg(lang, "prompt_offers_saving" if request.prefer_offers else "prompt_offers")
        )
        lines.extend(f"- {line}" for line in request.featured_offers)
    if request.regular_prices:
        lines.append(msg(lang, "prompt_regular"))
        lines.extend(f"- {line}" for line in request.regular_prices)
    if request.staples:
        lines.append(msg(lang, "prompt_staples", items=", ".join(request.staples)))
    if request.food_waste:
        lines.append(msg(lang, "prompt_waste", items=", ".join(request.food_waste)))
    joiner = " og " if lang == "da" else " and "
    if request.favorite_stores:
        lines.append(msg(lang, "prompt_favorites", stores=joiner.join(request.favorite_stores)))
    if request.only_stores:
        lines.append(msg(lang, "prompt_only_stores", stores=", ".join(request.only_stores)))
    if request.liked:
        lines.append(msg(lang, "prompt_liked", items=", ".join(request.liked[:6])))
    lines.extend(request.feedback)
    if avoid:
        # To pizzaer ligner altid hinanden: på en fast dag skal det bare være en anden udgave.
        key = "prompt_must_other" if request.must else "prompt_avoid"
        lines.append(msg(lang, key, items=", ".join(avoid[:40])))
    if recent:
        lines.append(msg(lang, "prompt_recent", items=", ".join(recent[:40])))
    if already:
        lines.append(msg(lang, "prompt_already", items=", ".join(already)))
    if request.wishes.strip():
        lines.append(msg(lang, "prompt_wishes", text=request.wishes.strip()))

    lines.append(msg(lang, "prompt_json"))
    lines.append(msg(lang, "prompt_example", minutes=request.max_minutes))
    return "\n".join(lines)


def uses_stock(dish: Dish, stock: tuple[str, ...]) -> bool:
    """Bruger retten noget på lageret, der ellers bliver for gammelt?"""
    return any(name_matches(i.match_name, item) for i in dish.ingredients for item in stock)


def _once(names: list[str]) -> list[str]:
    """Hver ret én gang: en ret på menuen står både i historikken og på den gamle menu."""
    kept: list[str] = []
    for name in names:
        if not any(same_dish(name, k) for k in kept):
            kept.append(name)
    return kept


def protein_cap(dinners: int) -> int:
    """Højst så mange retter med det samme hovedprotein (fx kylling) på en menu."""
    return max(2, math.ceil(dinners / 3))


async def generate_dishes(
    ask: AskFn,
    request: PlanRequest,
    history: History,
    rules: RepeatRules,
    today: date,
    *,
    max_attempts: int = 3,
    extra_avoid: list[str] | None = None,
    batch_size: int | None = None,
    recent: list[str] | None = None,
    enough: int | None = None,
    rescue: tuple[int, type[Exception]] | None = None,
) -> GenerationResult:
    """Få nok gode retter ud af AI'en. Prøver igen, indtil der er nok, eller forsøgene er brugt.

    ``batch_size`` begrænser, hvor mange retter der bedes om ad gangen. Små portioner går
    hurtigere og er mere pålidelige på en lokal model, når der skal bruges mange retter.
    ``enough``: så mange er nok til at stoppe. I sparemodus er puljen i forvejen større end menuen,
    så der bedes ikke om ekstra, og én afvist ret udløser ikke et nyt, langsomt kald.
    ``rescue``: (antal, fejl). Går AI'en ned med den fejl, bruges de retter, den nåede, hvis der
    er mindst så mange. Ellers var en halv times arbejde tabt på det sidste kald.
    """
    result = GenerationResult()
    cap = request.dinners if request.must else protein_cap(request.dinners)
    blocked = history.blocked_dishes(today, rules)
    avoid = [name for name, _ in blocked] + list(extra_avoid or [])
    # Spist for nylig: må gerne komme igen, hvis retten bruger noget, der ellers bliver for
    # gammelt. Det, nogen ikke kan lide, er stadig spærret.
    lately = [*(name for name, info in blocked if not info.disliked), *(recent or [])]
    if request.stock:
        avoid = [name for name, info in blocked if info.disliked] + list(extra_avoid or [])
    else:
        avoid += recent or []
    lately = _once(lately)
    enough = min(enough or request.dinners, request.dinners)

    for attempt in range(1, max_attempts + 1):
        missing = request.dinners - len(result.dishes)
        if len(result.dishes) >= enough:
            break
        result.attempts = attempt
        # Bed om lidt flere end nødvendigt, så et par afvisninger ikke koster et nyt forsøg.
        asked = missing if enough < request.dinners else missing + 1
        if batch_size:
            asked = max(1, min(asked, batch_size))
        prompt = build_prompt(
            request,
            asked,
            avoid=avoid + [name for name, _ in result.rejected],
            already=[d.name for d in result.dishes],
            recent=lately if request.stock else None,
        )
        report("ask", asked=asked, have=len(result.dishes), want=request.dinners, attempt=attempt)
        try:
            answer = await ask(prompt)
        except Exception as err:
            if rescue and isinstance(err, rescue[1]) and len(result.dishes) >= rescue[0]:
                result.cut_short = True
                break
            raise
        parsed = parse_dishes(answer, max_minutes=request.max_minutes, language=request.language)
        before, refused = len(result.dishes), len(result.rejected)
        result.last_error = parsed.error
        result.rejected.extend(parsed.rejected)

        for dish in parsed.dishes:
            if len(result.dishes) >= request.dinners:
                break
            if any(same_dish(dish.name, d.name) for d in result.dishes):
                result.rejected.append((dish.name, msg(request.language, "rej_duplicate")))
                continue
            twin = next((d for d in result.dishes if too_similar(dish, d)), None)
            if twin is not None:
                result.rejected.append(
                    (dish.name, msg(request.language, "rej_too_similar", other=twin.name))
                )
                continue
            saves = uses_stock(dish, request.stock)
            protein = protein_of(dish)
            most = cap + 1 if saves else cap
            if protein and sum(1 for d in result.dishes if protein_of(d) == protein) >= most:
                result.rejected.append(
                    (dish.name, msg(request.language, "rej_same_protein", protein=protein))
                )
                continue
            if (
                request.max_cold is not None
                and is_cold(dish)
                and sum(1 for d in result.dishes if is_cold(d)) >= request.max_cold
            ):
                result.rejected.append((dish.name, msg(request.language, "rej_too_cold")))
                continue
            problem = allergy_violation(
                dish, request.allergies, request.language
            ) or diet_violation(dish, request.diets, request.language)
            unwanted = avoided_in(dish, request.avoid) if not problem else None
            if unwanted:
                problem = msg(request.language, "rej_avoid", item=unwanted)
            if not problem and request.must and not fits(dish, request.must, request.language):
                problem = msg(request.language, "rej_theme", theme=request.must)
            if not problem:
                machine = missing_machine(dish, request.kitchen, request.language)
                if machine:
                    problem = msg(request.language, "rej_machine", machine=machine)
            if problem:
                result.rejected.append((dish.name, problem))
                continue
            info = history.check(dish.name, today, rules)
            if info.blocked and (info.disliked or not saves):
                why = info.reason.lower() if request.language == "da" else msg("en", "rej_blocked")
                result.rejected.append((dish.name, why))
                continue
            if any(same_dish(dish.name, name) for name in avoid) or (
                not saves and any(same_dish(dish.name, name) for name in lately)
            ):
                result.rejected.append((dish.name, msg(request.language, "rej_blocked")))
                continue
            result.dishes.append(safe_temps(dish))
        report(
            "got",
            have=len(result.dishes),
            want=request.dinners,
            new=len(result.dishes) - before,
            rejected=len(parsed.dishes) - (len(result.dishes) - before),
            why=tuple(result.rejected[refused:]),
        )

    if not result.dishes and not result.last_error and result.rejected:
        name, why = result.rejected[-1]
        result.last_error = f"{name}: {why}"
    result.complete = len(result.dishes) >= enough or result.cut_short
    return result


def _time_line(request: PlanRequest) -> str:
    """Tidsgrænsen til AI'en. Er den forskellig fra dag til dag, står det, hvor mange af hver."""
    lang = request.language
    limits = [(m, n) for m, n in request.time_limits if n > 0]
    if len({m for m, _ in limits}) <= 1:
        return msg(lang, "prompt_time", minutes=request.max_minutes)
    parts = [
        msg(lang, "prompt_time_part_one" if n == 1 else "prompt_time_part", n=n, minutes=m)
        for m, n in sorted(limits)
    ]
    sep = " og " if lang == "da" else " and "
    text = ", ".join(parts[:-1]) + sep + parts[-1]
    return msg(lang, "prompt_time_mixed", parts=text)


def time_limits(limits: list[int]) -> tuple[tuple[int, int], ...]:
    """[20, 20, 60] -> ((20, 2), (60, 1))."""
    return tuple((m, limits.count(m)) for m in sorted(set(limits)))


def fit_to_days(dishes: list[Dish], days: list[date], limit_for: Any) -> dict[date, Dish]:
    """Læg retterne på dagene, så de hurtige retter kommer på de dage med mindst tid.

    De korteste retter parres med de dage, der har den laveste grænse. Passer det slet ikke, er
    det den mindst dårlige fordeling. Ved lige meget tid kommer de længste retter i weekenden.
    """
    order = sorted(days, key=lambda d: (limit_for(d), d.weekday() >= 5, d))
    quick = sorted(dishes, key=lambda x: x.minutes)
    return dict(zip(order, quick, strict=False))


def menu_days(start: date, count: int, weekdays: tuple[int, ...] = ()) -> list[date]:
    """Dagene, menuen dækker. Uden ``weekdays`` er det ``count`` dage i træk fra ``start``.

    Med ``weekdays`` (0 = mandag) er det de valgte ugedage i ugen fra ``start``, fx mandag til
    fredag. Er der flere retter end valgte dage, fortsætter det i ugen efter."""
    if not weekdays:
        return [start + timedelta(days=i) for i in range(count)]
    wanted = set(weekdays)
    days: list[date] = []
    offset = 0
    while len(days) < count and offset < 7 * 4:
        day = start + timedelta(days=offset)
        if day.weekday() in wanted:
            days.append(day)
        offset += 1
    return days


def next_monday(today: date) -> date:
    return today + timedelta(days=7 - today.weekday())


def rest_of_week(today: date, dinners: int, weekdays: tuple[int, ...] = ()) -> list[date]:
    """Dagene fra ``today`` til og med søndag, som menuen skal dække. Tom, når der ingen er."""
    left = [d for d in range(today.weekday(), 7) if not weekdays or d in weekdays]
    if not weekdays:
        left = left[:dinners]
    return [today + timedelta(days=d - today.weekday()) for d in left]


_DAY_TEXT = r"(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[./]\d{1,2}(?:[./](?:\d{4}|\d{2}))?\.?)"
_SPAN = re.compile(rf"({_DAY_TEXT})\s*(?:-|–|til|to)\s*({_DAY_TEXT})(?![\d-])", re.IGNORECASE)
MAX_SPAN = 92  # dage i én periode


def bad_skip_dates(text: object) -> list[str]:
    """Det i feltet, der ikke kan læses som en dato eller en periode."""

    def usable(part: str) -> bool:
        return any(parse_skip_dates(part, date(y, 1, 1), 366) for y in _years(part))

    bad = []

    def span(match: re.Match[str]) -> str:
        if not (usable(match[1]) and usable(match[2])) or not _span_days(match[1], match[2]):
            bad.append(match[0])
        return " "

    rest = _SPAN.sub(span, str(text or ""))
    return bad + [p for p in re.split(r"[,;\s]+", rest) if p.strip(".") and not usable(p)]


def _years(part: str) -> tuple[int, ...]:
    if match := re.match(r"(\d{4})-", part):
        return (int(match[1]),)
    if match := re.match(r"\d{1,2}[./]\d{1,2}[./](\d{2,4})", part):
        return (int(match[1]) if int(match[1]) > 99 else 2000 + int(match[1]),)
    return (2027, 2028)  # hvert år; 29.02 findes kun i skudår


def _span_days(first: str, last: str) -> tuple[tuple[date, date], ...]:
    """Perioden "21.12-3.1" som datoer. Uden årstal gælder den hvert år."""

    def read(part: str, year: int) -> date | None:
        found = parse_skip_dates(part, date(year, 1, 1), 366)
        return next((d for d in found if d.year == year), None)

    with_year = [len(re.findall(r"\d+", p)) == 3 for p in (first, last)]
    if with_year[1] and not with_year[0]:  # "21.-" uden år før "27.12.2026"
        end = read(last, _years(last)[0])
        start = read(first, end.year) if end else None
        if start and end and start > end:
            start = read(first, end.year - 1)
        pairs = [(start, end)]
    else:
        pairs = []
        for year in _years(first) if with_year[0] else range(2020, 2100):
            start = read(first, year)
            end = read(last, _years(last)[0] if with_year[1] else year)
            if start and end and end < start and not with_year[1]:
                end = read(last, year + 1)
            pairs.append((start, end))
    return tuple((a, b) for a, b in pairs if a and b and 0 <= (b - a).days < MAX_SPAN)


DEFAULT_SKIP_DATES = ""  # ingen: der laves mad på alle de dage, der er valgt


def parse_skip_dates(text: object, start: date, span_days: int = 70) -> tuple[date, ...]:
    """Dage uden aftensmad fra ``start`` og ``span_days`` frem.

    "24.12" gælder hvert år, "24.12.2026" og "2026-12-24" kun den dag. "21.12-27.12" er alle
    dagene imellem. Ugyldigt springes over."""
    found: set[date] = set()
    end = start + timedelta(days=span_days)

    def span(match: re.Match[str]) -> str:
        for first, last in _span_days(match[1], match[2]):
            day = max(first, start)
            while day <= min(last, end):
                found.add(day)
                day += timedelta(days=1)
        return " "

    for part in re.split(r"[,;\s]+", _SPAN.sub(span, str(text or ""))):
        part = part.strip().rstrip(".")
        if not part:
            continue
        match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", part)
        if match:
            y, m, d = (int(x) for x in match.groups())
            candidates = [(y, m, d)]
        else:
            match = re.fullmatch(r"(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?", part)
            if not match:
                continue
            d, m = int(match.group(1)), int(match.group(2))
            if match.group(3):
                y = int(match.group(3))
                candidates = [(y if y > 99 else 2000 + y, m, d)]
            else:
                candidates = [(start.year, m, d), (start.year + 1, m, d)]
        for y, m, d in candidates:
            try:
                day = date(y, m, d)
            except ValueError:
                continue
            if start <= day <= end:
                found.add(day)
    return tuple(sorted(found))


def leftovers_source(
    days: list[date], choice: str, rng: Any = None, fixed: Collection[date] = ()
) -> date | None:
    """Dagen, den store ret laves, så resterne kan spises dagen efter.

    ``choice`` er "off", "random" eller en ugedag ("0" = mandag). Dagen efter skal også være på
    menuen. Passer den valgte ugedag ikke, bruges en tilfældig dag i stedet. ``fixed`` er faste
    dage: de skal have deres egen ret og kan ikke være rester."""
    if choice in ("", "off"):
        return None
    on_menu = set(days)
    possible = [
        d
        for d in days
        if d + timedelta(days=1) in on_menu
        and d not in fixed
        and d + timedelta(days=1) not in fixed
    ]
    if not possible:
        return None
    if choice.isdigit():
        wanted = [d for d in possible if d.weekday() == int(choice)]
        if wanted:
            return wanted[0]
    import random

    return (rng or random).choice(possible)


def with_leftovers(
    dishes: list[Dish], days: list[date], source: date, limit_for: Any = None
) -> list[PlannedDinner]:
    """Læg retterne på ``days``, men lad dagen efter ``source`` være rester fra ``source``.

    Der skal være én ret færre end dage. Den længste ret laves på ``source``: en stor ret.
    Med ``limit_for`` (tid pr. dag) er det den længste ret, der kan nås den dag."""
    following = source + timedelta(days=1)
    cook_days = [d for d in days if d != following]
    if limit_for is not None and dishes:
        quick = [i for i, x in enumerate(dishes) if x.minutes <= limit_for(source)]
        pick = quick or range(len(dishes))
        big = (
            max(pick, key=lambda i: dishes[i].minutes)
            if quick
            else min(pick, key=lambda i: dishes[i].minutes)
        )
        rest = [x for i, x in enumerate(dishes) if i != big]
        slots = fit_to_days(rest, [d for d in cook_days if d != source], limit_for)
        slots[source] = dishes[big]
        planned = [PlannedDinner(d, slots[d]) for d in cook_days if d in slots]
        planned.append(PlannedDinner(following, slots[source], leftovers_from=source))
        return sorted(planned, key=lambda p: p.day)
    longest = max(range(len(dishes)), key=lambda i: dishes[i].minutes) if dishes else 0
    order = [dishes[longest], *(d for i, d in enumerate(dishes) if i != longest)]
    slots: dict[date, Dish] = {source: order[0]}
    rest = iter(order[1:])
    for day in cook_days:
        if day != source:
            dish = next(rest, None)
            if dish is not None:
                slots[day] = dish
    planned = [PlannedDinner(d, slots[d]) for d in cook_days if d in slots]
    planned.append(PlannedDinner(following, slots[source], leftovers_from=source))
    return sorted(planned, key=lambda p: p.day)


def assign_days(
    dishes: list[Dish],
    start: date,
    weekdays: tuple[int, ...] = (),
    limit_for: Any = None,
    days: list[date] | None = None,
) -> list[PlannedDinner]:
    """Sæt retterne på dage. De længste retter lægges i weekenden, hvis der er en.

    Med ``limit_for`` (tid pr. dag) kommer de hurtige retter på de dage med mindst tid. Med
    ``days`` bruges netop de dage (fx uden juleaften)."""
    days = (
        list(days)[: len(dishes)] if days is not None else menu_days(start, len(dishes), weekdays)
    )
    dishes = dishes[: len(days)]
    if limit_for is not None:
        slots = fit_to_days(dishes, days, limit_for)
        return [PlannedDinner(d, slots[d]) for d in days if d in slots]
    weekend = [i for i, d in enumerate(days) if d.weekday() >= 5]
    if not weekend:
        return [PlannedDinner(d, dish) for d, dish in zip(days, dishes, strict=True)]

    by_length = sorted(range(len(dishes)), key=lambda i: dishes[i].minutes, reverse=True)
    slots: dict[int, Dish] = {}
    longest = [dishes[i] for i in by_length[: len(weekend)]]
    for slot, dish in zip(weekend, longest, strict=True):
        slots[slot] = dish
    rest = [d for d in dishes if not any(d is x for x in longest)]
    iterator = iter(rest)
    for i in range(len(dishes)):
        if i not in slots:
            slots[i] = next(iterator)
    return [PlannedDinner(days[i], slots[i]) for i in range(len(dishes))]
