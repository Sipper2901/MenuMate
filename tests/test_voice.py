"""Stemmestyring: flere ting i én sætning (reglerne)."""

from __future__ import annotations

from datetime import date

import pytest

from engine.voice import KINDS, SENTENCES, name_forms, parse, prompt, read_answer

SUNDAY = date(2026, 12, 27)


def said(text: str, lang: str = "da") -> list[tuple]:
    found, unknown = parse(text, SUNDAY, lang)
    assert unknown == [], text
    return [(c.kind, c.items or c.text or c.day) for c in found]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Sæt mælk og kaffe på listen, vi har brugt smør, og vi spiser ude på fredag",
            [("add", ("mælk", "kaffe")), ("used", ("smør",)), ("eat_out", date(2027, 1, 1))],
        ),
        (
            "læg 2 kg kartofler og 6 æg på lager og mælk på listen og godkend menuen",
            [("stock_add", ("2 kg kartofler", "6 æg")), ("add", ("mælk",)), ("approve", None)],
        ),
        (
            "vi har brugt mælk, smør og 200 g ost og start et køkkenur på 12 minutter til pasta",
            [("used", ("mælk", "smør", "200 g ost")), ("timer", "pasta")],
        ),
        (
            "Hvad skal vi have i morgen, og hvad mangler vi at købe?",
            [("dish", date(2026, 12, 28)), ("list", None)],
        ),
        ("Kokken, kan du sætte 1,5 liter mælk på listen", [("add", ("1,5 liter mælk",))]),
        ("Byt retten på torsdag til noget med fisk", [("swap", "noget med fisk")]),
        ("Lav nok til i morgen og find noget hurtigt", [("double", None), ("easy", None)]),
        ("Vi har travlt på mandag, find noget hurtigt", [("easy", date(2026, 12, 28))]),
        ("Emil og Simone spiser ikke med", [("away", ("emil", "simone"))]),
        ("har vi noget mælk hjemme", [("have", ("mælk",))]),
        ("vi kan ikke lide svampe eller aubergine", [("avoid", ("svampe", "aubergine"))]),
        ("undgå koriander og oliven", [("avoid", ("koriander", "oliven"))]),
        ("spring retten over i dag", [("skip", SUNDAY)]),
        ("lav en ny menu til næste uge", [("generate", "next_week")]),
    ],
)
def test_several_things_in_one_sentence(text, expected):
    assert said(text) == expected


def test_guests_timers_freezer_and_two_days():
    guests, swap = parse("Vi får to voksne og et barn på lørdag og byt mandag og tirsdag", SUNDAY)[
        0
    ]
    assert (guests.adults, guests.children, guests.day) == (2, 1, date(2027, 1, 2))
    assert (swap.day, swap.other) == (date(2026, 12, 28), date(2026, 12, 29))
    frozen, timer = parse("læg oksekød i fryseren og sæt et ur på en halv time", SUNDAY)[0]
    assert frozen.frozen and timer.minutes == 30


def test_what_is_not_for_the_chef_is_told():
    found, unknown = parse("tænd lyset i stuen og sæt mælk på listen", SUNDAY)
    assert [c.kind for c in found] == ["add"] and unknown == ["tænd lyset i stuen"]


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Hvad koster ugens menu?", "da"),
        ("hvad kommer maden til at koste i denne uge", "da"),
        ("hvor meget koster indkøbslisten", "da"),
        ("hvad vil det koste", ""),
        ("How much does this week's menu cost?", "en"),
        ("what will the shopping list cost", "en"),
    ],
)
def test_what_the_menu_costs(text, lang):
    if lang:
        assert said(text, lang) == [("menu_cost", None)]
    else:
        assert not [c for c in parse(text, SUNDAY)[0] if c.kind == "menu_cost"]


def test_english():
    assert said("put milk and coffee on the list and we are eating out on friday", "en") == [
        ("add", ("milk", "coffee")),
        ("eat_out", date(2027, 1, 1)),
    ]
    assert said("what's for dinner tomorrow", "en") == [("dish", date(2026, 12, 28))]


@pytest.mark.parametrize(
    ("name", "wanted"),
    [
        *(("mælken", "mælk"), ("smørret", "smør"), ("osten", "ost"), ("æggene", "æg")),
        *(("gulerødderne", "gulerødder"), ("kartoflerne", "kartofler"), ("brødet", "brød")),
    ],
)
def test_the_name_as_it_is_in_the_pantry(name, wanted):
    assert wanted in name_forms(name)


def test_the_ai_can_only_choose_known_commands():
    text = prompt("gør noget", SUNDAY)
    assert "søndag den 2026-12-27" in text and all(k in text for k in KINDS)
    answer = (
        '{"commands": [{"kind": "add", "items": ["mælk"]}, {"kind": "delete_all"}, '
        '{"kind": "guests"}, {"kind": "eat_out", "day": "2027-01-01"}, "x"]}'
    )
    assert [(c.kind, c.day) for c in read_answer(answer)] == [
        ("add", None),
        ("eat_out", date(2027, 1, 1)),
    ]
    assert read_answer("ved ikke") == []


def test_long_nonsense_is_fast():
    parse("og " * 400 + "mælk, " * 200, SUNDAY)
    assert set(SENTENCES) == {"da", "en"}
