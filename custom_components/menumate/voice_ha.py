"""Stemmestyring gennem Home Assistants Assist, også med flere ting i én sætning.

Sætningerne ligger i ``engine/voice.py`` og bliver sat op af sig selv, så der skal ikke skrives
automationer. ``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from datetime import date, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, Context, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.script import ScriptRunResult
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.trigger import async_initialize_triggers
from homeassistant.util import dt as dt_util

from .const import CONF_VOICE, DOMAIN, WEEKDAYS
from .engine.ingredients import normalise_name
from .engine.lists import Row
from .engine.matcher import name_matches
from .engine.models import Verdict
from .engine.pantry import PantryItem, parse_pantry_text
from .engine.service import PlanError
from .engine.voice import SENTENCES, SLOW, Command, name_forms, parse, prompt, read_answer

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)

MAX_SPOKEN = 8  # så mange ting læses højst op
AI_WAIT = 20  # sekunder: tænker AI'en længere, kommer svaret som en besked
OLD_AUTOMATIONS = "menumate_assist_"  # fra docs/assist.yaml før 0.43.0


class VoiceMixin(_Base):
    def setup_voice(self) -> None:
        self._voice_unsub: list[CALLBACK_TYPE] = []
        self._voice_task: asyncio.Task[None] | None = None

    @property
    def voice_on(self) -> bool:
        return bool(self.options.get(CONF_VOICE, True))

    # --- lyt ------------------------------------------------------------------------------------

    @callback
    def listen_voice(self) -> None:
        """Sig til Assist, hvilke sætninger der er til MenuMate, når alt er startet."""
        if self.voice_on:
            self._voice_unsub.append(async_at_started(self.hass, self._add_sentences))

    @callback
    def async_stop_voice(self) -> None:
        for unsub in self._voice_unsub:
            unsub()
        self._voice_unsub = []
        if self._voice_task is not None and not self._voice_task.done():
            self._voice_task.cancel()

    async def _add_sentences(self, _hass: Any) -> None:
        if self._closed or "conversation" not in self.hass.config.components:
            return
        if any(
            str(s.attributes.get("id") or "").startswith(OLD_AUTOMATIONS) and s.state == "on"
            for s in self.hass.states.async_all("automation")
        ):
            # Ellers ville begge svare, og varerne blive sat på to gange.
            _LOGGER.warning(
                "Automationerne fra docs/assist.yaml er slået til, så den indbyggede "
                "stemmestyring er slået fra. Slet dem for at bruge den nye"
            )
            return
        unsub = await async_initialize_triggers(
            self.hass,
            [{"platform": "conversation", "command": list(SENTENCES[self.language])}],
            self._heard,
            DOMAIN,
            "MenuMate",
            _LOGGER.log,
        )
        if unsub is not None and self._closed:
            unsub()  # integrationen blev lukket imens
        elif unsub is not None:
            self._voice_unsub.append(unsub)

    async def _heard(
        self, run_variables: dict[str, Any], context: Context | None = None
    ) -> ScriptRunResult:
        try:
            reply = await self.async_say(str(run_variables["trigger"]["sentence"]))
        except Exception:
            _LOGGER.exception("Uventet fejl ved en stemmekommando")
            reply = self.tr("voice_failed")
        return ScriptRunResult(reply, None, {})

    # --- udfør ----------------------------------------------------------------------------------

    async def async_say(self, text: str) -> str:
        """Udfør det, der bliver sagt, og svar med en tekst, der kan læses højt."""
        today = dt_util.now().date()
        commands, unknown = parse(text, today, self.language)
        if unknown and not self.generating:
            return await self._ask_meaning(commands, unknown, today)
        return await self._do_all(commands, unknown)

    async def _ask_meaning(self, commands: list[Command], unknown: list[str], today: date) -> str:
        """Lad AI'en læse det, reglerne ikke forstod. Tager det lang tid, kommer svaret senere."""

        async def think() -> str:
            rest, left = ". ".join(unknown), unknown
            try:
                found = read_answer(await self.ask_ai(prompt(rest, today, self.language)))
            except PlanError as err:
                _LOGGER.debug("AI'en kunne ikke læse kommandoen: %s", err)
                found = []
            if found:
                left = []
            return await self._do_all([*commands, *found], left)

        task = self.hass.async_create_background_task(think(), name="menumate voice meaning")
        done, _ = await asyncio.wait({task}, timeout=AI_WAIT)
        if done:
            return task.result()

        async def later() -> None:
            try:
                reply = await task
            except Exception:
                _LOGGER.exception("Uventet fejl ved en stemmekommando")
                reply = self.tr("voice_failed")
            await self.async_send_notification(
                self.tr("voice_title"), reply, notification_id=f"{DOMAIN}_voice", level="now"
            )

        self.hass.async_create_background_task(later(), name="menumate voice reply")
        return self.tr("voice_thinking", chef=self.chef)

    async def _do_all(self, commands: list[Command], unknown: list[str]) -> str:
        replies: list[str] = []
        for command in commands:
            if command.kind not in SLOW:
                replies.append(await self._reply(command))
        slow = [c for c in commands if c.kind in SLOW]
        if slow:
            busy = self.generating or (self._voice_task is not None and not self._voice_task.done())
            if busy:
                replies.append(self.tr("busy"))
            else:
                self._voice_task = self.hass.async_create_background_task(
                    self._do_slow(slow), name="menumate voice"
                )
                replies.append(self.tr("voice_slow", chef=self.chef))
        if unknown:
            replies.append(self.tr("voice_unknown", text=", ".join(unknown)))
        text = " ".join(dict.fromkeys(r for r in replies if r))
        return text or self.tr("voice_nothing")

    async def _do_slow(self, commands: list[Command]) -> None:
        """Det, AI'en skal lave. Går det galt, kommer der en besked: svaret er givet."""
        for command in commands:
            try:
                await self._slow(command)
            except (HomeAssistantError, PlanError) as err:
                await self.async_send_notification(
                    self.tr("voice_title"), str(err), notification_id=f"{DOMAIN}_voice", level="now"
                )

    async def _slow(self, c: Command) -> None:
        today = dt_util.now().date()
        if c.kind == "generate":
            weekend = today.weekday() >= 5
            later = c.text == "next_week" or (not c.text and weekend)
            await self.async_generate(period="next_week" if later else "rest_of_week")
        elif c.kind == "easy":
            await self.async_easy_evening(c.day)
        elif c.kind == "swap":
            await self.async_replace(dates=[c.day or today], wishes=c.text or None)
        else:
            await self.async_adjust_dish(c.day or today, c.text)

    async def _reply(self, command: Command) -> str:
        """Én kommando. En fejl i den må ikke stoppe de andre."""
        run: Callable[[Command], Awaitable[str]] = getattr(self, f"_say_{command.kind}")
        try:
            return await run(command)
        except (HomeAssistantError, PlanError) as err:
            return f"{str(err).rstrip('.')}."

    # --- små hjælpere ---------------------------------------------------------------------------

    def _spoken(self, items: list[str]) -> str:
        """ "mælk, smør og ost". Er der mange, siges kun de første."""
        shown = items[:MAX_SPOKEN]
        if len(items) > len(shown):
            shown.append(self.tr("voice_more", n=len(items) - len(shown)))
        if len(shown) < 2:
            return "".join(shown)
        return f"{', '.join(shown[:-1])} {self.tr('voice_and')} {shown[-1]}"

    def _say_day(self, day: date) -> str:
        today = dt_util.now().date()
        if day == today:
            return self.tr("voice_today")
        if day == today + timedelta(days=1):
            return self.tr("voice_tomorrow")
        return self.tr("voice_on_day", day=WEEKDAYS[self.language][day.weekday()])

    def _done(self, key: str, items: list[str]) -> str:
        text = self.tr(f"{key}_one" if len(items) == 1 else key, items=self._spoken(items))
        return text[:1].upper() + text[1:]

    async def _each(
        self, key: str, items: Iterable[str], work: Callable[[str], Awaitable[Any]]
    ) -> str:
        """Gør det for hver vare. Går det galt med den ene, bliver de andre lavet alligevel."""
        done, wrong = [], []
        for text in items:
            try:
                await work(text)
            except (HomeAssistantError, PlanError) as err:
                wrong.append(f"{str(err).rstrip('.')}.")
            else:
                done.append(text)
        return " ".join([*([self._done(key, done)] if done else []), *dict.fromkeys(wrong)])

    def _in_pantry(self, name: str) -> PantryItem | None:
        for form in name_forms(name, self.language):
            if item := self.pantry.get(form) or self.pantry.find(form):
                return item
        return None

    def _on_list(self, name: str) -> Row | None:
        rows = [r for r in self.rows() if r.key not in self.checked]
        for form in name_forms(name, self.language):
            for row in rows:
                shown = row.item.name if row.item is not None else row.text
                if normalise_name(shown) == normalise_name(form):
                    return row
        for form in name_forms(name, self.language):
            for row in rows:
                shown = row.item.name if row.item is not None else row.text
                if name_matches(form, shown):
                    return row
        return None

    # --- spørgsmål ------------------------------------------------------------------------------

    async def _say_help(self, _c: Command) -> str:
        return self.tr("voice_help")

    async def _say_dish(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        dinner = next((d for d in self.dinners if d.day == day), None)
        when = self._say_day(day)
        if day in self.out_dates():
            return self.tr("voice_out", day=when)
        if dinner is None:
            coming = sorted((d for d in self.dinners if d.day > day), key=lambda d: d.day)
            if not coming:
                return self.tr("voice_no_dish", day=when)
            return self.tr(
                "voice_next_dish",
                day=when,
                dish=coming[0].dish.name,
                next=self._say_day(coming[0].day),
            )
        key = "voice_leftovers" if dinner.is_leftovers else "voice_dish"
        text = self.tr(key, day=when, dish=dinner.dish.name)
        if day == dt_util.now().date() and (start := self.start_time(dinner)) is not None:
            text += " " + self.tr("voice_start", time=f"{start:%H:%M}")
        return text

    async def _say_week(self, _c: Command) -> str:
        today = dt_util.now().date()
        coming = [d for d in self.dinners if d.day >= today]
        if not coming:
            return self.tr("voice_no_menu")
        names = WEEKDAYS[self.language]
        return ". ".join(f"{names[d.day.weekday()]}: {d.dish.name}" for d in coming[:7]) + "."

    async def _say_start(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            return self.tr("voice_no_dish", day=self._say_day(day))
        start = self.start_time(dinner)
        if start is None:
            return self.tr("voice_takes", dish=dinner.dish.name, minutes=dinner.dish.minutes)
        return self.tr("voice_start", time=f"{start:%H:%M}")

    async def _say_recipe(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            return self.tr("voice_no_dish", day=self._say_day(day))
        lines = self.dinner_attributes(dinner)["ingredients"]
        return self.tr("voice_recipe", dish=dinner.dish.name, items=", ".join(lines))

    async def _say_list(self, _c: Command) -> str:
        left = [
            r.item.name if r.item is not None else r.text
            for r in self.rows()
            if r.key not in self.checked and not (r.item and r.item.covered_by_pantry)
        ]
        return (
            self.tr("voice_list", items=self._spoken(left)) if left else self.tr("voice_list_empty")
        )

    async def _say_stock(self, c: Command) -> str:
        items = [i.text(self.language) for i in self.pantry.items if i.frozen or not c.frozen]
        return (
            self.tr("voice_stock", items=self._spoken(items))
            if items
            else self.tr("voice_stock_empty")
        )

    async def _say_have(self, c: Command) -> str:
        have, lack = [], []
        for name in c.items:
            item = self._in_pantry(name)
            if item is not None:
                have.append(item.text(self.language))
            else:
                lack.append(name)
        return " ".join(
            self.tr(key, items=self._spoken(found))
            for key, found in (("voice_have", have), ("voice_have_not", lack))
            if found
        )

    async def _say_expiring(self, _c: Command) -> str:
        today = dt_util.now().date()
        items = self.expiring(today) or self.pantry.use_first(today)
        names = [i.text(self.language) for i in items]
        return (
            self.tr("voice_expiring", items=self._spoken(names))
            if names
            else self.tr("voice_expiring_none")
        )

    async def _say_budget(self, _c: Command) -> str:
        data = self.economy()
        text = self.tr("voice_spent", amount=f"{data['spent']:.0f}")
        if self.budget > 0:
            text += " " + self.tr("voice_left", amount=f"{data.get('remaining') or 0:.0f}")
        return text

    async def _say_menu_cost(self, _c: Command) -> str:
        """Hvad menuens varer koster. Varer uden pris tæller med et skøn, og det bliver sagt."""
        if not self.dinners:
            return self.tr("voice_no_menu")
        text = self.tr("voice_menu_cost", amount=f"{self.shopping.total_with_guess:.0f}")
        if self.shopping.unpriced:
            text += " " + self.tr("voice_menu_guess")
        if (left := self.planned_left()) and round(left) != round(self.shopping.total_with_guess):
            text += " " + self.tr("voice_menu_left", amount=f"{left:.0f}")
        return text

    async def _say_who_cooks(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        name = self.cook_name(day)
        key = "voice_cook" if name else "voice_cook_none"
        return self.tr(key, name=name or "", day=self._say_day(day))

    # --- lister og lager ------------------------------------------------------------------------

    async def _say_add(self, c: Command) -> str:
        return await self._each("voice_added", c.items, self.async_add_shopping)

    async def _say_remove(self, c: Command) -> str:
        gone, missing = [], []
        for name in c.items:
            row = self._on_list(name)
            if row is None:
                missing.append(name)
                continue
            await self.async_remove_rows([row.key])
            gone.append(name)
        return self._both("voice_removed", gone, "voice_not_listed", missing)

    def _both(self, key: str, done: list[str], other: str, missing: list[str]) -> str:
        parts = [self._done(key, done)] if done else []
        if missing:
            parts.append(self._done(other, missing))
        return " ".join(parts)

    async def _say_stock_add(self, c: Command) -> str:
        add = partial(self.async_add_pantry_text, frozen=c.frozen)
        return await self._each("voice_frozen" if c.frozen else "voice_stocked", c.items, add)

    async def _say_bought(self, c: Command) -> str:
        """Står varen på listen, krydses den af. Ellers lægges den på lageret."""

        async def bought(text: str) -> None:
            try:
                name = parse_pantry_text(text).name
            except ValueError:
                name = text
            row = self._on_list(name)
            if row is not None:
                await self.async_set_done([row.key], True)
            if row is None or row.item is None:
                await self.async_add_pantry_text(text)

        return await self._each("voice_bought", c.items, bought)

    async def _say_used(self, c: Command) -> str:
        here, missing = [], []
        for text in c.items:
            try:
                name = parse_pantry_text(text).name
            except ValueError:
                name = text
            if self._in_pantry(name) is None:
                missing.append(name)
            else:
                here.append(text)

        async def used(text: str) -> None:
            try:
                said = parse_pantry_text(text)
            except ValueError:
                said = PantryItem(name=text)
            if (item := self._in_pantry(said.name)) is None:
                return  # sagt to gange
            if said.amount and said.unit and item.amount is not None:
                await self.async_update_pantry(item.name, delta=-said.amount, unit=said.unit)
            else:
                await self.async_remove_pantry(item.name)

        told = await self._each("voice_used", here, used)
        return " ".join(x for x in (told, self._both("", [], "voice_not_stocked", missing)) if x)

    async def _say_still(self, c: Command) -> str:
        found = [(name, self._in_pantry(name)) for name in c.items]
        here = [i.name for _, i in found if i is not None]
        if here:
            await self.async_answer_stock("yes", here)
        return self._both(
            "voice_still", here, "voice_not_stocked", [n for n, i in found if i is None]
        )

    async def _say_recalc(self, _c: Command) -> str:
        await self.async_refresh_list()
        return self.tr("voice_recalculated")

    async def _say_place(self, _c: Command) -> str:
        counts = await self.async_place_items()
        stores = [f"{n} {self.tr('voice_in')} {store}" for store, n in counts.items()]
        return self.tr("voice_placed", items=self._spoken(stores))

    async def _say_rema(self, _c: Command) -> str:
        sent = await self.async_send_to_rema()
        return self.tr("voice_rema", n=sent["added"] + sent["changed"])

    # --- menuen ---------------------------------------------------------------------------------

    async def _say_cooked(self, c: Command) -> str:
        await self.async_mark_cooked(c.day or dt_util.now().date())
        return self.tr("voice_cooked")

    async def _say_skip(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        await self.async_skip(day)
        return self.tr("voice_skipped", day=self._say_day(day))

    async def _say_eat_out(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        await self.async_eat_out(day)
        return self.tr("voice_eat_out", day=self._say_day(day))

    async def _say_eat_in(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        await self.async_eat_out(day, False)
        return self.tr("voice_eat_in", day=self._say_day(day))

    async def _say_guests(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        await self.async_set_guests(day, extra_adults=c.adults, extra_children=c.children)
        return self.tr("voice_guests", n=c.adults + c.children, day=self._say_day(day))

    async def _say_away(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        dinner = next((d for d in self.dinners if d.day == day), None)
        already = [p.name for p in self.persons if dinner and p.id in dinner.absent]
        await self.async_set_guests(day, absent=[*already, *c.items])
        names = [self._name(x) for x in c.items]
        return self.tr("voice_away", names=self._spoken(names), day=self._say_day(day))

    def _name(self, said: str) -> str:
        return next((p.name for p in self.persons if p.name.casefold() == said.casefold()), said)

    async def _say_cook(self, c: Command) -> str:
        day = c.day or dt_util.now().date()
        await self.async_set_cook(day, c.items[0])
        return self.tr("voice_cook", name=self._name(c.items[0]), day=self._say_day(day))

    async def _say_swap_days(self, c: Command) -> str:
        if c.day is None or c.other is None:
            raise ServiceValidationError(self.tr("say_which"))
        await self.async_swap_days(c.day, c.other)
        return self.tr("voice_swapped", a=self._say_day(c.day), b=self._say_day(c.other))

    async def _say_double(self, c: Command) -> str:
        await self.async_set_leftovers(c.day or dt_util.now().date())
        return self.tr("voice_double")

    async def _say_stop(self, _c: Command) -> str:
        await self.async_cancel()
        return self.tr("voice_stopped", chef=self.chef)

    async def _say_approve(self, _c: Command) -> str:
        await self.async_approve()
        return self.tr("voice_approved")

    async def _say_rate(self, c: Command) -> str:
        dish = None
        if c.day is not None:
            dish = next((d.dish.name for d in self.dinners if d.day == c.day), None)
        name = await self.async_rate(dish, Verdict(c.text), None)
        return self.tr("voice_rated", dish=name)

    async def _say_avoid(self, c: Command) -> str:
        return await self._each("voice_avoid", c.items, self.async_add_avoid)

    async def _say_favorite(self, c: Command) -> str:
        return await self._each("voice_favorite", c.items, self.async_add_favorite)

    async def _say_wish(self, c: Command) -> str:
        wishes = ", ".join(x for x in (self.next_wishes, c.text) if x)
        await self.async_set_wishes(next_menu=wishes)
        return self.tr("voice_wish", text=c.text)

    # --- ure ------------------------------------------------------------------------------------

    async def _say_timer(self, c: Command) -> str:
        await self.async_start_timer(c.minutes, c.text)
        if c.minutes == 1:
            return self.tr("voice_timer_one")
        minutes = f"{c.minutes:g}"
        if self.language == "da":
            minutes = minutes.replace(".", ",")
        return self.tr("voice_timer", minutes=minutes)

    async def _say_timer_stop(self, _c: Command) -> str:
        for timer in list(self.timers):
            await self.async_stop_timer(timer["id"])
        return self.tr("voice_timer_stopped")
