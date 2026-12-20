"""Ugens menu: bed AI'en om retter, kontrollér dem, og sæt dem på ugens dage."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .ai_output import BASE_SERVINGS, Dish, parse_dishes
from .diet import Diet, prompt_lines
from .diet import violation as diet_violation
from .history import History, RepeatRules, same_dish

AskFn = Callable[[str], Awaitable[str]]


@dataclass(frozen=True, slots=True)
class PlanRequest:
    dinners: int = 7
    max_minutes: int = 45
    adults: int = 2
    children_ages: tuple[int, ...] = ()
    use_first: tuple[str, ...] = ()  # fra lageret
    liked: tuple[str, ...] = ()  # retter, der var hits
    featured_offers: tuple[str, ...] = ()  # fx "Kartofler 3,00 kr/kg (Netto)"
    wishes: str = ""  # fri tekst fra brugeren, fx "ingen fisk"
    diets: tuple[str, ...] = ()  # kostvalg, se ``diet.Diet``
    spice: str = "none"  # se ``diet.Spice``
    prefer_offers: bool = False  # sparemodus: byg retterne over de billige varer
    favorite_stores: tuple[str, ...] = ()  # faste butikker, hvor der altid skal handles
    only_stores: tuple[str, ...] = ()  # er sat, når indkøbet skal holdes til få butikker


@dataclass(frozen=True, slots=True)
class PlannedDinner:
    day: date
    dish: Dish

    def to_dict(self) -> dict[str, Any]:
        return {"day": self.day.isoformat(), "dish": self.dish.to_dict()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlannedDinner:
        return cls(date.fromisoformat(data["day"]), Dish.from_dict(data["dish"]))


@dataclass(slots=True)
class GenerationResult:
    dishes: list[Dish] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)
    attempts: int = 0
    complete: bool = False
    last_error: str | None = None


def build_prompt(
    request: PlanRequest,
    count: int,
    *,
    avoid: list[str],
    already: list[str],
) -> str:
    """Prompten er på dansk og beder om kun JSON. Ingen navne eller køn sendes til AI'en."""
    family = "1 voksen" if request.adults == 1 else f"{request.adults} voksne"
    if request.adults == 0:
        family = ""
    if request.children_ages:
        ages = ", ".join(str(a) for a in sorted(request.children_ages))
        count_text = (
            "1 barn" if len(request.children_ages) == 1 else f"{len(request.children_ages)} børn"
        )
        years = "år"
        family = f"{family} og {count_text}" if family else count_text
        family += f" i alderen {ages} {years}"

    diets = {Diet(d) for d in request.diets}
    kids = bool(request.children_ages) or Diet.KID_FRIENDLY in diets
    meat_free = bool(diets & {Diet.VEGETARIAN, Diet.VEGAN})
    variety = "grønt" if meat_free else "kød, fisk og grønt"
    lines = [
        "Du er en dansk madplanlægger. Svar altid på dansk.",
        f"Foreslå {count} forskellige aftensmadsretter til en husstand med {family}.",
        f"Hver ret må højst tage {request.max_minutes} minutter fra start til servering.",
        "Retterne skal være almindelig dansk hverdagsmad"
        + (", som børn også kan lide" if kids else "")
        + f", og må gerne variere i {variety}.",
        f"Skriv alle mængder til {BASE_SERVINGS:g} voksenportioner. "
        "Brug kun enhederne g, kg, ml, dl, l, stk, tsk, spsk, fed.",
    ]
    lines.extend(
        prompt_lines(request.diets, request.spice, has_children=bool(request.children_ages))
    )
    if request.featured_offers:
        if request.prefer_offers:
            lines.append(
                "Det vigtigste er, at maden bliver billig. Disse varer er på tilbud denne uge. "
                "Byg retterne over dem, så mange af ingredienserne som muligt står på listen, "
                "og undgå dyre ingredienser, der ikke gør en forskel:"
            )
        else:
            lines.append("Disse varer er billige denne uge. Brug gerne nogle af dem:")
        lines.extend(f"- {line}" for line in request.featured_offers)
    if request.favorite_stores:
        lines.append(
            "Husstanden handler altid i " + " og ".join(request.favorite_stores) + ". "
            "Lav retterne, så mindst to af hovedvarerne kan købes på tilbud dér."
        )
    if request.only_stores:
        lines.append(
            "Hele ugens indkøb skal kunne klares i disse butikker: "
            + ", ".join(request.only_stores)
            + ". Brug kun tilbud derfra."
        )
    if request.use_first:
        lines.append(
            "Disse ting er på lager og skal bruges først: " + ", ".join(request.use_first) + "."
        )
    if request.liked:
        lines.append(
            "Retter af denne slags er faldet i god smag: " + ", ".join(request.liked[:6]) + "."
        )
    if avoid:
        lines.append(
            "Foreslå IKKE disse retter, eller noget der ligner dem: " + ", ".join(avoid[:40]) + "."
        )
    if already:
        lines.append(
            "Disse retter er allerede valgt, så foreslå noget andet: " + ", ".join(already) + "."
        )
    if request.wishes.strip():
        lines.append("Ønsker: " + request.wishes.strip())

    lines.append(
        "Svar KUN med gyldig JSON, uden forklaring og uden kodeblokke, i dette format:\n"
        '{"dishes":[{"name":"Retnavn","minutes":30,"description":"Én sætning",'
        '"ingredients":[{"name":"hakket oksekød","amount":500,"unit":"g"}],'
        '"steps":["Første trin","Andet trin"]}]}'
    )
    return "\n".join(lines)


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
) -> GenerationResult:
    """Få nok gode retter ud af AI'en. Prøver igen, indtil der er nok, eller forsøgene er brugt.

    ``batch_size`` begrænser, hvor mange retter der bedes om ad gangen. Små portioner går
    hurtigere og er mere pålidelige på en lokal model, når der skal bruges mange retter.
    """
    result = GenerationResult()
    avoid = [name for name, _ in history.blocked_dishes(today, rules)] + list(extra_avoid or [])

    for attempt in range(1, max_attempts + 1):
        missing = request.dinners - len(result.dishes)
        if missing <= 0:
            break
        result.attempts = attempt
        # Bed om lidt flere end nødvendigt, så et par afvisninger ikke koster et nyt forsøg.
        asked = min(missing + 1, request.dinners + 1) if attempt == 1 else missing + 1
        if batch_size:
            asked = max(1, min(asked, batch_size))
        prompt = build_prompt(
            request,
            asked,
            avoid=avoid + [name for name, _ in result.rejected],
            already=[d.name for d in result.dishes],
        )
        answer = await ask(prompt)
        parsed = parse_dishes(answer, max_minutes=request.max_minutes)
        result.last_error = parsed.error
        result.rejected.extend(parsed.rejected)

        for dish in parsed.dishes:
            if len(result.dishes) >= request.dinners:
                break
            if any(same_dish(dish.name, d.name) for d in result.dishes):
                result.rejected.append((dish.name, "samme ret er allerede valgt"))
                continue
            problem = diet_violation(dish, request.diets)
            if problem:
                result.rejected.append((dish.name, problem))
                continue
            info = history.check(dish.name, today, rules)
            if info.blocked:
                result.rejected.append((dish.name, f"{info.reason.lower()}"))
                continue
            if any(same_dish(dish.name, name) for name in avoid):
                result.rejected.append((dish.name, "spærret"))
                continue
            result.dishes.append(dish)

    result.complete = len(result.dishes) >= request.dinners
    return result


def assign_days(dishes: list[Dish], start: date) -> list[PlannedDinner]:
    """Sæt retterne på dage. De længste retter lægges i weekenden, hvis der er en."""
    days = [start + timedelta(days=i) for i in range(len(dishes))]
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
