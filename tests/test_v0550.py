"""0.55: Kokken bruger det, der er i sæson."""

from __future__ import annotations

from datetime import date

import pytest

from custom_components.menumate.engine.planner import PlanRequest, build_prompt
from custom_components.menumate.engine.season import SEASON, in_season
from custom_components.menumate.engine.service import PlanSettings


def test_hver_maaned_har_noget() -> None:
    for month in range(1, 13):
        da, en = in_season(month), in_season(month, "en")
        assert 5 <= len(da) == len(set(da)) == len(set(en)) <= 20
    assert all(1 <= m <= 12 for row in SEASON for m in row[2:])


def test_saeson_hen_over_nytaar() -> None:
    assert "grønkål" in in_season(12) and "grønkål" in in_season(1)
    assert "grønkål" not in in_season(7) and "jordbær" not in in_season(1)
    assert {"jordbær", "nye kartofler"} <= set(in_season(6))
    assert in_season(6)[0] in ("asparges", "nye kartofler", "jordbær", "friske ærter")


@pytest.mark.parametrize("words", ["jordbær", "Jordbær", "strawberries"])
def test_intet_man_ikke_vil_have(words: str) -> None:
    for language in ("da", "en"):
        assert len(in_season(6, language, [words])) == len(in_season(6, language)) - 1


def test_intet_man_ikke_taaler() -> None:
    assert "knoldselleri" in in_season(1) and "bladselleri" in in_season(9)
    assert not [n for m in range(1, 13) for n in in_season(m, "da", (), ["celery"]) if "sel" in n]
    assert "celery" not in in_season(9, "en", (), ["celery"])
    assert "jordbær" not in in_season(6, "da", (), ["jordbær"])


@pytest.mark.parametrize(("language", "words"), [("da", "I sæson i Danmark"), ("en", "In season")])
def test_kokken_faar_det_at_vide(language: str, words: str) -> None:
    settings = PlanSettings(language=language, avoid=("kantareller",))
    season = settings.season(date(2026, 8, 1))
    assert season and not {"kantareller"} & set(season)
    text = build_prompt(PlanRequest(language=language, season=season), 3, avoid=[], already=[])
    assert words in text and season[0] in text
    text = build_prompt(PlanRequest(language=language), 3, avoid=[], already=[])
    assert words not in text
    assert PlanSettings(in_season=False).season(date(2026, 8, 1)) == ()
