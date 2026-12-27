"""Kernetemperatur: hvor varmt kød, fjerkræ og fisk skal være i midten, før det er færdigt.

Tallene følger de almindelige danske råd: fjerkræ og hakket kød skal op på 75 °C hele vejen
igennem, fordi bakterierne kan sidde inde i kødet. Hele stykker okse- og lammekød har kun
bakterier på overfladen og må gerne være rosa indeni, når overfladen er godt brunet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .ai_output import Dish
from .aisles import classify
from .ingredients import normalise_name
from .similarity import FLAVOURINGS


@dataclass(frozen=True, slots=True)
class CoreTemp:
    key: str  # stabilt id, fx "poultry"
    da: str
    en: str
    temp: str  # fx "75 °C" eller "55-60 °C"
    note_da: str = ""
    note_en: str = ""

    def text(self, language: str = "da") -> str:
        name = self.da if language == "da" else self.en
        note = self.note_da if language == "da" else self.note_en
        return f"{name}: {self.temp}" + (f" ({note})" if note else "")


POULTRY = CoreTemp(
    "poultry", "Kylling/fjerkræ", "Chicken/poultry", "75 °C", "gennemstegt", "cooked through"
)
MINCED = CoreTemp(
    "minced",
    "Hakket kød",
    "Minced meat",
    "75 °C",
    "også frikadeller og bøffer",
    "also meatballs and burgers",
)
SAUSAGE = CoreTemp("sausage", "Pølser", "Sausages", "75 °C")
PORK = CoreTemp(
    "pork",
    "Svinekød (hele stykker)",
    "Pork (whole cuts)",
    "65-70 °C",
    "let rosa ved 65 °C",
    "slightly pink at 65 °C",
)
BEEF = CoreTemp(
    "beef",
    "Oksekød (hele stykker)",
    "Beef (whole cuts)",
    "55-60 °C",
    "rosa; 70 °C for gennemstegt",
    "pink; 70 °C for well done",
)
LAMB = CoreTemp("lamb", "Lam", "Lamb", "58-62 °C", "rosa", "pink")
SALMON = CoreTemp(
    "salmon",
    "Laks",
    "Salmon",
    "50-52 °C",
    "saftig og let glasagtig i midten",
    "moist and just translucent in the middle",
)
WHITE_FISH = CoreTemp("fish", "Hvid fisk", "White fish", "55 °C", "flager let", "flakes easily")
SHELLFISH = CoreTemp("shellfish", "Rejer", "Prawns", "63 °C", "faste og lyserøde", "firm and pink")

# (temperatur, ord der skal stå i varen). Rækkefølgen tæller: hakket og pølser før okse og svin.
_RULES: tuple[tuple[CoreTemp, tuple[str, ...]], ...] = (
    (
        MINCED,
        ("hakket", "hakkekød", "hakkebøf", "fars", "minced", "ground", "frikadelle", "kødboller"),
    ),
    (SAUSAGE, ("pølse", "sausage", "medister")),
    (POULTRY, ("kylling", "kalkun", "and", "chicken", "turkey", "duck", "høne")),
    (SALMON, ("laks", "salmon")),
    (WHITE_FISH, ("torsk", "sej", "kuller", "rødspætte", "fiskefilet", "cod", "haddock")),
    (SHELLFISH, ("reje", "shrimp", "prawn")),
    (PORK, ("svin", "gris", "flæsk", "mørbrad", "kotelet", "nakke", "pork", "tenderloin")),
    (BEEF, ("okse", "bøf", "entrecote", "beef", "steak", "kalv")),
    (LAMB, ("lam", "lamb")),
)

# Varer, der allerede er færdige og kun skal varmes, eller ikke er kød.
_SKIP = (
    "røget",
    "gravad",
    "gravet",
    "smoked",
    "pålæg",
    "bouillon",
    "fond",
    "sauce",
    "tun",
    "tuna",
    "skinke",
    "bacon",
)
# Hakket kød skal op på 75 °C, også når det hedder oksefars, hakkebøffer eller kødboller.
_MINCED = re.compile(r"fars|hakkebøf|burgerbøf|bøffer|kødbolle|meatball|patty|patties")
_PLANT = ("plante", "vegetar", "vegan", "linse", "bønne", "kikært", "svampe", "soja")


def _words(text: str) -> list[str]:
    return re.findall(r"[\wæøå]+", normalise_name(text))


def core_temps(dish: Dish) -> list[CoreTemp]:
    """Kernetemperaturer for rettens kød, fjerkræ og fisk, uden dubletter."""
    found: list[CoreTemp] = []
    for ingredient in dish.ingredients:
        words = _words(ingredient.match_name)
        if any(w.startswith(s) for w in words for s in _SKIP):
            continue
        if any(w.startswith(_PLANT) or w.endswith(FLAVOURINGS) for w in words):
            continue
        if any(_MINCED.search(w) for w in words):
            if MINCED not in found:
                found.append(MINCED)
            continue
        meat = classify(ingredient.match_name) == "meat_fish"
        for temp, starts in _RULES:
            if temp is MINCED and not meat:
                continue  # "hakket persille" er ikke hakket kød
            hit = any(
                w.startswith(s) and not (s == "and" and w not in ("and", "andebryst", "andelår"))
                for w in words
                for s in starts
            )
            if hit:
                if temp not in found:
                    found.append(temp)
                break
    return found


_CORE_STEP = re.compile(
    r"((?:kernetemperatur\w*|(?:core|internal) temperature)\D{0,30}?)(\d{2})"
    r"(?:\s*(?:-|–|til|to)\s*(\d{2}))?"  # "65-70 °C": begge tal skal være høje nok
    r"(?=\s*(?:°|grader|degrees))",
    re.IGNORECASE,
)
_FULLY_COOKED = 75


def safe_temps(dish: Dish) -> Dish:
    """Ret en for lav kernetemperatur i trinene for fjerkræ, hakket kød og pølser til 75 °C.

    Kun når alt kødet i retten skal have 75 °C, så et trin om laks eller bøf ikke bliver ændret."""
    temps = core_temps(dish)
    if not temps or any(t.temp != f"{_FULLY_COOKED} °C" for t in temps):
        return dish

    def fix(match: re.Match[str]) -> str:
        low = max(int(match[2]), _FULLY_COOKED)
        high = max(int(match[3] or 0), low)
        return f"{match[1]}{low}" + (f"-{high}" if high > low else "")

    steps = tuple(_CORE_STEP.sub(fix, s) for s in dish.steps)
    return dish if steps == dish.steps else replace(dish, steps=steps)
