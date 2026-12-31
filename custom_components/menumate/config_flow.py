"""Opsætning og indstillinger."""

from __future__ import annotations

import re
import uuid
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import mates, post
from .const import (
    CONF_AI_ENTITY,
    CONF_AI_REVIEW,
    CONF_AI_SPARE,
    CONF_APPROVE_FIRST,
    CONF_AUTO,
    CONF_AUTO_CONSUME,
    CONF_AUTO_HOUR,
    CONF_AUTO_WEEKDAY,
    CONF_AVOID,
    CONF_BARCODE_LOOKUP,
    CONF_BOUGHT_TO_PANTRY,
    CONF_BUDGET,
    CONF_BUSY_CALENDARS,
    CONF_CHANGE_NOTICE,
    CONF_CHEF_NAME,
    CONF_COLD_MAX,
    CONF_COOKS,
    CONF_DETAIL,
    CONF_DIETS,
    CONF_DINNERS,
    CONF_DISLIKE_FOREVER,
    CONF_DISLIKE_WEEKS,
    CONF_EASY_MINUTES,
    CONF_EXPIRY_DAYS,
    CONF_EXPIRY_HOUR,
    CONF_EXTERNAL_LIST,
    CONF_EXTERNAL_WRITE,
    CONF_FAIL_TARGET,
    CONF_FAVORITE_STORES,
    CONF_FIXED_DAYS,
    CONF_FIXED_DAYS_ON,
    CONF_FOOD_WASTE,
    CONF_FREEZER_FIRST,
    CONF_HISTORY_DAYS,
    CONF_IN_SEASON,
    CONF_INCLUDE_ONLINE,
    CONF_KITCHEN,
    CONF_LANGUAGE,
    CONF_LEFTOVERS_DAY,
    CONF_MAX_MINUTES,
    CONF_MAX_STORES,
    CONF_MEAT_PACKS,
    CONF_MENU_DAYS,
    CONF_MILK,
    CONF_NOTIFY,
    CONF_NOTIFY_TARGET,
    CONF_ORGANIC,
    CONF_PERSONS,
    CONF_POOL_FACTOR,
    CONF_PREFERRED,
    CONF_PRICE_WATCH,
    CONF_RADIUS,
    CONF_REMA_ACCOUNTS,
    CONF_REMA_PRICES,
    CONF_REPEAT_WEEKS,
    CONF_SALLING_KEY,
    CONF_SALLING_STORES,
    CONF_SKIP_DATES,
    CONF_SPICE,
    CONF_STAPLES,
    CONF_STOCK_CHECK,
    CONF_STOCK_DAYS,
    CONF_STOCK_REPEAT,
    CONF_STORE_KM,
    CONF_STORE_MINUTES,
    CONF_STORE_NOTICE,
    CONF_STORE_ORDER,
    CONF_STORE_SKIP_ZONES,
    CONF_THAW,
    CONF_THAW_HOUR,
    CONF_TIMER_LIGHTS,
    CONF_TOWN,
    CONF_USE_APP_PRICE,
    CONF_VOICE,
    CONF_WEEK_REPORT,
    CONF_WEEKLY,
    CONF_WISHES,
    DEFAULT_AUTO_HOUR,
    DEFAULT_AUTO_WEEKDAY,
    DEFAULT_DINNERS,
    DEFAULT_DISLIKE_WEEKS,
    DEFAULT_EASY_MINUTES,
    DEFAULT_EXPIRY_DAYS,
    DEFAULT_EXPIRY_HOUR,
    DEFAULT_MAX_MINUTES,
    DEFAULT_POOL_FACTOR,
    DEFAULT_RADIUS_KM,
    DEFAULT_REPEAT_WEEKS,
    DEFAULT_STORE_KM,
    DEFAULT_STORE_MINUTES,
    DEFAULT_THAW_HOUR,
    DOMAIN,
    FOOD_WASTE_CHOICES,
    MAX_BUDGET,
)
from .engine.aisles import format_order, parse_order
from .engine.archive import DEFAULT_KEEP_DAYS, KEEP_CHOICES, valid_keep_days
from .engine.avoid import format_avoid, parse_avoid
from .engine.cold import DEFAULT_MAX_COLD
from .engine.diet import Diet, Spice, valid_diets, valid_spice
from .engine.ingredients import DEFAULT_STAPLES
from .engine.kitchen import parse_kitchen
from .engine.milk import MILK_CHOICES, valid_milk
from .engine.models import Kind, Person, Sex
from .engine.packs import MEAT_PACKS_KG, format_packs, parse_packs
from .engine.planner import DEFAULT_SKIP_DATES, bad_skip_dates
from .engine.stockcheck import DEFAULT_DAYS, MAX_DAYS, valid_days
from .engine.stores import MAX_FAVORITES, clean_favorites, store_choices
from .engine.themes import (
    clean_themes,
    clean_weekly,
    format_themes,
    format_weekly,
    parse_themes,
    parse_weekly,
)
from .rema_app import (
    MAX_ACCOUNTS,
    RemaAppError,
    RemaLoginError,
    async_check_login,
    clean_accounts,
    make_account,
)
from .saved import FROM, async_saved
from .targets import notify_options, notify_targets

SEX_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[s.value for s in Sex],
        translation_key="sex",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
KIND_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[k.value for k in Kind],
        translation_key="kind",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
# Til nye personer: "Efter alder" er standard, så et barn ikke ved en fejl regnes som voksen.
KIND_AUTO = "auto"
NEW_KIND_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[KIND_AUTO, *(k.value for k in Kind)],
        translation_key="kind",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
DIET_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[d.value for d in Diet],
        translation_key="diet",
        multiple=True,
        mode=selector.SelectSelectorMode.LIST,
    )
)
SPICE_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[s.value for s in Spice],
        translation_key="spice",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
POOL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=["1", "2", "3"],
        translation_key="pool",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
MAX_STORES_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=["0", "1", "2", "3", "4", "5"],
        translation_key="max_stores",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
LANGUAGE_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=["auto", "da", "en"],
        translation_key="language",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
ORGANIC_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=["off", "prefer", "only"],
        translation_key="organic",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
DETAIL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=["normal", "detailed"],
        translation_key="detail",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
AGE_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(min=0, max=120, step=1, mode=selector.NumberSelectorMode.BOX)
)
RADIUS_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=1, max=50, step=1, unit_of_measurement="km", mode=selector.NumberSelectorMode.SLIDER
    )
)

MILK_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=list(MILK_CHOICES),
        translation_key="milk",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)
WEEKDAY_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[str(i) for i in range(7)],
        translation_key="weekday",
        mode=selector.SelectSelectorMode.DROPDOWN,
    )
)


ADULT = 30  # når alderen ikke er skrevet


def _make_person(user_input: dict[str, Any]) -> dict[str, Any]:
    return Person(
        id=uuid.uuid4().hex[:8],
        name=str(user_input["name"]).strip(),
        sex=Sex(user_input.get("sex", Sex.OTHER.value)),
        age=int(user_input["age"]),
        age_as_of=dt_util.now().date(),
        kind=Kind(user_input["kind"])
        if user_input.get("kind") in (Kind.ADULT.value, Kind.CHILD.value)
        else None,
    ).to_dict()


def _validate_person(user_input: dict[str, Any], existing: list[dict[str, Any]]) -> dict[str, str]:
    name = str(user_input.get("name", "")).strip()
    if not name:
        return {"name": "name_required"}
    if any(p["name"].casefold() == name.casefold() for p in existing):
        return {"name": "name_exists"}
    return {}


_AGE = re.compile(r"[\s(:]*(\d{1,3})(?:[.,]\d+)?\s*(?:år|aar|years?|y)?\s*\)?\s*$", re.I)


def parse_household(adults: Any, children: Any) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """ "Mette, Jonas" og "Alma 6, Karl 3" bliver til personer. Børn skal have en alder."""
    persons: list[dict[str, Any]] = []
    for field, text in (("adults", adults), ("children", children)):
        for part in re.split(r"[,;\n]| og | and |&", str(text or "")):
            if not (row := " ".join(part.split())):
                continue
            found = _AGE.search(row)
            name = row[: found.start()].strip() if found else row
            age = int(found[1]) if found else None
            if not name:
                return [], {field: "name_required"}
            if any(p["name"].casefold() == name.casefold() for p in persons):
                return [], {field: "name_exists"}
            if field == "children" and (age is None or age > 25):
                return [], {field: "child_age"}
            if age is not None and age > 120:
                return [], {field: "name_required"}
            kind = Kind.CHILD if field == "children" else Kind.ADULT
            persons.append(
                _make_person(
                    {"name": name[:60], "age": ADULT if age is None else age, "kind": kind.value}
                )
            )
    return persons, {} if persons else {"adults": "name_required"}


class MenuMateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Guiden: ét emne ad gangen. Alt kan ændres bagefter under Konfigurér."""

    VERSION = 1

    def __init__(self) -> None:
        self._options: dict[str, Any] = {CONF_PERSONS: []}
        self._saved: dict[str, Any] | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MenuMateOptionsFlow:
        return MenuMateOptionsFlow()

    @property
    def _da(self) -> bool:
        return self.hass.config.language.startswith("da")

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        self._saved = await async_saved(self.hass)
        if self._saved is not None:
            names = [str(p.get("name") or "") for p in self._saved["options"][CONF_PERSONS]]
            return self.async_show_menu(
                step_id="user",
                menu_options=["restore", "people"],
                description_placeholders={
                    "persons": ", ".join(names),
                    "date": str(self._saved.get("saved_at") or ""),
                },
            )
        return await self.async_step_people()

    async def async_step_restore(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Brug indstillingerne og lageret fra før, integrationen blev slettet."""
        if self._saved is None:
            return await self.async_step_people()
        return self.async_create_entry(
            title="MenuMate",
            data={FROM: str(self._saved.get("entry_id") or "")},
            options=dict(self._saved["options"]),
            description="restored",
        )

    async def async_step_people(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Alt det nødvendige på én side. Resten har gode standardvalg."""
        errors: dict[str, str] = {}
        given = user_input
        if given is None:  # gæt på det, Home Assistant allerede ved
            names = [str(s.name) for s in self.hass.states.async_all("person")]
            given = {"adults": ", ".join(n for n in names if "," not in n)}
            given[CONF_NOTIFY_TARGET] = [
                f"notify.{phone}" for phone in dict.fromkeys(post.phones(self.hass).values())
            ]
            if entity := self._ai():
                given[CONF_AI_ENTITY] = entity
        if user_input is not None:
            persons, errors = parse_household(given.get("adults"), given.get("children"))
            if not errors:
                phones = notify_targets(given.get(CONF_NOTIFY_TARGET))
                self._options.update(
                    {
                        **self._defaults(),
                        CONF_PERSONS: persons,
                        CONF_AVOID: format_avoid(parse_avoid(given.get(CONF_AVOID))),
                        CONF_NOTIFY_TARGET: phones,
                        CONF_FAIL_TARGET: phones,
                        CONF_AI_ENTITY: given.get(CONF_AI_ENTITY) or "",
                    }
                )
                if given.get("more"):
                    return await self.async_step_shop()
                return self.async_create_entry(title="MenuMate", data={}, options=self._options)

        def text(key: str) -> vol.Optional:
            return vol.Optional(key, description={"suggested_value": given.get(key, "")})

        chosen = given.get(CONF_NOTIFY_TARGET) or []
        schema = vol.Schema(
            {
                text("adults"): selector.TextSelector(),
                text("children"): selector.TextSelector(),
                text(CONF_AVOID): selector.TextSelector(),
                vol.Optional(CONF_NOTIFY_TARGET, default=chosen): _notify_selector(
                    self.hass, chosen
                ),
                vol.Optional(
                    CONF_AI_ENTITY, description={"suggested_value": given.get(CONF_AI_ENTITY)}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
                vol.Optional("more", default=bool(given.get("more"))): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="people",
            data_schema=schema,
            errors=errors,
            last_step=False,
            description_placeholders={"status": self._ai_status()},
        )

    def _ai(self) -> str | None:
        """Den AI, der skal bruges. Er der flere, så den, Home Assistant selv foretrækker."""
        found = sorted(self.hass.states.async_entity_ids("ai_task"))
        prefs = self.hass.data.get("ai_task_preferences")
        liked = getattr(prefs, "gen_data_entity_id", None)
        return liked if liked in found else found[0] if found else None

    def _ai_status(self) -> str:
        if self._ai():
            return ""
        if self._da:
            return (
                "\n\n⚠️ Der er ingen AI-opgave i Home Assistant endnu. Du kan gøre MenuMate "
                "færdig nu og tilføje fx Ollama eller Google Gemini bagefter. Uden den kan der "
                "ikke laves en menu."
            )
        return (
            "\n\n⚠️ There is no AI task in Home Assistant yet. You can finish MenuMate now and "
            "add for example Ollama or Google Gemini afterwards. Without it no menu can be made."
        )

    @staticmethod
    def _defaults() -> dict[str, Any]:
        """Det samme, som de næste trin foreslår, så man kan springe dem over."""
        all_days = [str(d) for d in range(7)]
        return {
            CONF_TOWN: "",
            CONF_RADIUS: float(DEFAULT_RADIUS_KM),
            CONF_FAVORITE_STORES: [],
            CONF_MAX_STORES: 0,
            CONF_BUDGET: 0,
            CONF_DIETS: [],
            CONF_SPICE: valid_spice(None),
            CONF_ORGANIC: "off",
            CONF_MILK: valid_milk(None),
            CONF_MENU_DAYS: all_days,
            CONF_DINNERS: len(all_days),
            CONF_MAX_MINUTES: DEFAULT_MAX_MINUTES,
            CONF_AUTO: True,
            CONF_AUTO_WEEKDAY: int(DEFAULT_AUTO_WEEKDAY),
            CONF_AUTO_HOUR: int(DEFAULT_AUTO_HOUR),
            CONF_STOCK_CHECK: True,
            CONF_EXTERNAL_LIST: "",
            CONF_EXTERNAL_WRITE: False,
            CONF_STAPLES: ", ".join(DEFAULT_STAPLES),
        }

    async def async_step_shop(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        given = user_input or {}
        if user_input is not None:
            favorites = clean_favorites(given.get(CONF_FAVORITE_STORES))
            most = int(given.get(CONF_MAX_STORES) or 0)
            if error := _store_error(favorites, most):
                errors["base"] = error
            else:
                self._options.update(
                    {
                        CONF_TOWN: str(given.get(CONF_TOWN) or "").strip(),
                        CONF_RADIUS: float(given.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
                        CONF_FAVORITE_STORES: list(favorites),
                        CONF_MAX_STORES: most,
                        CONF_BUDGET: int(float(given.get(CONF_BUDGET) or 0)),
                    }
                )
                return await self.async_step_food()
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TOWN, description={"suggested_value": given.get(CONF_TOWN, "")}
                ): selector.TextSelector(),
                vol.Required(
                    CONF_RADIUS, default=given.get(CONF_RADIUS, DEFAULT_RADIUS_KM)
                ): RADIUS_SELECTOR,
                vol.Optional(
                    CONF_FAVORITE_STORES,
                    description={"suggested_value": given.get(CONF_FAVORITE_STORES, [])},
                ): _store_selector([]),
                vol.Required(
                    CONF_MAX_STORES, default=given.get(CONF_MAX_STORES, "0")
                ): MAX_STORES_SELECTOR,
                vol.Required(CONF_BUDGET, default=given.get(CONF_BUDGET, 0)): _number(
                    0, MAX_BUDGET, "kr.", step=50
                ),
            }
        )
        return self.async_show_form(
            step_id="shop", data_schema=schema, errors=errors, last_step=False
        )

    async def async_step_food(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._options.update(
                {
                    CONF_DIETS: list(valid_diets(user_input.get(CONF_DIETS) or [])),
                    CONF_SPICE: valid_spice(user_input.get(CONF_SPICE)),
                    CONF_ORGANIC: str(user_input.get(CONF_ORGANIC) or "off"),
                    CONF_MILK: valid_milk(user_input.get(CONF_MILK)),
                }
            )
            return await self.async_step_menu()
        schema = vol.Schema(
            {
                vol.Optional(CONF_DIETS): DIET_SELECTOR,
                vol.Required(CONF_SPICE, default=Spice.NONE.value): SPICE_SELECTOR,
                vol.Required(CONF_ORGANIC, default="off"): ORGANIC_SELECTOR,
                vol.Required(CONF_MILK, default="none"): MILK_SELECTOR,
            }
        )
        return self.async_show_form(step_id="food", data_schema=schema, last_step=False)

    async def async_step_menu(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        all_days = [str(d) for d in range(7)]
        if user_input is not None:
            days = sorted({str(d) for d in user_input.get(CONF_MENU_DAYS) or all_days})
            self._options.update(
                {
                    CONF_MENU_DAYS: days,
                    CONF_DINNERS: len(days),
                    CONF_MAX_MINUTES: int(user_input[CONF_MAX_MINUTES]),
                    CONF_AUTO: bool(user_input[CONF_AUTO]),
                    CONF_AUTO_WEEKDAY: int(user_input[CONF_AUTO_WEEKDAY]),
                    CONF_AUTO_HOUR: int(user_input[CONF_AUTO_HOUR]),
                }
            )
            return await self.async_step_phone()
        schema = vol.Schema(
            {
                vol.Required(CONF_MENU_DAYS, default=all_days): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=all_days,
                        translation_key="weekday",
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                ),
                vol.Required(CONF_MAX_MINUTES, default=DEFAULT_MAX_MINUTES): _number(
                    5, 240, "min", step=5
                ),
                vol.Required(CONF_AUTO, default=True): selector.BooleanSelector(),
                vol.Required(
                    CONF_AUTO_WEEKDAY, default=str(DEFAULT_AUTO_WEEKDAY)
                ): WEEKDAY_SELECTOR,
                vol.Required(CONF_AUTO_HOUR, default=DEFAULT_AUTO_HOUR): _number(
                    0, 23, "kl." if self._da else "h"
                ),
            }
        )
        return self.async_show_form(step_id="menu", data_schema=schema, last_step=False)

    async def async_step_phone(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._options.update(
                {
                    CONF_STOCK_CHECK: bool(user_input[CONF_STOCK_CHECK]),
                    CONF_EXTERNAL_LIST: user_input.get(CONF_EXTERNAL_LIST) or "",
                    CONF_EXTERNAL_WRITE: bool(user_input.get(CONF_EXTERNAL_LIST)),
                    CONF_STAPLES: str(user_input.get(CONF_STAPLES) or "").strip(),
                }
            )
            return self.async_create_entry(title="MenuMate", data={}, options=self._options)
        schema = vol.Schema(
            {
                vol.Required(CONF_STOCK_CHECK, default=True): selector.BooleanSelector(),
                vol.Optional(CONF_EXTERNAL_LIST): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="todo")
                ),
                vol.Optional(
                    CONF_STAPLES, description={"suggested_value": ", ".join(DEFAULT_STAPLES)}
                ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            }
        )
        return self.async_show_form(step_id="phone", data_schema=schema, last_step=True)


def _store_error(favorites: tuple[str, ...], most: int) -> str:
    if len(favorites) > MAX_FAVORITES:
        return "too_many_favorites"
    return "max_below_favorites" if 0 < most < len(favorites) else ""


def _store_selector(known: list[str]) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=store_choices(known),
            multiple=True,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _notify_selector(hass: HomeAssistant, chosen: list[str]) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=notify_options(hass, chosen),
            multiple=True,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


_UNITS = {
    "da": {
        "adult": "voksen",
        "child": "barn",
        "years": "år",
        "dishes": "retter",
        "weeks": "uger",
        "hour": "kl.",
        "days": "dage",
    },
    "en": {
        "adult": "adult",
        "child": "child",
        "years": "years",
        "dishes": "dishes",
        "weeks": "weeks",
        "hour": "h",
        "days": "days",
    },
}


def _label(person: Person, today: date, lang: str = "da") -> str:
    words = _UNITS.get(lang, _UNITS["en"])
    kind = words["adult"] if person.is_adult_on(today) else words["child"]
    return f"{person.name} ({kind}, {person.age_on(today)} {words['years']})"


class MenuMateOptionsFlow(OptionsFlow):
    """Indstillinger på én side. Alt gemmes, når man trykker Send."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            options, errors = self._apply(user_input)
            if not errors:
                errors = await self._apply_rema(user_input.get("rema_app", {}), options)
            if not errors:
                if user_input.get("change", {}).get("add_more"):
                    # Gem nu, og vis siden igen, så der kan tilføjes flere personer.
                    self.hass.config_entries.async_update_entry(self.config_entry, options=options)
                    return self._form({})
                return self.async_create_entry(data=options)
        return self._form(user_input or {}, errors)

    async def _apply_rema(self, ui: dict[str, Any], options: dict[str, Any]) -> dict[str, str]:
        """Tilføj, ret eller fjern REMA-konti. En ny konto afprøves, før den gemmes."""
        remove = set(ui.get("remove") or [])
        accounts = [
            a for a in clean_accounts(options.get(CONF_REMA_ACCOUNTS)) if a["id"] not in remove
        ]
        name = " ".join(str(ui.get("account_name") or "").split())[:30]
        email = str(ui.get("email") or "").strip()
        password = str(ui.get("password") or "")
        if name or email or password:
            if not (name and email and password):
                return {"base": "rema_fields"}
            try:
                await async_check_login(self.hass, email, password)
            except RemaLoginError:
                return {"base": "rema_login"}
            except RemaAppError:
                return {"base": "rema_unreachable"}
            new = make_account(name, email, password)
            same = next((a for a in accounts if a["name"].casefold() == name.casefold()), None)
            if same is not None:  # samme navn: kontoen rettes
                accounts[accounts.index(same)] = {**new, "id": same["id"]}
            elif len(accounts) >= MAX_ACCOUNTS:
                return {"base": "rema_too_many"}
            else:
                accounts.append(new)
        options[CONF_REMA_ACCOUNTS] = accounts
        return {}

    # --- læs og gem ------------------------------------------------------------

    @property
    def _lang(self) -> str:
        return "da" if self.hass.config.language.startswith("da") else "en"

    @property
    def _menu_lang(self) -> str:
        chosen = str(self.config_entry.options.get(CONF_LANGUAGE) or "auto")
        return chosen if chosen in ("da", "en") else ("da" if self._lang == "da" else "en")

    def _age_key(self, person: Person) -> str:
        return f"{person.name} – {'alder' if self._lang == 'da' else 'age'}"

    def _known_chains(self) -> list[str]:
        """Kæderne fra den seneste menu, så de kan vælges som faste butikker."""
        manager = getattr(self.config_entry, "runtime_data", None)
        return list(getattr(manager, "chains", []) or [])

    def _salling_stores(self, chosen: list[str]) -> list[selector.SelectOptionDict]:
        """Netto, føtex og Bilka i nærheden. Listen kendes, når nøglen har været brugt én gang."""
        manager = getattr(self.config_entry, "runtime_data", None)
        nearby = getattr(getattr(manager, "salling", None), "nearby", None) or {}
        options = {
            s["id"]: ", ".join(x for x in (s["name"] or brand, s["address"]) if x)
            for brand, stores in nearby.items()
            for s in stores
        }
        for store in chosen:
            options.setdefault(store, store)
        return [selector.SelectOptionDict(value=k, label=v) for k, v in options.items()]

    def _persons(self) -> list[Person]:
        return [Person.from_dict(p) for p in self.config_entry.options.get(CONF_PERSONS, [])]

    def _apply(self, ui: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
        today = dt_util.now().date()
        options = dict(self.config_entry.options)
        people_in = ui.get("people", {})
        change = ui.get("change", {})

        remove = set(change.get("remove") or [])
        updated: list[dict[str, Any]] = []
        for person in self._persons():
            if person.id in remove:
                continue
            data = person.to_dict()
            chosen = people_in.get(person.name)
            if chosen in ("adult", "child") and chosen != (
                "adult" if person.is_adult_on(today) else "child"
            ):
                data["kind"] = chosen
            age = people_in.get(self._age_key(person))
            if not person.born and age is not None and int(age) != person.age_on(today):
                data["age"] = int(age)
                data["age_as_of"] = today.isoformat()
            updated.append(data)

        new_name = str(change.get("new_name") or "").strip()
        if new_name:
            errors = _validate_person(
                {"name": new_name}, updated
            )  # navn mangler ikke, men kan være en dublet
            if errors:
                return options, {"base": errors["name"]}
            if change.get("new_age") is None:
                return options, {"base": "age_required"}
            updated.append(
                _make_person(
                    {
                        "name": new_name,
                        "kind": change.get("new_kind") or KIND_AUTO,
                        "sex": change.get("new_sex") or Sex.OTHER.value,
                        "age": change["new_age"],
                    }
                )
            )
        if not updated:
            return options, {"base": "last_person"}
        target = change.get("birthday_person")
        typed = change.get("birthday_date")
        copied = change.get("birthday_copy")
        clear = change.get("birthday_clear")
        if target or typed or copied or clear:
            row = next((x for x in updated if x["id"] == target), None)
            if row is None or sum(map(bool, (typed, copied, clear))) != 1:
                return options, {"base": "birthday_invalid"}
            if clear:
                row["age"] = Person.from_dict(row).age_on(today)
                row["age_as_of"] = today.isoformat()
                row.pop("born", None)
            else:
                born = date.fromisoformat(str(typed or copied))
                if born > today or today.year - born.year > 120:
                    return options, {"base": "birthday_invalid"}
                row["born"] = born.isoformat()
                row["age"] = Person.from_dict(row).age_on(today)
                row["age_as_of"] = today.isoformat()
        options[CONF_PERSONS] = updated

        food = ui.get("food", {})
        menu = ui.get("menu", {})
        shop = ui.get("shop", {})
        favorites = clean_favorites(shop.get(CONF_FAVORITE_STORES))
        max_stores = int(shop.get(CONF_MAX_STORES) or 0)
        if error := _store_error(favorites, max_stores):
            return options, {"base": error}
        if bad_skip_dates(menu.get(CONF_SKIP_DATES)):
            return options, {"base": "bad_dates"}
        lists = ui.get("lists", {})
        pantry = ui.get("pantry", {})
        rules = ui.get("rules", {})
        ai = ui.get("ai", {})
        schedule = ui.get("schedule", {})
        smart = ui.get("smart")
        stock = ui.get("stock")
        options.update(
            {
                CONF_DIETS: list(valid_diets(food.get(CONF_DIETS) or [])),
                CONF_SPICE: valid_spice(food.get(CONF_SPICE)),
                CONF_WISHES: str(food.get(CONF_WISHES) or "").strip(),
                CONF_PREFERRED: str(food.get(CONF_PREFERRED) or "").strip(),
                CONF_MILK: valid_milk(food.get(CONF_MILK)),
                CONF_AVOID: format_avoid(parse_avoid(food.get(CONF_AVOID))),
                CONF_IN_SEASON: bool(food.get(CONF_IN_SEASON, True)),
                CONF_MENU_DAYS: sorted(
                    {str(d) for d in menu.get(CONF_MENU_DAYS) or []} or {str(d) for d in range(7)}
                ),
                CONF_LEFTOVERS_DAY: str(menu.get(CONF_LEFTOVERS_DAY) or "off"),
                CONF_CHEF_NAME: " ".join(str(menu.get(CONF_CHEF_NAME) or "").split())[:30],
                CONF_AUTO_CONSUME: bool(pantry.get(CONF_AUTO_CONSUME, True)),
                CONF_BOUGHT_TO_PANTRY: bool(pantry.get(CONF_BOUGHT_TO_PANTRY, True)),
                CONF_EXPIRY_DAYS: _expiry(pantry.get(CONF_EXPIRY_DAYS)),
                CONF_EXPIRY_HOUR: int(pantry.get(CONF_EXPIRY_HOUR, DEFAULT_EXPIRY_HOUR)),
                CONF_FREEZER_FIRST: bool(pantry.get(CONF_FREEZER_FIRST, False)),
                CONF_STOCK_REPEAT: bool(pantry.get(CONF_STOCK_REPEAT, True)),
                CONF_THAW: bool(pantry.get(CONF_THAW, True)),
                CONF_THAW_HOUR: int(pantry.get(CONF_THAW_HOUR, DEFAULT_THAW_HOUR)),
                CONF_COOKS: bool(menu.get(CONF_COOKS, False)),
                CONF_KITCHEN: list(parse_kitchen(str(menu.get(CONF_KITCHEN) or ""))),
                CONF_FIXED_DAYS_ON: bool(menu.get(CONF_FIXED_DAYS_ON, False)),
                CONF_FIXED_DAYS: {
                    str(d): t for d, t in parse_themes(menu.get(CONF_FIXED_DAYS)).items()
                },
                CONF_WEEKLY: parse_weekly(menu.get(CONF_WEEKLY)),
                CONF_BUDGET: int(float(shop.get(CONF_BUDGET) or 0)),
                CONF_EASY_MINUTES: int(menu.get(CONF_EASY_MINUTES, DEFAULT_EASY_MINUTES)),
                CONF_COLD_MAX: int(menu.get(CONF_COLD_MAX, DEFAULT_MAX_COLD)),
                CONF_SKIP_DATES: " ".join(str(menu.get(CONF_SKIP_DATES) or "").split()),
                CONF_MEAT_PACKS: format_packs(parse_packs(shop.get(CONF_MEAT_PACKS))),
                CONF_BUSY_CALENDARS: [
                    str(c) for c in menu.get(CONF_BUSY_CALENDARS) or [] if str(c).strip()
                ],
                CONF_ORGANIC: str(food.get(CONF_ORGANIC) or "off"),
                CONF_LANGUAGE: str(menu.get(CONF_LANGUAGE) or "auto"),
                CONF_DETAIL: str(menu.get(CONF_DETAIL) or "normal"),
                CONF_STORE_ORDER: ",".join(parse_order(lists.get(CONF_STORE_ORDER))),
                CONF_EXTERNAL_LIST: lists.get(CONF_EXTERNAL_LIST) or "",
                CONF_EXTERNAL_WRITE: bool(lists.get(CONF_EXTERNAL_WRITE, False)),
                CONF_APPROVE_FIRST: bool(lists.get(CONF_APPROVE_FIRST, False)),
                CONF_DINNERS: int(menu.get(CONF_DINNERS, DEFAULT_DINNERS)),
                CONF_MAX_MINUTES: int(menu.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES)),
                CONF_POOL_FACTOR: int(shop.get(CONF_POOL_FACTOR, DEFAULT_POOL_FACTOR)),
                CONF_MAX_STORES: max_stores,
                CONF_FAVORITE_STORES: list(favorites),
                CONF_TOWN: str(shop.get(CONF_TOWN) or "").strip(),
                CONF_RADIUS: float(shop.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
                CONF_INCLUDE_ONLINE: bool(shop.get(CONF_INCLUDE_ONLINE, False)),
                CONF_USE_APP_PRICE: bool(shop.get(CONF_USE_APP_PRICE, True)),
                CONF_REMA_PRICES: bool(shop.get(CONF_REMA_PRICES, True)),
                CONF_SALLING_KEY: "".join(str(shop.get(CONF_SALLING_KEY) or "").split()),
                CONF_SALLING_STORES: [str(s) for s in shop.get(CONF_SALLING_STORES) or []],
                CONF_FOOD_WASTE: str(shop.get(CONF_FOOD_WASTE) or "show"),
                CONF_REPEAT_WEEKS: int(rules.get(CONF_REPEAT_WEEKS, DEFAULT_REPEAT_WEEKS)),
                CONF_DISLIKE_WEEKS: int(rules.get(CONF_DISLIKE_WEEKS, DEFAULT_DISLIKE_WEEKS)),
                CONF_DISLIKE_FOREVER: bool(rules.get(CONF_DISLIKE_FOREVER, False)),
                CONF_HISTORY_DAYS: valid_keep_days(rules.get(CONF_HISTORY_DAYS)),
                CONF_AI_ENTITY: ai.get(CONF_AI_ENTITY) or "",
                CONF_AI_SPARE: ai.get(CONF_AI_SPARE) or "",
                CONF_AI_REVIEW: bool(ai.get(CONF_AI_REVIEW, False)),
                CONF_STAPLES: str(ai.get(CONF_STAPLES) or "").strip(),
                CONF_AUTO: bool(schedule.get(CONF_AUTO, True)),
                CONF_AUTO_WEEKDAY: int(schedule.get(CONF_AUTO_WEEKDAY, DEFAULT_AUTO_WEEKDAY)),
                CONF_AUTO_HOUR: int(schedule.get(CONF_AUTO_HOUR, DEFAULT_AUTO_HOUR)),
                CONF_NOTIFY: bool(schedule.get(CONF_NOTIFY, True)),
                CONF_CHANGE_NOTICE: bool(schedule.get(CONF_CHANGE_NOTICE, True)),
                CONF_STORE_NOTICE: bool(schedule.get(CONF_STORE_NOTICE, False)),
                CONF_STORE_MINUTES: int(schedule.get(CONF_STORE_MINUTES, DEFAULT_STORE_MINUTES)),
                CONF_STORE_KM: int(schedule.get(CONF_STORE_KM, DEFAULT_STORE_KM)),
                CONF_STORE_SKIP_ZONES: [str(z) for z in schedule.get(CONF_STORE_SKIP_ZONES) or []],
                CONF_NOTIFY_TARGET: notify_targets(schedule.get(CONF_NOTIFY_TARGET)),
                CONF_FAIL_TARGET: notify_targets(schedule.get(CONF_FAIL_TARGET)),
            }
        )
        # De to sektioner er foldet sammen. Er de ikke sendt med, beholdes det gemte.
        if smart is not None:
            options.update(
                {
                    CONF_TIMER_LIGHTS: [str(x) for x in smart.get(CONF_TIMER_LIGHTS) or []],
                    CONF_PRICE_WATCH: bool(smart.get(CONF_PRICE_WATCH, False)),
                    CONF_WEEK_REPORT: bool(smart.get(CONF_WEEK_REPORT, False)),
                    CONF_BARCODE_LOOKUP: bool(smart.get(CONF_BARCODE_LOOKUP, True)),
                    CONF_VOICE: bool(smart.get(CONF_VOICE, True)),
                }
            )
        if stock is not None:
            options[CONF_STOCK_CHECK] = bool(stock.get(CONF_STOCK_CHECK, True))
            options[CONF_STOCK_DAYS] = valid_days(
                {k: stock.get(f"days_{k}", d) for k, d in DEFAULT_DAYS.items()}
            )
        return options, {}

    # --- siden ---------------------------------------------------------------

    def _form(
        self, entered: dict[str, Any], errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        today = dt_util.now().date()
        o = self.config_entry.options
        persons = self._persons()
        words = _UNITS.get(self._lang, _UNITS["en"])

        def val(group: str, key: str, default: Any) -> Any:
            """Det, brugeren lige har skrevet, ellers det gemte, ellers standard."""
            typed = entered.get(group, {})
            if key in typed and typed[key] is not None:
                return typed[key]
            if typed and (default is None or isinstance(default, str | list | dict)):
                return "" if default is None else type(default)()  # feltet er lige blevet tømt
            return o.get(key, default)

        people_fields: dict[Any, Any] = {}
        for person in persons:
            typed = entered.get("people", {})
            kind = typed.get(person.name) or ("adult" if person.is_adult_on(today) else "child")
            age = typed.get(self._age_key(person), person.age_on(today))
            people_fields[vol.Required(person.name, default=kind)] = KIND_SELECTOR
            people_fields[vol.Required(self._age_key(person), default=age)] = AGE_SELECTOR

        change_fields: dict[Any, Any] = {
            vol.Optional("remove", default=[]): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value=p.id, label=_label(p, today, self._lang))
                        for p in persons
                    ],
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Optional("new_name"): selector.TextSelector(),
            vol.Optional("new_kind", default=KIND_AUTO): NEW_KIND_SELECTOR,
            vol.Optional("new_sex", default=Sex.OTHER.value): SEX_SELECTOR,
            vol.Optional("new_age"): AGE_SELECTOR,
            vol.Optional("add_more", default=False): selector.BooleanSelector(),
        }

        change_fields[vol.Optional("birthday_person")] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(
                        value=p.id, label=p.name + (f" · {p.born.isoformat()}" if p.born else "")
                    )
                    for p in persons
                ]
            )
        )
        change_fields[vol.Optional("birthday_date")] = selector.DateSelector()
        change_fields[vol.Optional("birthday_clear")] = selector.BooleanSelector()
        known = mates.ask(self.hass, "birth_dates").get("postmate", [])
        if known:
            change_fields[vol.Optional("birthday_copy")] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value=day, label=f"{name} · {day}")
                        for day, name in {x["born"]: x["name"] for x in known}.items()
                    ]
                )
            )
        food_fields: dict[Any, Any] = {
            vol.Optional(CONF_DIETS, default=val("food", CONF_DIETS, [])): DIET_SELECTOR,
            vol.Required(CONF_SPICE, default=val("food", CONF_SPICE, Spice.NONE.value)): (
                SPICE_SELECTOR
            ),
            vol.Required(CONF_ORGANIC, default=val("food", CONF_ORGANIC, "off")): ORGANIC_SELECTOR,
            vol.Optional(
                CONF_WISHES, description={"suggested_value": val("food", CONF_WISHES, "")}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Optional(
                CONF_AVOID, description={"suggested_value": val("food", CONF_AVOID, "")}
            ): selector.TextSelector(),
            vol.Required(
                CONF_IN_SEASON, default=val("food", CONF_IN_SEASON, True)
            ): selector.BooleanSelector(),
            vol.Required(CONF_MILK, default=valid_milk(val("food", CONF_MILK, "none"))): (
                MILK_SELECTOR
            ),
            vol.Optional(
                CONF_PREFERRED, description={"suggested_value": val("food", CONF_PREFERRED, "")}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        }
        all_days = [str(d) for d in range(7)]
        kitchen = val("menu", CONF_KITCHEN, None)
        if not isinstance(kitchen, str):
            kitchen = "\n".join(parse_kitchen(kitchen, self._menu_lang))
        themes = val("menu", CONF_FIXED_DAYS, {})
        if not isinstance(themes, str):
            themes = format_themes(clean_themes(themes), self._menu_lang)
        weekly = val("menu", CONF_WEEKLY, {})
        if not isinstance(weekly, str):
            weekly = format_weekly(clean_weekly(weekly))
        menu_fields: dict[Any, Any] = {
            vol.Required(
                CONF_MENU_DAYS,
                default=[str(d) for d in val("menu", CONF_MENU_DAYS, all_days) or all_days],
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=all_days,
                    translation_key="weekday",
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(
                CONF_LEFTOVERS_DAY, default=str(val("menu", CONF_LEFTOVERS_DAY, "off") or "off")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=["off", "random", *all_days],
                    translation_key="leftovers_day",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_DINNERS, default=val("menu", CONF_DINNERS, DEFAULT_DINNERS)): (
                _number(1, 14, words["dishes"])
            ),
            vol.Required(
                CONF_MAX_MINUTES, default=val("menu", CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES)
            ): _number(5, 240, "min", step=5),
            vol.Required(CONF_DETAIL, default=val("menu", CONF_DETAIL, "normal")): DETAIL_SELECTOR,
            vol.Required(CONF_LANGUAGE, default=val("menu", CONF_LANGUAGE, "auto")): (
                LANGUAGE_SELECTOR
            ),
            vol.Optional(
                CONF_CHEF_NAME, description={"suggested_value": val("menu", CONF_CHEF_NAME, "")}
            ): selector.TextSelector(),
            vol.Required(
                CONF_EASY_MINUTES, default=val("menu", CONF_EASY_MINUTES, DEFAULT_EASY_MINUTES)
            ): _number(5, 60, "min", step=5),
            vol.Required(
                CONF_COLD_MAX, default=val("menu", CONF_COLD_MAX, DEFAULT_MAX_COLD)
            ): _number(0, 7, words["dishes"]),
            vol.Optional(
                CONF_SKIP_DATES,
                description={"suggested_value": val("menu", CONF_SKIP_DATES, DEFAULT_SKIP_DATES)},
            ): selector.TextSelector(),
            vol.Optional(
                CONF_BUSY_CALENDARS,
                description={"suggested_value": list(val("menu", CONF_BUSY_CALENDARS, []) or [])},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="calendar", multiple=True)
            ),
            vol.Required(
                CONF_COOKS, default=val("menu", CONF_COOKS, False)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_KITCHEN, description={"suggested_value": kitchen}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Required(
                CONF_FIXED_DAYS_ON, default=val("menu", CONF_FIXED_DAYS_ON, False)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_FIXED_DAYS, description={"suggested_value": themes}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Optional(
                CONF_WEEKLY, description={"suggested_value": weekly}
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        }
        pantry_fields: dict[Any, Any] = {
            vol.Required(
                CONF_AUTO_CONSUME, default=val("pantry", CONF_AUTO_CONSUME, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_BOUGHT_TO_PANTRY, default=val("pantry", CONF_BOUGHT_TO_PANTRY, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_EXPIRY_DAYS,
                default=_expiry_choice(val("pantry", CONF_EXPIRY_DAYS, DEFAULT_EXPIRY_DAYS)),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(EXPIRY_CHOICES),
                    translation_key="expiry",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_EXPIRY_HOUR, default=val("pantry", CONF_EXPIRY_HOUR, DEFAULT_EXPIRY_HOUR)
            ): _number(0, 23, words["hour"]),
            vol.Required(
                CONF_FREEZER_FIRST, default=val("pantry", CONF_FREEZER_FIRST, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_STOCK_REPEAT, default=val("pantry", CONF_STOCK_REPEAT, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_THAW, default=val("pantry", CONF_THAW, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_THAW_HOUR, default=val("pantry", CONF_THAW_HOUR, DEFAULT_THAW_HOUR)
            ): _number(0, 23, words["hour"]),
        }
        shop_fields: dict[Any, Any] = {
            vol.Required(
                CONF_POOL_FACTOR,
                default=str(val("shop", CONF_POOL_FACTOR, DEFAULT_POOL_FACTOR)),
            ): POOL_SELECTOR,
            vol.Required(
                CONF_MAX_STORES, default=str(val("shop", CONF_MAX_STORES, 0) or 0)
            ): MAX_STORES_SELECTOR,
            vol.Optional(
                CONF_FAVORITE_STORES, default=list(val("shop", CONF_FAVORITE_STORES, []))
            ): _store_selector(self._known_chains()),
            vol.Optional(
                CONF_TOWN, description={"suggested_value": val("shop", CONF_TOWN, "")}
            ): selector.TextSelector(),
            vol.Required(
                CONF_RADIUS, default=val("shop", CONF_RADIUS, DEFAULT_RADIUS_KM)
            ): RADIUS_SELECTOR,
            vol.Required(
                CONF_INCLUDE_ONLINE, default=val("shop", CONF_INCLUDE_ONLINE, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_USE_APP_PRICE, default=val("shop", CONF_USE_APP_PRICE, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_REMA_PRICES, default=val("shop", CONF_REMA_PRICES, True)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_SALLING_KEY,
                description={"suggested_value": val("shop", CONF_SALLING_KEY, "")},
            ): selector.TextSelector(
                selector.TextSelectorConfig(
                    type=selector.TextSelectorType.PASSWORD, autocomplete="off"
                )
            ),
            vol.Optional(
                CONF_SALLING_STORES, default=list(val("shop", CONF_SALLING_STORES, []) or [])
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=self._salling_stores(val("shop", CONF_SALLING_STORES, []) or []),
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_FOOD_WASTE, default=val("shop", CONF_FOOD_WASTE, "show")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(FOOD_WASTE_CHOICES),
                    translation_key="food_waste",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_BUDGET, default=val("shop", CONF_BUDGET, 0) or 0): _number(
                0, MAX_BUDGET, "kr.", step=50
            ),
            vol.Optional(
                CONF_MEAT_PACKS,
                description={
                    "suggested_value": val("shop", CONF_MEAT_PACKS, "")
                    or format_packs(MEAT_PACKS_KG)
                },
            ): selector.TextSelector(),
        }
        order_text = val("lists", CONF_STORE_ORDER, "")
        lists_fields: dict[Any, Any] = {
            vol.Optional(
                CONF_STORE_ORDER,
                description={
                    "suggested_value": format_order(parse_order(order_text or None), self._lang)
                },
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Optional(
                CONF_EXTERNAL_LIST,
                description={"suggested_value": val("lists", CONF_EXTERNAL_LIST, "") or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
            vol.Required(
                CONF_EXTERNAL_WRITE, default=val("lists", CONF_EXTERNAL_WRITE, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_APPROVE_FIRST, default=val("lists", CONF_APPROVE_FIRST, False)
            ): selector.BooleanSelector(),
        }
        accounts = clean_accounts(o.get(CONF_REMA_ACCOUNTS))
        typed = entered.get("rema_app", {})
        rema_fields: dict[Any, Any] = {}
        if accounts:
            rema_fields[vol.Optional("remove", default=list(typed.get("remove") or []))] = (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(value=a["id"], label=a["name"])
                            for a in accounts
                        ],
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            )
        # Adgangskoden vises aldrig igen, heller ikke efter en fejl.
        for key, kind in (
            ("account_name", selector.TextSelectorType.TEXT),
            ("email", selector.TextSelectorType.EMAIL),
        ):
            rema_fields[vol.Optional(key, description={"suggested_value": typed.get(key, "")})] = (
                selector.TextSelector(selector.TextSelectorConfig(type=kind, autocomplete="off"))
            )
        rema_fields[vol.Optional("password")] = selector.TextSelector(
            selector.TextSelectorConfig(
                type=selector.TextSelectorType.PASSWORD, autocomplete="new-password"
            )
        )
        rules_fields: dict[Any, Any] = {
            vol.Required(
                CONF_REPEAT_WEEKS, default=val("rules", CONF_REPEAT_WEEKS, DEFAULT_REPEAT_WEEKS)
            ): _number(0, 26, words["weeks"]),
            vol.Required(
                CONF_DISLIKE_WEEKS,
                default=val("rules", CONF_DISLIKE_WEEKS, DEFAULT_DISLIKE_WEEKS),
            ): _number(0, 104, words["weeks"]),
            vol.Required(
                CONF_DISLIKE_FOREVER, default=val("rules", CONF_DISLIKE_FOREVER, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_HISTORY_DAYS,
                default=str(valid_keep_days(val("rules", CONF_HISTORY_DAYS, DEFAULT_KEEP_DAYS))),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[str(d) for d in KEEP_CHOICES],
                    translation_key="history_days",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
        ai_fields: dict[Any, Any] = {
            vol.Optional(
                CONF_AI_ENTITY,
                description={"suggested_value": val("ai", CONF_AI_ENTITY, "") or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
            vol.Optional(
                CONF_AI_SPARE,
                description={"suggested_value": val("ai", CONF_AI_SPARE, "") or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
            vol.Required(
                CONF_AI_REVIEW, default=val("ai", CONF_AI_REVIEW, False)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_STAPLES,
                description={
                    "suggested_value": val("ai", CONF_STAPLES, "") or ", ".join(DEFAULT_STAPLES)
                },
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        }
        schedule_fields: dict[Any, Any] = {
            vol.Required(CONF_AUTO, default=val("schedule", CONF_AUTO, True)): (
                selector.BooleanSelector()
            ),
            vol.Required(
                CONF_AUTO_WEEKDAY,
                default=str(val("schedule", CONF_AUTO_WEEKDAY, DEFAULT_AUTO_WEEKDAY)),
            ): WEEKDAY_SELECTOR,
            vol.Required(
                CONF_AUTO_HOUR, default=val("schedule", CONF_AUTO_HOUR, DEFAULT_AUTO_HOUR)
            ): _number(0, 23, words["hour"]),
            vol.Required(CONF_NOTIFY, default=val("schedule", CONF_NOTIFY, True)): (
                selector.BooleanSelector()
            ),
            vol.Required(
                CONF_CHANGE_NOTICE, default=val("schedule", CONF_CHANGE_NOTICE, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_STORE_NOTICE, default=val("schedule", CONF_STORE_NOTICE, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_STORE_MINUTES,
                default=val("schedule", CONF_STORE_MINUTES, DEFAULT_STORE_MINUTES),
            ): _number(1, 15, "min"),
            vol.Required(
                CONF_STORE_KM, default=val("schedule", CONF_STORE_KM, DEFAULT_STORE_KM)
            ): _number(2, 50, "km"),
            vol.Optional(
                CONF_STORE_SKIP_ZONES,
                description={
                    "suggested_value": list(val("schedule", CONF_STORE_SKIP_ZONES, []) or [])
                },
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="zone", multiple=True)),
            vol.Optional(
                CONF_NOTIFY_TARGET,
                description={
                    "suggested_value": notify_targets(val("schedule", CONF_NOTIFY_TARGET, []))
                },
            ): _notify_selector(self.hass, notify_targets(val("schedule", CONF_NOTIFY_TARGET, []))),
            vol.Optional(
                CONF_FAIL_TARGET,
                description={
                    "suggested_value": notify_targets(val("schedule", CONF_FAIL_TARGET, []))
                },
            ): _notify_selector(self.hass, notify_targets(val("schedule", CONF_FAIL_TARGET, []))),
        }

        smart_fields: dict[Any, Any] = {
            vol.Optional(
                CONF_TIMER_LIGHTS,
                description={"suggested_value": list(val("smart", CONF_TIMER_LIGHTS, []) or [])},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            vol.Required(
                CONF_PRICE_WATCH, default=val("smart", CONF_PRICE_WATCH, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_WEEK_REPORT, default=val("smart", CONF_WEEK_REPORT, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_BARCODE_LOOKUP, default=val("smart", CONF_BARCODE_LOOKUP, True)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_VOICE, default=val("smart", CONF_VOICE, True)
            ): selector.BooleanSelector(),
        }

        days_now = valid_days(o.get(CONF_STOCK_DAYS))
        stock_fields: dict[Any, Any] = {
            vol.Required(
                CONF_STOCK_CHECK, default=val("stock", CONF_STOCK_CHECK, True)
            ): selector.BooleanSelector(),
            **{
                vol.Required(
                    f"days_{key}", default=entered.get("stock", {}).get(f"days_{key}", days)
                ): _number(0, MAX_DAYS, words["days"])
                for key, days in days_now.items()
            },
        }

        # Aldrig ``default={}`` på en sektion: så sender Home Assistants side den tom, og dens
        # egne felter tæller som ikke udfyldt. Det spærrede for at gemme i 0.41.0.
        schema = vol.Schema(
            {
                vol.Required("people"): section(vol.Schema(people_fields), {"collapsed": False}),
                vol.Required("change"): section(vol.Schema(change_fields), {"collapsed": False}),
                vol.Required("food"): section(vol.Schema(food_fields), {"collapsed": False}),
                vol.Required("menu"): section(vol.Schema(menu_fields), {"collapsed": False}),
                vol.Required("shop"): section(vol.Schema(shop_fields), {"collapsed": False}),
                vol.Required("lists"): section(vol.Schema(lists_fields), {"collapsed": False}),
                vol.Optional("rema_app"): section(vol.Schema(rema_fields), {"collapsed": True}),
                vol.Required("pantry"): section(vol.Schema(pantry_fields), {"collapsed": True}),
                vol.Optional("stock"): section(vol.Schema(stock_fields), {"collapsed": True}),
                vol.Required("rules"): section(vol.Schema(rules_fields), {"collapsed": True}),
                vol.Required("ai"): section(vol.Schema(ai_fields), {"collapsed": True}),
                vol.Required("schedule"): section(vol.Schema(schedule_fields), {"collapsed": True}),
                vol.Optional("smart"): section(vol.Schema(smart_fields), {"collapsed": True}),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors or {},
            description_placeholders={
                "persons": ", ".join(_label(p, today, self._lang) for p in persons)
            },
        )


EXPIRY_CHOICES = ("off", "0", "1", "2", "3", "5", "7")


def _expiry(value: Any) -> int:
    """Påmindelse om lager: "off" (eller -1) er fra, ellers dage før udløb."""
    if value in (None, ""):
        return DEFAULT_EXPIRY_DAYS
    if value == "off":
        return -1
    try:
        return max(-1, min(int(value), 14))
    except (TypeError, ValueError):
        return DEFAULT_EXPIRY_DAYS


def _expiry_choice(value: Any) -> str:
    """Det valg i listen, der passer bedst til en gemt værdi."""
    days = _expiry(value)
    if days < 0:
        return "off"
    choices = [int(c) for c in EXPIRY_CHOICES if c != "off"]
    return str(min(choices, key=lambda c: (abs(c - days), c)))


def _number(low: int, high: int, unit: str, step: int = 1) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=low,
            max=high,
            step=step,
            unit_of_measurement=unit,
            mode=selector.NumberSelectorMode.BOX,
        )
    )
