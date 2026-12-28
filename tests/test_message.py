"""En kopieret besked bliver til én vare pr. linje."""

from __future__ import annotations

import pytest

from custom_components.menumate.engine.message import MAX_ITEMS, split_message


@pytest.mark.parametrize(
    ("text", "items"),
    [
        ("mælk\r\n2 æg\n\nbrød", ["mælk", "2 æg", "brød"]),
        ("Hej skat, kan du købe mælk, 10 æg og brød med hjem?", ["mælk", "10 æg", "brød"]),
        ("Hej, husk mælk og æg. Tak!", ["mælk", "æg"]),
        ("Mælk. Smør. Ost", ["Mælk", "Smør", "Ost"]),
        ("- mælk 1,5 l\n* 2 kg kartofler\n1. ost\n[ ] løg\n☑️ gær",
            ["mælk 1,5 l", "2 kg kartofler", "ost", "løg", "gær"]),
        ("• mælk • ost • 2 x fløde", ["mælk", "ost", "2 x fløde"]),
        ("[28.12.2026 14.03] Mor: mælk\n28/12/2026, 14:03 - Far: ost", ["mælk", "ost"]),
        ("smør, saltet\næg, 10 stk", ["smør, saltet", "æg, 10 stk"]),
        ("tomater (hakkede, 2 dåser), løg", ["tomater (hakkede, 2 dåser)", "løg"]),
        ("1 l mælk 3,5%, 500 g hakket oksekød 8-12%",
            ["1 l mælk 3,5%", "500 g hakket oksekød 8-12%"]),
        ("Can you get milk, eggs and bread please", ["milk", "eggs", "bread"]),
        ("Juice\nhttps://example.com/a\n😀\nKnus Mor", ["Juice"]),
        # Én vare bliver ikke skilt ad
        ("salt og peber", ["salt og peber"]),
        ("rugbrød med kerner og frø", ["rugbrød med kerner og frø"]),
        ("Dr. Oetker pizza", ["Dr. Oetker pizza"]),
        ("smør (rema)", ["smør (rema)"]),
        ("Tak", ["Tak"]),
        ("   \n ", []),
    ],
)  # fmt: skip
def test_en_vare_pr_linje(text: str, items: list[str]) -> None:
    assert [item for _, item in split_message(text)] == items


def test_overskriften_foelger_med() -> None:
    found = split_message("Netto:\nost\nmælk\nLidl: skinke, løg")
    assert found == [("Netto", "ost"), ("Netto", "mælk"), ("Lidl", "skinke"), ("Lidl", "løg")]


def test_en_lang_besked_har_en_graense() -> None:
    assert len(split_message("\n".join(f"vare {n}" for n in range(500)))) == MAX_ITEMS
    split_message("(" * 5000 + ", " * 5000)  # må ikke gå i stå


def test_hjerter_og_smileys_er_ikke_varer():
    text = "Hej skat 😘\n🥛 mælk\nbananer 🍌, æbler 🍎\n✅ ost\nTak ❤️\nKnus 😘❤️"
    assert [i for _, i in split_message(text)] == ["mælk", "bananer", "æbler", "ost"]
    assert split_message("❤️") == [("", "❤️")]
