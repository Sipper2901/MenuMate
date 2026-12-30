"""Kortet er ren JavaScript uden byggetrin. Her kontrolleres kun, at filen er gyldig."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

CARD = (
    Path(__file__).resolve().parent.parent / "custom_components/menumate/frontend/menumate-card.js"
)


def test_card_file_exists_and_registers_itself():
    text = CARD.read_text(encoding="utf-8")
    assert '["menumate-card", MenuMateCard]' in text
    assert 'type: "menumate-card"' in text


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_card_is_valid_javascript():
    result = subprocess.run(
        ["node", "--check", str(CARD)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_the_shopping_list_works_without_a_connection():
    test = Path(__file__).with_name("offline.test.mjs")
    result = subprocess.run(
        ["node", "--test", str(test)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout


def test_every_file_the_card_asks_for_is_served():
    init = (CARD.parent.parent / "__init__.py").read_text(encoding="utf-8")
    for name in ("look.js", *re.findall(r'part\("([\w.]+)"\)', CARD.read_text(encoding="utf-8"))):
        assert f'"{name}"' in init and CARD.with_name(name).is_file(), name


def test_every_service_the_card_calls_exists():
    text = CARD.read_text(encoding="utf-8")
    services = (CARD.parent.parent / "services.yaml").read_text(encoding="utf-8")
    for name in (
        "generate_plan",
        "start_timer",
        "stop_timer",
        "vote",
        "ask_for_votes",
        "use_bottle",
        "undo_bottle",
        "find_barcode",
        "add_scanned_item",
        "answer_stock_check",
        "set_check_date",
        "get_recipes",
        "share_recipe",
        "stop_sharing_recipe",
        "import_recipe",
        "clear_recipe_draft",
        "mark_recipe",
        "add_recipe",
        "remove_recipe",
        "restore_recipe",
        "delete_binned_recipe",
        "plan_recipe",
        "unplan_recipe",
        "planned_recipe_done",
        "planned_recipe_have",
        "rate_dish",
        "replace_dish",
        "set_day_guests",
        "add_pantry_item",
        "remove_pantry_item",
        "throw_out",
        "set_category_limit",
        "recalculate_shopping_list",
        "update_pantry_item",
        "mark_cooked",
        "skip_dish",
        "add_staple",
        "remove_staple",
        "staple_missing",
        "set_preferred_product",
        "remove_preferred_product",
        "add_shopping_item",
        "set_menu_days",
        "set_wishes",
        "stop_generation",
        "set_milk",
        "milk_choice",
        "add_avoid_item",
        "set_allergies",
        "set_freezer_meals",
        "set_freezer_day",
        "eat_from_freezer",
        "remove_freezer_meal",
        "save_week",
        "use_week",
        "remove_week",
        "make_lunches",
        "plan_party",
        "cancel_party",
        "save_guest",
        "remove_guest",
        "remove_avoid_item",
        "set_chef_name",
        "swap_dishes",
        "set_cooking_time",
        "add_favorite_item",
        "remove_favorite_item",
        "set_seasoning",
        "set_budget",
        "add_receipt",
        "remove_receipt",
        "easy_evening",
        "clear_shopping_list",
        "reset_memory",
        "get_history",
        "set_history_days",
        "use_alternative",
        "approve_menu",
        "read_receipt",
        "eat_out",
        "set_cook",
        "review_shopping_list",
        "answer_suggestion",
        "undo_swap",
        "set_cook_options",
        "fridge_dish",
        "fridge_dish_to_list",
        "fridge_dish_save",
        "fridge_dish_done",
    ):
        assert f'"{name}"' in text
        assert f"\n{name}:" in "\n" + services


def test_card_texts_exist_in_both_languages():
    import re

    text = CARD.read_text(encoding="utf-8")
    start = text.index("const TEXT")
    da_at, en_at = text.index("\n  da: {", start), text.index("\n  en: {", start)
    key = re.compile(r"^    (\w+):", re.MULTILINE)
    da = set(key.findall(text[da_at:en_at]))
    en = set(key.findall(text[en_at : text.index("\n};", en_at)]))
    assert da - en == set(), "mangler på engelsk"
    assert en - da == set(), "mangler på dansk"
    # Alle tekster, der bruges som t.<navn>, findes
    used = set(re.findall(r"\bt\.(\w+)", text))
    assert used - da - {"diet", "spice"} == set(), "bruges, men findes ikke"


def test_no_name_is_both_a_method_and_a_value():
    """``this._lines`` var både en metode og kvitteringens linjer, så kortet gik i stå."""
    text = CARD.read_text(encoding="utf-8")
    for part in re.split(r"^class ", text, flags=re.MULTILINE)[1:]:
        methods = set(re.findall(r"^  (?:async |get |set )?(_\w+)\(", part, re.MULTILINE))
        values = set(re.findall(r"this\.(_\w+)\s*=[^=]", part))
        called = set(re.findall(r"this\.(_\w+)\(", part))
        assert not methods & values, methods & values
        assert not called - methods - values, called - methods - values


def test_the_card_follows_its_own_width():
    """Mobil, iPad og computer: kortets egen bredde bestemmer, ikke skærmens."""
    text = CARD.read_text(encoding="utf-8")
    assert "@media (max-width" not in text
    assert "@container (min-width: 700px)" in text and "@container (min-width: 1050px)" in text
    assert "@media (pointer: coarse)" in text
    for box in ("days", "stores", "notes"):
        assert f'<div class="{box}">' in text


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_times_in_the_steps_become_timers():
    text = CARD.read_text(encoding="utf-8")
    code = text[text.index("function stepTimers") : text.index("/** Tiden til et klokkeslæt")]
    cases = {
        "Kog pastaen i 10-12 min": [10],
        "Lad dejen hæve i 1 time": [60],
        "Steg i 1 time og 20 min": [80],
        "Bag i 45 minutter, og lad den hvile 5 min.": [45, 5],
        "Kog i et kvarter": [15],
        "Kog i tre kvarter": [45],
        "Bag i en time og et kvarter": [75],
        "Bag i en time og 20 minutter": [80],
        "Lad det simre en halv time": [30],
        "Skær 2 løg, og tænd ovnen på 200 grader": [],
        "Kog 1,5 l vand": [],
        "Bake for 25 minutes": [25],
        "Lad det trække i 1/2 time": [30],
        "Bag i 1 1/2 time": [90],
        "Kog i 1 minut": [1],
        "Efter 2 timers hævning": [120],
        "Lad det simre i to timer": [120],
        "Rest for half an hour": [30],
        "Simmer for two hours": [120],
    }
    script = code + "console.log(JSON.stringify(" + json.dumps(list(cases)) + ".map(stepTimers)))"
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == list(cases.values())
