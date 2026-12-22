"""0.26.0: hvor langt er kokken?"""

from __future__ import annotations

from custom_components.menumate.engine.pace import END, START, Tracker


def test_the_bar_learns_the_pace_and_never_goes_back() -> None:
    t = Tracker()
    t.event("plan", {"total": 12}, 0)
    assert t.view(0)["start"] == 0 and t.view(0)["left"] is None
    t.event("target", {"count": 6, "pool": 12}, 1)
    t.event("ask", {"asked": 6, "have": 0}, 10)
    first = t.view(10)
    assert first["start"] == START and first["expected"] is None and first["left"] is None
    # 6 retter på 120 sekunder: 20 sekunder pr. ret, også når en af dem blev sorteret fra
    t.event("got", {"have": 5, "new": 5, "rejected": 1}, 130)
    assert t.pace == 20
    t.event("ask", {"asked": 6, "have": 5}, 131)
    second = t.view(131)
    assert second["start"] > first["start"] and second["end"] > second["start"]
    assert second["expected"] == 120 and second["left"] >= 120
    assert t.view(161)["since"] == 30
    seen = second["start"]
    for step, values, at in (
        ("got", {"have": 11, "new": 6}, 251),
        ("prices", {}, 252),
        ("ask", {"asked": 1, "have": 11}, 260),
        ("got", {"have": 12, "new": 1}, 280),
        ("prices", {}, 281),
        ("list", {}, 282),
    ):
        t.event(step, values, at)
        now = t.view(at)
        assert now["start"] >= seen and now["end"] <= 99
        seen = now["start"]
    assert seen == END


def test_groups_count_together() -> None:
    """Faste dage, hver uge og resten laves hver for sig, men tælles i ét tal."""
    t = Tracker(pace=10)
    t.event("plan", {"total": 6}, 0)
    t.event("target", {"count": 1, "pool": 2}, 0)
    t.event("got", {"have": 2, "new": 2}, 5)
    t.event("target", {"count": 2, "pool": 4}, 6)
    assert (t.done, t.view(6)["total"]) == (2, 6)
    t.event("ask", {"asked": 4, "have": 0}, 7)
    t.event("prices", {}, 8)  # priser midt i arbejdet er ikke slutningen
    assert t.phase == "ai"
    t.reset()
    assert t.percent == 0 and t.pace is not None


def test_other_work_has_no_percent() -> None:
    t = Tracker()
    t.event("review", {"items": 3}, 0)
    assert t.view(1) is None
    t.reset()
    t.event("adjust", {"dish": "Lasagne"}, 0)
    assert t.view(0)["total"] == 1
