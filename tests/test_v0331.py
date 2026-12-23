"""0.33.1: tiden måles forfra, hver gang kokken går i gang."""

from __future__ import annotations

from custom_components.menumate.engine.pace import Tracker


def _answer(t: Tracker, start: float, seconds: float, dishes: int = 5) -> None:
    t.event("ask", {"asked": dishes, "have": 0}, start)
    t.event("got", {"have": dishes, "new": dishes}, start + seconds)


def test_faster_hardware_counts_from_the_first_answer() -> None:
    t = Tracker(pace=100)
    t.reset()
    t.event("plan", {"total": 15}, 0)
    t.event("ask", {"asked": 5, "have": 0}, 0)
    assert t.view(0)["expected"] == 500  # et gæt fra sidste gang
    t.event("got", {"have": 5, "new": 5}, 50)
    assert t.pace == 10  # ikke blandet med det gamle
    _answer(t, 60, 100)
    assert t.pace == 15  # i samme omgang tæller begge svar
    t.reset()
    _answer(t, 0, 25)
    assert t.pace == 5


def test_a_new_model_drops_the_old_pace() -> None:
    t = Tracker(pace=100)
    t.use("ai_task.ollama|gemma")  # gemt før 0.33.1, hvor modellen ikke stod der
    assert t.pace == 100
    t.use("ai_task.ollama|gemma")
    assert t.pace == 100
    t.use("ai_task.ollama|qwen")
    assert t.pace is None
