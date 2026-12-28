"""Ret retten: behold dagens ret, og ændr kun det, der bliver skrevet, fx "uden rødkål".

AI'en skriver opskriften om. Koden kontrollerer bagefter, at det stadig er den samme ret, at det,
der skulle væk, er væk, og at kost, undgå-listen og køkkenmaskinerne er overholdt.
"""

from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from .ai_output import Dish, parse_dishes
from .allergy import prompt_line as allergy_line
from .avoid import avoided_in
from .diet import prompt_lines as diet_lines
from .diet import violation as diet_violation
from .doneness import safe_temps
from .i18n import msg
from .ingredients import normalise_name
from .kitchen import missing_machine
from .kitchen import prompt_lines as kitchen_lines
from .matcher import name_matches
from .progress import report

if TYPE_CHECKING:
    from .service import PlanSettings

MAX_CHANGE = 200
ATTEMPTS = 2
MIN_KEPT = 0.5  # så stor en del af de gamle ingredienser skal stadig være der
MAX_MINUTES = 240
_WITHOUT = re.compile(
    r"\b(?:uden|ingen|fjern|drop|i stedet for|erstat|udskift"
    r"|without|no|remove|skip|instead of|replace)\s+"
    r"(.+?)(?=\s+(?:men|og|med|i stedet|but|and|with|instead)\b|[,.;]|$)",
    re.IGNORECASE,
)
_SMALL = frozenset({"den", "det", "de", "at", "så", "meget", "mere", "for", "the", "any", "much"})


class AdjustError(Exception):
    """AI'en kunne ikke rette retten. Teksten kan vises til brugeren."""


@dataclass(frozen=True, slots=True)
class Diff:
    removed: tuple[str, ...]
    added: tuple[str, ...]


def without(change: str) -> list[str]:
    """Det, der skal væk: "uden rødkål, men med broccoli" -> ["rødkål"], og
    "ris i stedet for kartofler" -> ["kartofler"].

    Kun korte navne: "uden at det bliver for stærkt" er ikke en vare."""
    found = []
    for hit in _WITHOUT.finditer(change):
        text = normalise_name(hit.group(1))
        words = text.split()
        if 1 <= len(words) <= 2 and not _SMALL & set(words):
            found.append(text)
    return found


def _mentions(item: str, text: str) -> bool:
    """Står varen i teksten? "Rist løgene" har ikke ris i sig, og "friske" heller ikke."""
    if len(item) > 4:
        return re.search(rf"\b{re.escape(item)}", text) is not None
    ending = r"(?:e?ne|e?rne|e?n|et|er)?"
    return re.search(rf"\b{re.escape(item)}{ending}\b", text) is not None


def _same(a: str, b: str) -> bool:
    return normalise_name(a) == normalise_name(b) or name_matches(a, b) or name_matches(b, a)


def diff(old: Dish, new: Dish) -> Diff:
    before = [i.name for i in old.ingredients]
    after = [i.name for i in new.ingredients]
    return Diff(
        tuple(x for x in before if not any(_same(x, y) for y in after)),
        tuple(y for y in after if not any(_same(x, y) for x in before)),
    )


def _recipe(dish: Dish) -> str:
    rows = []
    for i in dish.ingredients:
        row: dict[str, Any] = {"name": i.name, "amount": i.amount, "unit": i.unit}
        if i.name_da:
            row["name_da"] = i.name_da
        rows.append(row)
    return json.dumps(
        {
            "name": dish.name,
            "minutes": dish.minutes,
            "description": dish.description,
            "ingredients": rows,
            "steps": list(dish.steps),
        },
        ensure_ascii=False,
    )


def build_prompt(dish: Dish, change: str, settings: PlanSettings, problem: str = "") -> str:
    lang = settings.language
    lines = [
        msg(lang, "adjust_ask", dish=dish.name, change=change),
        msg(lang, "adjust_recipe", recipe=_recipe(dish), servings=f"{dish.base_servings:g}"),
        *diet_lines(settings.diets, settings.spice, language=lang),
        *kitchen_lines(settings.kitchen, lang)[:1],
        msg(lang, "prompt_title_match"),
        msg(lang, "prompt_core_temp"),
    ]
    if settings.avoid:
        lines.append(msg(lang, "prompt_avoid_items", items=", ".join(settings.avoid)))
    if allergy := allergy_line(settings.allergies, lang):
        lines.append(allergy)
    if problem:
        lines.append(msg(lang, "adjust_again", problem=problem))
    lines.append(msg(lang, "prompt_json"))
    return "\n".join(lines)


def check(old: Dish, new: Dish, change: str, settings: PlanSettings) -> str | None:
    """Hvorfor forslaget ikke kan bruges, ellers None."""
    lang = settings.language
    if unsafe := settings.unsafe(new):
        return unsafe
    for item in without(change):
        texts = [*(s.casefold() for s in new.steps), normalise_name(new.name)]
        if avoided_in(new, (item,)) or any(_mentions(item, t) for t in texts):
            return msg(lang, "adjust_still", item=item)
    kept = len(old.ingredients) - len(diff(old, new).removed)
    if old.ingredients and kept / len(old.ingredients) < MIN_KEPT:
        return msg(lang, "adjust_other")
    problem = diet_violation(new, settings.diets, lang)
    if problem:
        return problem
    # Havde den gamle ret det allerede, har I selv valgt det (fx jeres egen opskrift).
    unwanted = avoided_in(new, settings.avoid)
    if unwanted and avoided_in(old, (unwanted,)) is None:
        return msg(lang, "rej_avoid", item=unwanted)
    machine = missing_machine(new, settings.kitchen, lang)
    if machine and missing_machine(old, settings.kitchen, lang) != machine:
        return msg(lang, "rej_machine", machine=machine)
    return None


async def adjust_dish(
    ask: Callable[[str], Awaitable[str]], dish: Dish, change: str, settings: PlanSettings
) -> Dish:
    """Den samme ret med ændringen. Kaster AdjustError, hvis AI'en ikke rammer det."""
    problem = ""
    for _ in range(ATTEMPTS):
        report("adjust", dish=dish.name)
        answer = await ask(build_prompt(dish, change, settings, problem))
        parsed = parse_dishes(answer, max_minutes=MAX_MINUTES, language=settings.language)
        if not parsed.dishes:
            problem = parsed.error or (parsed.rejected[-1][1] if parsed.rejected else "")
            continue
        new = replace(
            settings.adapt(safe_temps(parsed.dishes[0])),
            base_servings=dish.base_servings,
            own=False,
        )
        problem = check(dish, new, change, settings) or ""
        if not problem:
            return new
    raise AdjustError(problem or msg(settings.language, "ai_no_dishes"))
