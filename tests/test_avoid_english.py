"""Det, I ikke vil have i maden, skrevet på engelsk. Og ord, der ligner, men er noget andet."""

import pytest

from engine.avoid import avoids_name


@pytest.mark.parametrize(
    ("avoid", "name"),
    [
        ("pork", "bacon"),
        ("pork", "hamburgerryg"),
        ("mushrooms", "champignoner"),
        ("mushrooms", "chestnut mushroom"),
        ("fish", "salmon"),
        ("fish", "laks"),
        ("shellfish", "rejer"),
        ("nuts", "almonds"),
        ("cheese", "parmesan"),
        ("eggs", "æggenudler"),
        ("tomatoes", "cherry tomato"),
        ("olives", "green olives"),
        ("oliven", "sorte oliven"),
    ],
)
def test_found(avoid, name):
    assert avoids_name(name, [avoid])


@pytest.mark.parametrize(
    ("avoid", "name"),
    [
        ("oliven", "olivenolie"),
        ("oliven", "ekstra jomfru olivenolie"),
        ("olives", "olive oil"),
        ("pork", "hamburger buns"),
        ("pork", "graham flour"),
        ("eggs", "eggplant"),
        ("nuts", "nutmeg"),
        ("nuts", "butternut squash"),
        ("chips", "chipotle"),
        ("ris", "couscous"),
    ],
)
def test_something_else(avoid, name):
    assert not avoids_name(name, [avoid])
