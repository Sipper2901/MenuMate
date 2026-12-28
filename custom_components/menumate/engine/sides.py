"""Det ved siden af aftensmaden, som AI'en finder på: madpakker, og forret og dessert til gæster.

Kravene er de samme som til ugens menu. Allergier, kost og undgå-listen kontrolleres i kode."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable

from .ai_output import BASE_SERVINGS, Dish, parse_dishes
from .allergy import prompt_line as allergy_line
from .avoid import avoided_in
from .diet import prompt_lines as diet_lines
from .diet import violation as diet_violation
from .doneness import safe_temps
from .history import same_dish
from .i18n import msg
from .kitchen import missing_machine
from .kitchen import prompt_lines as kitchen_lines
from .planner import GenerationResult
from .progress import report
from .service import PlanError, PlanSettings

LUNCH, STARTER, DESSERT = "lunch", "starter", "dessert"
KINDS = (LUNCH, STARTER, DESSERT)
MAX_MINUTES = {LUNCH: 30, STARTER: 45, DESSERT: 90}
ATTEMPTS = 3


def build_prompt(
    kind: str,
    count: int,
    settings: PlanSettings,
    *,
    context: Iterable[str] = (),
    use_first: Iterable[str] = (),
    already: Iterable[str] = (),
    wishes: str = "",
) -> str:
    lang = settings.language
    lines = [
        msg(lang, "prompt_role"),
        msg(lang, f"side_{kind}", count=count),
        msg(lang, "prompt_time", minutes=MAX_MINUTES[kind]),
        msg(lang, "prompt_units", servings=f"{BASE_SERVINGS:g}"),
        msg(lang, "prompt_title_match"),
        msg(lang, "prompt_core_temp"),
        *diet_lines(settings.diets, settings.spice, language=lang),
        *kitchen_lines(settings.kitchen, lang),
    ]
    if allergy := allergy_line(settings.allergies, lang):
        lines.append(allergy)
    if settings.avoid:
        lines.append(msg(lang, "prompt_avoid_items", items=", ".join(settings.avoid)))
    if context := list(context):
        lines.append(msg(lang, f"side_{kind}_context"))
        lines.extend(f"- {c}" for c in context)
    if items := ", ".join(use_first):
        lines.append(msg(lang, "side_stock", items=items))
    if names := ", ".join(already):
        lines.append(msg(lang, "prompt_already", items=names))
    if wishes.strip():
        lines.append(msg(lang, "prompt_wishes", text=wishes.strip()))
    lines.append(msg(lang, "prompt_json"))
    lines.append(msg(lang, "prompt_example", minutes=MAX_MINUTES[kind]))
    return "\n".join(lines)


def problem_with(dish: Dish, settings: PlanSettings) -> str | None:
    lang = settings.language
    if problem := settings.unsafe(dish) or diet_violation(dish, settings.diets, lang):
        return problem
    if item := avoided_in(dish, settings.avoid):
        return msg(lang, "rej_avoid", item=item)
    if machine := missing_machine(dish, settings.kitchen, lang):
        return msg(lang, "rej_machine", machine=machine)
    return None


async def make_sides(
    ask: Callable[[str], Awaitable[str]],
    kind: str,
    count: int,
    settings: PlanSettings,
    *,
    context: Iterable[str] = (),
    use_first: Iterable[str] = (),
    already: Iterable[str] = (),
    wishes: str = "",
) -> GenerationResult:
    """Op til ``count`` retter af slagsen. Kaster ``PlanError``, hvis der ikke kom nogen."""
    result = GenerationResult()
    context, use_first, already = list(context), list(use_first), list(already)
    lang = settings.language
    for attempt in range(1, ATTEMPTS + 1):
        missing = count - len(result.dishes)
        if missing <= 0:
            break
        result.attempts = attempt
        report("ask", asked=missing, have=len(result.dishes), want=count, attempt=attempt)
        taken = [*already, *(d.name for d in result.dishes)]
        answer = await ask(
            build_prompt(
                kind,
                missing,
                settings,
                context=context,
                use_first=use_first,
                already=[*taken, *(n for n, _ in result.rejected)],
                wishes=wishes,
            )
        )
        parsed = parse_dishes(answer, max_minutes=MAX_MINUTES[kind], language=lang)
        result.last_error = parsed.error
        result.rejected += parsed.rejected
        for raw in parsed.dishes:
            if len(result.dishes) >= count:
                break
            dish = settings.adapt(safe_temps(raw))
            if any(same_dish(dish.name, n) for n in (*already, *(d.name for d in result.dishes))):
                result.rejected.append((dish.name, msg(lang, "rej_duplicate")))
            elif problem := problem_with(dish, settings):
                result.rejected.append((dish.name, problem))
            else:
                result.dishes.append(dish)
    if not result.dishes:
        if not result.last_error and result.rejected:
            result.last_error = ": ".join(result.rejected[-1])
        raise PlanError(
            msg(lang, "side_failed", detail=result.last_error or msg(lang, "no_usable_dishes"))
        )
    result.complete = len(result.dishes) >= count
    return result
