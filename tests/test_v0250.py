"""0.25.0: det, I siger om retterne, gør den næste menu bedre."""

from __future__ import annotations

from datetime import date, timedelta

from engine.feedback import clean_tags, prompt_lines, recent, state
from engine.history import History, RepeatRules, Verdict
from engine.planner import PlanRequest, build_prompt

TODAY = date(2026, 12, 22)


def _history(*rows) -> History:
    history = History()
    for back, dish, tags, comment in rows:
        day = TODAY - timedelta(days=back)
        history.record_served(dish, day)
        history.give_feedback(dish, tags, comment, day, served_on=day)
    return history


def test_opposites_and_unknown_words():
    assert clean_tags(["bland", "too_strong", "vrøvl"]) == ("too_strong",)
    assert clean_tags(["easy", "too_long", "too_hard"]) == ("too_long", "too_hard")


def test_the_chef_hears_short_and_clear_lines():
    history = _history(
        (3, "Lasagne", ("too_long",), "mere sovs"),
        (5, "Kogt torsk", ("bland",), ""),
        (300, "Gammel gryde", ("bland",), "for længst"),
    )
    lines = prompt_lines(history, TODAY)
    text = "\n".join(lines)
    assert len(lines) == 4 and "Tog for lang tid: Lasagne" in text
    assert "Manglede smag: Kogt torsk." in text and "Lasagne: «mere sovs»" in text
    assert "Gammel" not in text
    assert prompt_lines(History(), TODAY) == ()
    prompt = build_prompt(PlanRequest(feedback=lines), 3, avoid=[], already=[])
    assert text in prompt


def test_only_the_newest_opinion_counts():
    history = _history((40, "Tacos", ("too_expensive",), "dyr"), (2, "Tacos", ("easy",), ""))
    assert [(e.dish, e.tags) for e in recent(history, TODAY)] == [("Tacos", ("easy",))]
    history.give_feedback("Tacos", (), "", TODAY)
    assert state(history, TODAY) == []


def test_many_dishes_are_kept_short():
    names = ("Lasagne", "Tacos", "Boller i karry", "Torskefad", "Omelet", "Tomatsuppe", "Risotto")
    history = _history(*((i, name, ("bland",), f"k{i}") for i, name in enumerate(names)))
    (_, bland, comments) = prompt_lines(history, TODAY)
    assert "Lasagne, Tacos, Boller i karry, Torskefad." in bland  # de nyeste
    assert comments.count("«") == 5


def test_feedback_is_not_a_rating_and_is_saved():
    history = _history((1, "Lasagne", ("too_long",), "mere sovs"))
    history.rate("Lasagne", Verdict.HIT, TODAY)
    again = History.from_list(history.to_list())
    entry = again.feedback_for("Lasagne")
    assert entry.tags == ("too_long",) and entry.comment == "mere sovs"
    assert entry.verdict is Verdict.HIT
    assert again.check("Lasagne", TODAY, RepeatRules()).disliked is False
