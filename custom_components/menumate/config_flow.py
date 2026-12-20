"""Opsætning og indstillinger."""

from __future__ import annotations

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
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_AI_ENTITY,
    CONF_AUTO,
    CONF_AUTO_HOUR,
    CONF_AUTO_WEEKDAY,
    CONF_DINNERS,
    CONF_DISLIKE_FOREVER,
    CONF_DISLIKE_WEEKS,
    CONF_INCLUDE_ONLINE,
    CONF_MAX_MINUTES,
    CONF_PERSONS,
    CONF_RADIUS,
    CONF_REPEAT_WEEKS,
    CONF_STAPLES,
    CONF_TOWN,
    CONF_USE_APP_PRICE,
    CONF_WISHES,
    DEFAULT_AUTO_HOUR,
    DEFAULT_AUTO_WEEKDAY,
    DEFAULT_DINNERS,
    DEFAULT_DISLIKE_WEEKS,
    DEFAULT_MAX_MINUTES,
    DEFAULT_RADIUS_KM,
    DEFAULT_REPEAT_WEEKS,
    DOMAIN,
)
from .engine.ingredients import DEFAULT_STAPLES
from .engine.models import Person, Sex

SEX_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[s.value for s in Sex],
        translation_key="sex",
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


def _person_fields(defaults: dict[str, Any] | None = None) -> dict[Any, Any]:
    defaults = defaults or {}
    return {
        vol.Required("name", default=defaults.get("name", "")): selector.TextSelector(),
        vol.Required("sex", default=defaults.get("sex", Sex.OTHER.value)): SEX_SELECTOR,
        vol.Required("age", default=defaults.get("age", 30)): AGE_SELECTOR,
    }


def _make_person(user_input: dict[str, Any]) -> dict[str, Any]:
    return Person(
        id=uuid.uuid4().hex[:8],
        name=str(user_input["name"]).strip(),
        sex=Sex(user_input["sex"]),
        age=int(user_input["age"]),
        age_as_of=date.today(),
    ).to_dict()


def _validate_person(user_input: dict[str, Any], existing: list[dict[str, Any]]) -> dict[str, str]:
    name = str(user_input.get("name", "")).strip()
    if not name:
        return {"name": "name_required"}
    if any(p["name"].casefold() == name.casefold() for p in existing):
        return {"name": "name_exists"}
    return {}


class MenuMateConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MenuMateOptionsFlow:
        return MenuMateOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_person(user_input, [])
            if not errors:
                options = {
                    CONF_PERSONS: [_make_person(user_input)],
                    CONF_TOWN: str(user_input.get(CONF_TOWN, "")).strip(),
                    CONF_RADIUS: float(user_input[CONF_RADIUS]),
                }
                return self.async_create_entry(title="MenuMate", data={}, options=options)

        schema = vol.Schema(
            {
                **_person_fields(user_input),
                vol.Optional(
                    CONF_TOWN, default=(user_input or {}).get(CONF_TOWN, "")
                ): selector.TextSelector(),
                vol.Required(
                    CONF_RADIUS, default=(user_input or {}).get(CONF_RADIUS, DEFAULT_RADIUS_KM)
                ): RADIUS_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class MenuMateOptionsFlow(OptionsFlow):
    """Indstillinger. Ændringer gemmes først, når man vælger "Gem og luk"."""

    def __init__(self) -> None:
        self._options: dict[str, Any] | None = None

    @property
    def options(self) -> dict[str, Any]:
        if self._options is None:
            self._options = dict(self.config_entry.options)
        return self._options

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "add_person",
                "remove_person",
                "plan",
                "stores",
                "ai",
                "schedule",
                "finish",
            ],
        )

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_create_entry(data=self.options)

    # --- personer ------------------------------------------------------------

    async def async_step_add_person(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        persons: list[dict[str, Any]] = list(self.options.get(CONF_PERSONS, []))
        if user_input is not None:
            errors = _validate_person(user_input, persons)
            if not errors:
                persons.append(_make_person(user_input))
                self.options[CONF_PERSONS] = persons
                return await self.async_step_init()
        return self.async_show_form(
            step_id="add_person",
            data_schema=vol.Schema(_person_fields(user_input)),
            errors=errors,
        )

    async def async_step_remove_person(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        persons: list[dict[str, Any]] = list(self.options.get(CONF_PERSONS, []))
        errors: dict[str, str] = {}
        if user_input is not None:
            chosen = set(user_input.get("persons", []))
            remaining = [p for p in persons if p["id"] not in chosen]
            if chosen and not remaining:
                errors["persons"] = "last_person"
            else:
                self.options[CONF_PERSONS] = remaining
                return await self.async_step_init()

        choices = [
            selector.SelectOptionDict(value=p["id"], label=f"{p['name']} ({p['age']} år)")
            for p in persons
        ]
        schema = vol.Schema(
            {
                vol.Optional("persons", default=[]): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=choices, multiple=True, mode=selector.SelectSelectorMode.LIST
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_person", data_schema=schema, errors=errors)

    # --- indstillinger -------------------------------------------------------

    async def async_step_plan(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self.options.update(
                {
                    CONF_DINNERS: int(user_input[CONF_DINNERS]),
                    CONF_MAX_MINUTES: int(user_input[CONF_MAX_MINUTES]),
                    CONF_REPEAT_WEEKS: int(user_input[CONF_REPEAT_WEEKS]),
                    CONF_DISLIKE_WEEKS: int(user_input[CONF_DISLIKE_WEEKS]),
                    CONF_DISLIKE_FOREVER: bool(user_input[CONF_DISLIKE_FOREVER]),
                    CONF_WISHES: str(user_input.get(CONF_WISHES, "")).strip(),
                }
            )
            return await self.async_step_init()

        o = self.options
        schema = vol.Schema(
            {
                vol.Required(CONF_DINNERS, default=o.get(CONF_DINNERS, DEFAULT_DINNERS)): _number(
                    1, 14, "retter"
                ),
                vol.Required(
                    CONF_MAX_MINUTES, default=o.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES)
                ): _number(5, 240, "min", step=5),
                vol.Required(
                    CONF_REPEAT_WEEKS, default=o.get(CONF_REPEAT_WEEKS, DEFAULT_REPEAT_WEEKS)
                ): _number(0, 26, "uger"),
                vol.Required(
                    CONF_DISLIKE_WEEKS, default=o.get(CONF_DISLIKE_WEEKS, DEFAULT_DISLIKE_WEEKS)
                ): _number(0, 104, "uger"),
                vol.Required(
                    CONF_DISLIKE_FOREVER, default=o.get(CONF_DISLIKE_FOREVER, False)
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_WISHES, description={"suggested_value": o.get(CONF_WISHES, "")}
                ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            }
        )
        return self.async_show_form(step_id="plan", data_schema=schema)

    async def async_step_stores(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self.options.update(
                {
                    CONF_TOWN: str(user_input.get(CONF_TOWN, "")).strip(),
                    CONF_RADIUS: float(user_input[CONF_RADIUS]),
                    CONF_INCLUDE_ONLINE: bool(user_input[CONF_INCLUDE_ONLINE]),
                    CONF_USE_APP_PRICE: bool(user_input[CONF_USE_APP_PRICE]),
                }
            )
            return await self.async_step_init()

        o = self.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TOWN, description={"suggested_value": o.get(CONF_TOWN, "")}
                ): selector.TextSelector(),
                vol.Required(
                    CONF_RADIUS, default=o.get(CONF_RADIUS, DEFAULT_RADIUS_KM)
                ): RADIUS_SELECTOR,
                vol.Required(
                    CONF_INCLUDE_ONLINE, default=o.get(CONF_INCLUDE_ONLINE, False)
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_USE_APP_PRICE, default=o.get(CONF_USE_APP_PRICE, True)
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="stores", data_schema=schema)

    async def async_step_ai(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self.options[CONF_AI_ENTITY] = user_input.get(CONF_AI_ENTITY) or ""
            self.options[CONF_STAPLES] = str(user_input.get(CONF_STAPLES, "")).strip()
            return await self.async_step_init()

        o = self.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_AI_ENTITY, description={"suggested_value": o.get(CONF_AI_ENTITY) or None}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
                vol.Optional(
                    CONF_STAPLES,
                    description={
                        "suggested_value": o.get(CONF_STAPLES) or ", ".join(DEFAULT_STAPLES)
                    },
                ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            }
        )
        return self.async_show_form(step_id="ai", data_schema=schema)

    async def async_step_schedule(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self.options.update(
                {
                    CONF_AUTO: bool(user_input[CONF_AUTO]),
                    CONF_AUTO_WEEKDAY: int(user_input[CONF_AUTO_WEEKDAY]),
                    CONF_AUTO_HOUR: int(user_input[CONF_AUTO_HOUR]),
                }
            )
            return await self.async_step_init()

        o = self.options
        schema = vol.Schema(
            {
                vol.Required(CONF_AUTO, default=o.get(CONF_AUTO, True)): selector.BooleanSelector(),
                vol.Required(
                    CONF_AUTO_WEEKDAY, default=str(o.get(CONF_AUTO_WEEKDAY, DEFAULT_AUTO_WEEKDAY))
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[str(i) for i in range(7)],
                        translation_key="weekday",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(
                    CONF_AUTO_HOUR, default=o.get(CONF_AUTO_HOUR, DEFAULT_AUTO_HOUR)
                ): _number(0, 23, "kl."),
            }
        )
        return self.async_show_form(step_id="schedule", data_schema=schema)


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
