"""Næringsindhold for en ret: kalorier, protein, fedt og kulhydrat pr. 100 g og pr. portion.

Regnes ud i kode fra en tabel med almindelige råvarer (ca.-værdier pr. 100 g rå vare, afrundet
fra danske og internationale fødevaretabeller), så det virker uden internet og uden at spørge
AI'en. Varer, der ikke står i tabellen, tæller ikke med; ``coverage`` siger, hvor stor en del af
rettens vægt tallene bygger på.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from .ai_output import Dish
from .ingredients import normalise_name, to_base

# navn -> (kcal, protein g, fedt g, kulhydrat g) pr. 100 g
TABLE: dict[str, tuple[float, float, float, float]] = {
    # fjerkræ, kød og fisk
    "kyllingebryst": (106, 23, 1.5, 0),
    "kyllingefilet": (106, 23, 1.5, 0),
    "kyllingeinderfilet": (106, 23, 1.5, 0),
    "kyllingelår": (190, 18, 13, 0),
    "kyllingeoverlår": (170, 18, 10, 0),
    "kylling": (140, 21, 6, 0),
    "kalkun": (105, 23, 1.5, 0),
    "hakket oksekød": (175, 20, 10, 0),
    "hakket svinekød": (210, 18, 15, 0),
    "hakket kalv og flæsk": (190, 19, 12, 0),
    "hakket kød": (190, 19, 12, 0),
    "hakket kylling": (140, 20, 7, 0),
    "oksekød": (150, 22, 7, 0),
    "bøf": (150, 22, 7, 0),
    "oksefilet": (130, 22, 4.5, 0),
    "mørbrad": (110, 22, 2, 0),
    "svinekød": (200, 19, 14, 0),
    "kotelet": (190, 20, 12, 0),
    "nakkekotelet": (230, 17, 18, 0),
    "flæsk": (330, 14, 30, 0),
    "bacon": (400, 13, 39, 1),
    "skinke": (110, 20, 3, 1),
    "pølse": (260, 12, 22, 3),
    "pølser": (260, 12, 22, 3),
    "lam": (230, 18, 17, 0),
    "laks": (200, 20, 13, 0),
    "torsk": (75, 17, 0.7, 0),
    "sej": (80, 18, 1, 0),
    "kuller": (80, 18, 0.6, 0),
    "rødspætte": (85, 17, 1.8, 0),
    "fisk": (85, 18, 1, 0),
    "fiskefilet": (85, 18, 1, 0),
    "rejer": (85, 19, 1, 0),
    "tun": (110, 25, 1, 0),
    "tunfisk": (110, 25, 1, 0),
    "æg": (140, 12.5, 10, 0.5),
    "skrabeæg": (140, 12.5, 10, 0.5),
    "tofu": (120, 12, 7, 2),
    # bælgfrugter, kulhydrat
    "linser": (340, 25, 1.5, 50),
    "røde linser": (340, 25, 1.5, 50),
    "kikærter": (120, 7, 2.5, 16),
    "bønner": (100, 7, 0.5, 14),
    "kidneybønner": (100, 7, 0.5, 14),
    "kartofler": (75, 2, 0.1, 16),
    "kartoffel": (75, 2, 0.1, 16),
    "søde kartofler": (85, 1.6, 0.1, 19),
    "sød kartoffel": (85, 1.6, 0.1, 19),
    "ris": (350, 7, 0.6, 78),
    "jasminris": (350, 7, 0.6, 78),
    "basmatiris": (350, 7, 0.6, 78),
    "pasta": (355, 12.5, 1.5, 71),
    "spaghetti": (355, 12.5, 1.5, 71),
    "penne": (355, 12.5, 1.5, 71),
    "lasagneplader": (355, 12.5, 1.5, 71),
    "nudler": (360, 11, 2, 73),
    "couscous": (360, 12, 1.5, 72),
    "bulgur": (345, 12, 1.5, 70),
    "quinoa": (370, 14, 6, 64),
    "brød": (250, 9, 3, 45),
    "tortilla": (300, 8, 7, 50),
    "pitabrød": (270, 9, 1.5, 55),
    "rasp": (380, 12, 5, 72),
    "mel": (340, 10, 1, 72),
    "hvedemel": (340, 10, 1, 72),
    # grønt og frugt
    "broccoli": (34, 2.8, 0.4, 4),
    "blomkål": (25, 2, 0.3, 3),
    "gulerødder": (37, 0.8, 0.2, 7),
    "gulerod": (37, 0.8, 0.2, 7),
    "løg": (40, 1.1, 0.1, 8),
    "rødløg": (40, 1.1, 0.1, 8),
    "forårsløg": (32, 1.8, 0.2, 5),
    "hvidløg": (140, 6, 0.5, 28),
    "tomater": (19, 0.9, 0.2, 3),
    "tomat": (19, 0.9, 0.2, 3),
    "hakkede tomater": (22, 1.1, 0.2, 3.5),
    "flåede tomater": (22, 1.1, 0.2, 3.5),
    "passata": (30, 1.4, 0.2, 5),
    "tomatpuré": (80, 4.3, 0.5, 13),
    "peberfrugt": (30, 1, 0.3, 5.5),
    "squash": (18, 1.2, 0.3, 2.3),
    "agurk": (12, 0.6, 0.1, 2),
    "spinat": (23, 2.9, 0.4, 1.4),
    "salat": (15, 1.2, 0.2, 2),
    "champignon": (22, 3, 0.3, 1),
    "champignoner": (22, 3, 0.3, 1),
    "svampe": (22, 3, 0.3, 1),
    "porre": (30, 1.5, 0.3, 5),
    "ærter": (75, 5.5, 0.5, 10),
    "majs": (90, 3, 1.2, 16),
    "hvidkål": (25, 1.3, 0.1, 4),
    "spidskål": (25, 1.3, 0.1, 4),
    "rødkål": (30, 1.4, 0.2, 5.5),
    "grønne bønner": (30, 2, 0.2, 4),
    "aubergine": (22, 1, 0.2, 3),
    "selleri": (20, 1.2, 0.3, 2.5),
    "pastinak": (70, 1.2, 0.3, 15),
    "rødbeder": (40, 1.6, 0.1, 8),
    "ingefær": (80, 1.8, 0.8, 16),
    "citron": (30, 1, 0.3, 3),
    "lime": (30, 0.7, 0.2, 8),
    "avocado": (200, 2, 20, 2),
    "æble": (52, 0.3, 0.2, 12),
    "æbler": (52, 0.3, 0.2, 12),
    "ananas": (50, 0.5, 0.1, 12),
    "persille": (40, 3, 0.8, 5),
    "purløg": (30, 3, 0.7, 2),
    "basilikum": (25, 3, 0.6, 2.5),
    "koriander": (25, 2, 0.5, 4),
    # mejeri og fedtstof
    "mælk": (46, 3.5, 1.5, 4.7),
    "letmælk": (46, 3.5, 1.5, 4.7),
    "sødmælk": (64, 3.4, 3.5, 4.7),
    "piskefløde": (345, 2, 36, 3),
    "fløde": (300, 2.2, 30, 3.5),
    "madlavningsfløde": (120, 3, 9, 4),
    "creme fraiche": (190, 3, 18, 3),
    "cremefraiche": (190, 3, 18, 3),
    "skyr": (63, 11, 0.2, 4),
    "yoghurt": (60, 4, 1.5, 6),
    "smør": (740, 0.6, 82, 0.6),
    "margarine": (720, 0.2, 80, 0.5),
    "olie": (900, 0, 100, 0),
    "olivenolie": (900, 0, 100, 0),
    "rapsolie": (900, 0, 100, 0),
    "ost": (350, 26, 27, 0),
    "revet ost": (350, 26, 27, 0),
    "parmesan": (400, 35, 28, 0),
    "mozzarella": (250, 18, 19, 1),
    "feta": (260, 16, 21, 1),
    "flødeost": (250, 6, 24, 3),
    "kokosmælk": (180, 1.5, 18, 3),
    # til bagværk og dessert
    "chokolade": (540, 6, 33, 53),
    "kakao": (350, 20, 21, 14),
    "flormelis": (400, 0, 0, 100),
    "farin": (390, 0, 0, 97),
    "sirup": (310, 0, 0, 77),
    "marcipan": (490, 11, 27, 50),
    "nougat": (560, 7, 35, 54),
    "mandler": (610, 21, 53, 7),
    "mandelflager": (610, 21, 53, 7),
    "mandelmel": (610, 21, 53, 7),
    "kokosmel": (660, 7, 65, 6),
    "kartoffelmel": (330, 0.1, 0.1, 82),
    "majsstivelse": (350, 0.3, 0.1, 86),
    "maizena": (350, 0.3, 0.1, 86),
    "majsmel": (360, 8, 2.5, 74),
    "havregryn": (370, 13, 7, 59),
    "æggeblomme": (340, 16, 30, 0.5),
    "æggeblommer": (340, 16, 30, 0.5),
    "æggehvide": (48, 11, 0, 0.7),
    "æggehvider": (48, 11, 0, 0.7),
    "rosiner": (300, 3, 0.5, 68),
    "dadler": (285, 2.5, 0.4, 65),
    "kiks": (470, 7, 21, 63),
    "marmelade": (240, 0.4, 0.1, 58),
    "syltetøj": (240, 0.4, 0.1, 58),
    "banan": (90, 1.1, 0.3, 20),
    "bananer": (90, 1.1, 0.3, 20),
    "pære": (55, 0.3, 0.2, 12),
    "pærer": (55, 0.3, 0.2, 12),
    "appelsin": (47, 0.9, 0.1, 9),
    "appelsiner": (47, 0.9, 0.1, 9),
    "rabarber": (15, 0.8, 0.2, 1.5),
    "kirsebær": (55, 1, 0.3, 12),
    "bær": (45, 1, 0.4, 8),
    "mascarpone": (410, 5, 42, 4),
    "ricotta": (160, 9, 12, 3),
    "gær": (105, 13, 2, 9),
    "bagepulver": (100, 0, 0, 25),
    "natron": (0, 0, 0, 0),
    # det sidste
    "soyasauce": (60, 8, 0, 6),
    "sojasauce": (60, 8, 0, 6),
    "fiskesauce": (35, 5, 0, 4),
    "bouillon": (5, 0.5, 0.2, 0.5),
    # Ligner kød, pasta, smør og vand, men er noget helt andet
    "fond": (10, 1.5, 0.2, 0.5),
    "kyllingefond": (10, 1.5, 0.2, 0.5),
    "hønsefond": (10, 1.5, 0.2, 0.5),
    "oksefond": (10, 1.5, 0.2, 0.5),
    "kalvefond": (10, 1.5, 0.2, 0.5),
    "fiskefond": (10, 1.5, 0.2, 0.5),
    "kyllingekrydderi": (250, 10, 5, 40),
    "grillkrydderi": (250, 10, 5, 40),
    "pastasauce": (50, 1.5, 1.5, 7),
    "tomatsauce": (50, 1.5, 1.5, 7),
    "karrypasta": (110, 2.5, 5, 12),
    "currypasta": (110, 2.5, 5, 12),
    "chilipasta": (110, 2.5, 5, 12),
    "misopasta": (190, 12, 6, 25),
    "tomatpasta": (80, 4.3, 0.5, 13),
    "havrefløde": (150, 1, 13, 7),
    "sojafløde": (150, 2, 14, 3),
    "kokosfløde": (220, 2, 22, 4),
    "smøreost": (250, 9, 22, 4),
    "vandmelon": (33, 0.6, 0.2, 7.5),
    "vandkastanjer": (50, 1, 0.1, 11),
    "honningmelon": (36, 0.6, 0.1, 8),
    "sukkerærter": (42, 3, 0.2, 7.5),
    "smørdej": (390, 6, 25, 35),
    "butterdej": (390, 6, 25, 35),
    "kakaomælk": (60, 3.5, 1.5, 8),
    "chokolademælk": (60, 3.5, 1.5, 8),
    "peberrod": (48, 1.2, 0.7, 11),
    "peanutbutter": (600, 25, 50, 15),
    "peanutsmør": (600, 25, 50, 15),
    "jordnøddesmør": (600, 25, 50, 15),
    "kartoffelchips": (530, 6, 33, 50),
    "tortillachips": (490, 7, 23, 62),
    "hvidløgspulver": (330, 16, 0.7, 65),
    "løgpulver": (340, 10, 1, 65),
    "sukker": (400, 0, 0, 100),
    "honning": (320, 0.3, 0, 80),
    "nødder": (600, 20, 50, 15),
    "cashewnødder": (580, 18, 46, 27),
    "peanuts": (590, 26, 49, 13),
    "pesto": (450, 5, 45, 5),
    "ketchup": (110, 1, 0.2, 25),
    "sennep": (100, 6, 6, 6),
    "mayonnaise": (680, 1, 75, 1),
    "salt": (0, 0, 0, 0),
    "peber": (0, 0, 0, 0),
    "vand": (0, 0, 0, 0),
}

# Vægt i gram for ét stk, når opskriften tæller stykker. Supplerer ``shopping.AVG_PIECE_KG``.
PIECE_G: dict[str, float] = {
    "æg": 55,
    "skrabeæg": 55,
    "æggeblomme": 18,
    "æggeblommer": 18,
    "æggehvide": 35,
    "æggehvider": 35,
    "banan": 120,
    "bananer": 120,
    "pære": 150,
    "pærer": 150,
    "appelsin": 150,
    "appelsiner": 150,
    "kyllingebryst": 150,
    "kyllingefilet": 150,
    "kyllingelår": 200,
    "laks": 125,
    "fiskefilet": 125,
    "tortilla": 40,
    "pitabrød": 70,
    "brød": 50,
    "pølse": 70,
    "pølser": 70,
    "bouillon": 10,
    "persille": 30,
    "basilikum": 20,
    "koriander": 20,
    "purløg": 20,
}
CAN_G = 400  # en dåse
DENSITY: dict[str, float] = {"olie": 0.92, "olivenolie": 0.92, "rapsolie": 0.92, "honning": 1.4}

# Tørre varer suger vand, når de koges: 100 g tørre ris bliver til ca. 250 g kogte ris.
COOKED: dict[str, float] = {
    "ris": 2.5,
    "jasminris": 2.5,
    "basmatiris": 2.5,
    "pasta": 2.2,
    "spaghetti": 2.2,
    "penne": 2.2,
    "lasagneplader": 2.2,
    "nudler": 2.2,
    "couscous": 2.5,
    "bulgur": 2.5,
    "quinoa": 2.7,
    "linser": 2.5,
    "røde linser": 2.5,
}

_KEYS = sorted(TABLE, key=len, reverse=True)
_CAN_UNITS = {"dåse", "dåser", "can", "cans", "tin", "tins"}


# "Ristede løg" er ikke ris, "melon" er ikke mel, og "frost" er ikke ost.
_ONLY_LAST = frozenset({"ris", "mel", "ost"})
_NOT_KEY = ("karamel", "gris", "frost", "kompost", "anis", "radis")


def _part_of(key: str, word: str) -> bool:
    if word.endswith(key):
        return not word.endswith(_NOT_KEY)
    return word.startswith(key) and key not in _ONLY_LAST


@lru_cache(maxsize=4096)
def lookup(name: str) -> str | None:
    """Tabellens navn for en vare: "MADVÆRKET Hakket oksekød" -> "hakket oksekød"."""
    text = normalise_name(name)
    words = re.findall(r"[\wæøå]+", text)
    for key in _KEYS:
        if " " in key:
            if key in text:
                return key
            continue
        for word in words:
            if key == "æg" and word.endswith("æg"):
                return key
            if word == key or (len(key) >= 3 and _part_of(key, word)):
                return key
    return None


def _piece_grams(key: str | None, name: str) -> float | None:
    from .shopping import piece_weight  # undgå ring-import

    if key and key in PIECE_G:
        return PIECE_G[key]
    weight = piece_weight(name) or (piece_weight(key) if key else None)
    return weight * 1000 if weight else None


def grams(name: str, amount: float, unit: str, key: str | None = None) -> float | None:
    """Ingrediensens vægt i gram, eller None hvis den ikke kan regnes ud."""
    unit_key = unit.casefold().strip().rstrip(".")
    if unit_key in _CAN_UNITS:
        return amount * CAN_G
    if unit_key in ("fed", "clove", "cloves"):
        return amount * 5  # et fed hvidløg
    base = to_base(amount, unit)
    if base is None:
        return None
    if base.unit == "kg":
        return base.value * 1000
    if base.unit == "l":
        return base.value * 1000 * DENSITY.get(key or "", 1.0)
    piece = _piece_grams(key, name)
    return base.value * piece if piece else None


@dataclass(frozen=True, slots=True)
class Nutrition:
    kcal: float
    protein: float
    fat: float
    carbs: float

    def scaled(self, factor: float) -> Nutrition:
        return Nutrition(
            self.kcal * factor, self.protein * factor, self.fat * factor, self.carbs * factor
        )

    def to_dict(self) -> dict[str, float]:
        return {
            "kcal": round(self.kcal),
            "protein": round(self.protein, 1),
            "fat": round(self.fat, 1),
            "carbs": round(self.carbs, 1),
        }


MIN_COVERAGE = 0.5  # under det er tallene for usikre til at vise


def not_counted(dish: Dish) -> list[str]:
    """De varer, næringsindholdet ikke har med. Et drys krydderi er ikke værd at nævne."""
    found: dict[str, None] = {}
    for item in dish.ingredients:
        key = lookup(item.match_name)
        weight = grams(item.match_name, item.amount, item.unit, key)
        if item.unit != "knsp" and (weight is None or (key is None and weight > 10)):
            found.setdefault(item.name)
    return list(found)


def dish_nutrition(dish: Dish) -> dict[str, Any] | None:
    """Næringsindhold for retten: pr. 100 g og pr. voksenportion. None, hvis for lidt er kendt."""
    total_g = 0.0
    known_g = 0.0
    sums = [0.0, 0.0, 0.0, 0.0]
    for ingredient in dish.ingredients:
        key = lookup(ingredient.match_name)
        weight = grams(ingredient.match_name, ingredient.amount, ingredient.unit, key)
        if weight is None or weight <= 0:
            continue
        cooked = weight * COOKED.get(key or "", 1.0)
        total_g += cooked
        if key is None:
            continue
        known_g += cooked
        for i, value in enumerate(TABLE[key]):
            sums[i] += value * weight / 100
    if known_g <= 0 or total_g <= 0 or known_g / total_g < MIN_COVERAGE:
        return None
    whole = Nutrition(*sums)
    return {
        "per_100g": whole.scaled(100 / known_g).to_dict(),
        "per_portion": whole.scaled(total_g / known_g / dish.base_servings).to_dict(),
        "portion_g": round(total_g / dish.base_servings),
        "coverage": round(known_g / total_g, 2),
    }
