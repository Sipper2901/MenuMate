"""Sensorer: ugens menu, dagens ret, skønnet pris og lager."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MenuMateConfigEntry
from .engine.ingredients import format_amount
from .engine.purchases import pack_sizes
from .engine.thaw import needs_thaw, thaw_hours
from .entity import MenuMateEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            MenuSensor(manager),
            TodaySensor(manager),
            PriceSensor(manager),
            PantrySensor(manager),
            EconomySensor(manager),
        ]
    )


class MenuSensor(MenuMateEntity, SensorEntity):
    """Antal retter på ugens menu. Selve retterne ligger i attributten ``dinners``."""

    _unrecorded_attributes = frozenset(
        {
            "progress_view",
            "dinners",
            "notes",
            "household",
            "stores",
            "preferences",
            "progress",
            "started_at",
            "fridge",
            "extras",
            "timers",
            "votes",
            "freezer_meals",
            "parties",
            "guest_cards",
            "saved_weeks",
            "week_nutrition",
        }
    )
    _attr_icon = "mdi:silverware-fork-knife"

    def __init__(self, manager) -> None:
        super().__init__(manager, "menu")

    @property
    def native_value(self) -> int:
        return len(self.manager.dinners)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        manager = self.manager
        return {
            "dinners": [manager.dinner_attributes(d) for d in manager.dinners],
            "notes": manager.all_notes(),
            "generating": manager.generating,
            "progress": manager.progress,
            "progress_view": manager.progress_view(),
            "started_at": manager.started_at.isoformat() if manager.started_at else None,
            "duration_seconds": manager.last_duration,
            "preferences": manager.preferences(),
            "last_error": manager.last_error,
            "generated_at": manager.generated_at.isoformat() if manager.generated_at else None,
            "household": manager.household_summary(),
            "stores": list(manager.chains),
            "approve_first": manager.approve_first,
            "approved_at": manager.approved_at.isoformat() if manager.approved_at else None,
            "waiting_for_approval": manager.waiting_for_approval,
            "busy_days": manager.busy_days_state(),
            "eating_out": manager.eating_out_state(),
            "removed_dish": manager.dropped_state(),
            "fridge": manager.fridge_state(),
            "extras": manager.extras_state(),
            "freezer_meals": manager.freezer_state(),
            "parties": manager.party_state(),
            "guest_cards": manager.guests_state(),
            "saved_weeks": manager.weeks_state(),
            "week_nutrition": manager.week_nutrition(),
            "timers": list(manager.timers),
            "votes": manager.votes_state(),
        }


class TodaySensor(MenuMateEntity, SensorEntity):
    """Dagens ret. Er der ingen i dag, står den næste ret i attributterne."""

    _unrecorded_attributes = frozenset(
        {"ingredients", "ingredient_info", "steps", "description", "allergy"}
    )
    _attr_icon = "mdi:chef-hat"

    def __init__(self, manager) -> None:
        super().__init__(manager, "today")

    def _today(self):
        today = dt_util.now().date()
        return next((d for d in self.manager.dinners if d.day == today), None)

    @property
    def native_value(self) -> str | None:
        dinner = self._today()
        return dinner.dish.name if dinner else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        dinner = self._today()
        if dinner is not None:
            return self.manager.dinner_attributes(dinner)
        today = dt_util.now().date()
        upcoming = sorted((d for d in self.manager.dinners if d.day > today), key=lambda d: d.day)
        if not upcoming:
            return {}
        return {"next_dish": upcoming[0].dish.name, "next_date": upcoming[0].day.isoformat()}


class PriceSensor(MenuMateEntity, SensorEntity):
    """Skønnet pris for indkøbslisten, med fordeling på butikker.

    Uden ``state_class``: prisen er ugens skøn, ikke et tal der lægges sammen over tid.
    """

    _unrecorded_attributes = frozenset({"by_store", "lists", "food_waste", "review", "bargains"})
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "DKK"

    def __init__(self, manager) -> None:
        super().__init__(manager, "shopping_total")

    @property
    def native_value(self) -> float:
        # Kendte priser plus et skøn for varerne uden pris: samme tal, som dagenes priser giver.
        return self.manager.shopping.total_with_guess

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        shopping = self.manager.shopping
        manager = self.manager
        return {
            "by_store": shopping.store_totals(manager.tr("shopping_generic"), with_guess=True),
            "items_without_price": shopping.unpriced,
            "known_total": shopping.estimated_total,
            "guessed_total": shopping.guessed_total,
            "own_total": manager.own_total(),
            "lists": manager.store_lists(),
            "food_waste": manager.waste_state(),
            "review": manager.review_state(),
            "bargains": manager.bargains_state(),
        }


class PantrySensor(MenuMateEntity, SensorEntity):
    """Antal ting på lageret. Listen ligger i attributten ``items``."""

    _unrecorded_attributes = frozenset({"items", "staples", "preferred"})
    _attr_icon = "mdi:fridge-outline"

    def __init__(self, manager) -> None:
        super().__init__(manager, "pantry")

    @property
    def native_value(self) -> int:
        return len(self.manager.pantry.items)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        manager = self.manager
        language = manager.language
        packs = pack_sizes(manager.ledger, [i.name for i in manager.pantry.items])
        first = manager.pantry.use_first(dt_util.now().date(), freezer=manager.freezer_first)
        return {
            "items": [
                {
                    **item.to_dict(),
                    "text": item.text(language),
                    "step": item.step(packs.get(item.name))[0],
                    "step_unit": item.step(packs.get(item.name))[1],
                    # Vises på kortet, når + og − følger pakken fra kvitteringen.
                    "pack": format_amount(*packs[item.name], language)
                    if item.name in packs and item.step(packs[item.name]) != item.step()
                    else None,
                    "use_first": any(item is i for i in first),
                    "thaw_hours": thaw_hours(item) if needs_thaw(item) else None,
                    "check": day.isoformat() if (day := manager.check_date(item)) else None,
                    "check_own": manager.own_check(item),
                }
                for item in manager.pantry.items
            ],
            "list_stale": manager.list_stale and manager.has_plan,
            "staples": manager.staples_state(),
            "staple_store": manager.staple_store(),
            "milk": manager.milk,
            "preferred": [
                {"item": ", ".join(p.generic), "preferred": p.preferred} for p in manager.preferred
            ],
            "expiry_days": manager.expiry_days,
            "stock_due": [{"name": i.name, "text": i.text(language)} for i in manager.stock_due()],
            "expiring": [
                {
                    "name": item.name,
                    "text": item.text(language),
                    "expires": item.expires.isoformat() if item.expires else None,
                }
                for item in manager.expiring()
            ],
        }


class EconomySensor(MenuMateEntity, SensorEntity):
    """Hvad maden har kostet i denne måned (kvitteringer, ellers de afkrydsede varers priser).

    Attributterne har budgettet, hvad der er tilbage, ugerne, kvitteringerne og hvad de lavede
    måltider kostede. Uden ``state_class``: tallet starter forfra hver måned."""

    _unrecorded_attributes = frozenset({"weeks", "meals", "receipts", "week_report"})
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "DKK"
    _attr_icon = "mdi:cash-register"

    def __init__(self, manager) -> None:
        super().__init__(manager, "spent_month")

    @property
    def native_value(self) -> float:
        return self.manager.economy()["spent"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = dict(self.manager.economy())
        data.pop("spent", None)
        return data
