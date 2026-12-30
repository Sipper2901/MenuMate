"""Kold mad: retter uden noget, der skal varmes (smørrebrød, salat, rugbrød med pålæg).

Kold mad er fint til aftensmad, men højst så mange gange om ugen, som man vælger. En ret regnes
for kold, hvis ingen af trinene varmer noget.
"""

from __future__ import annotations

import re

from .ai_output import Dish

DEFAULT_MAX_COLD = 1
_HEAT = re.compile(
    r"\b(ovn\w*|bag(?!efter|uett|el)\w*|steg\w*|kog\w*|simr\w*|svits\w*|brun\w*|grill\w*|pande\w*|gryde\w*|"
    r"varm\w*|damp\w*|rist\w*|opvarm\w*|mikro\w*|airfryer\w*|frituresteg\w*|wok\w*|lun\w*|"
    r"oven|bake\w*|fry\w*|fried|boil\w*|simmer\w*|roast\w*|heat\w*|steam\w*|saut\w*|toast\w*|"
    r"pan|pot|warm\w*|microwave\w*|cook\w*)\b",
    re.IGNORECASE,
)
# "Kog" i "kogebog" og "varm" i "varmt vand" er sjældne nok i en opskrift til at være ligegyldige.


def is_cold(dish: Dish) -> bool:
    """Skal intet varmes? Navn, beskrivelse og trin gennemsøges for ord som steg, kog og ovn."""
    text = " ".join([dish.name, dish.description, *dish.steps])
    return not _HEAT.search(text)
