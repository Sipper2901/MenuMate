"""Svar, som de ser ud fra forskellige AI'er: Ollama, OpenAI, Claude, Gemini og OpenRouter."""

import json

import pytest

from engine.ai_output import parse_dishes, whole_dishes

from .fakes import dish_json

DISHES = {"dishes": [dish_json("Pasta med tomat"), dish_json("Kyllingegryde"), dish_json("Suppe")]}
RAW = json.dumps(DISHES, ensure_ascii=False)


@pytest.mark.parametrize(
    "answer",
    [
        RAW,
        f"```json\n{json.dumps(DISHES, indent=2)}\n```",
        f"Her er tre retter til jer:\n\n```json\n{RAW}\n```\n\nSig til, hvis [noget] er galt.",
        f"<think>Lad mig se {{hm}} [1]</think>{RAW}",
        json.dumps(DISHES["dishes"]),
        RAW.replace("]}", ",]}"),
        "\ufeff" + RAW,
    ],
    ids=["rå", "kodeblok", "med snak", "tænker", "kun liste", "ekstra komma", "bom"],
)  # fmt: skip
def test_every_way_of_answering(answer):
    names = [d.name for d in parse_dishes(answer, max_minutes=60).dishes]
    assert names == ["Pasta med tomat", "Kyllingegryde", "Suppe"]


@pytest.mark.parametrize("keep", [0.75, 0.9, 0.97])
def test_answer_cut_off_by_the_token_limit(keep):
    """OpenAI og Claude stopper ved deres grænse. De hele retter bruges, den halve ikke."""
    cut = RAW[: int(len(RAW) * keep)]
    names = [d.name for d in parse_dishes(cut, max_minutes=60).dishes]
    assert names == ["Pasta med tomat", "Kyllingegryde"]


def test_nothing_whole():
    assert whole_dishes(RAW[:60]) == [] and whole_dishes("") == []
    assert not parse_dishes(RAW[:60], max_minutes=60).dishes
