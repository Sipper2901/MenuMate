"""0.11.0: historik over tidligere menuer."""

from datetime import date, timedelta

from engine.archive import DEFAULT_KEEP_DAYS, Archive, ArchivedDinner, valid_keep_days

TODAY = date(2026, 12, 21)


def dinner(day: date, dish: str = "Suppe", **extra) -> ArchivedDinner:
    return ArchivedDinner(day=day, dish=dish, **extra)


def test_archive_records_updates_and_finds_days():
    archive = Archive()
    archive.record(dinner(TODAY, "Suppe"))
    archive.record(dinner(TODAY, "Lasagne", status="cooked"))  # samme dag: opdateres
    archive.record(dinner(TODAY - timedelta(days=3), "Tacos"))
    assert archive.get(TODAY).dish == "Lasagne"
    assert [d.dish for d in archive.between(TODAY - timedelta(days=7), TODAY)] == [
        "Tacos",
        "Lasagne",
    ]
    assert archive.first_day == TODAY - timedelta(days=3)
    assert archive.record_all([None, dinner(TODAY + timedelta(days=1))]) == 1


def test_archive_prunes_by_the_chosen_period():
    archive = Archive()
    for back in (10, 100, 200, 400, 800):
        archive.record(dinner(TODAY - timedelta(days=back), f"Ret {back}"))
    archive.prune(TODAY, 365)
    assert sorted(d.dish for d in archive.days.values()) == ["Ret 10", "Ret 100", "Ret 200"]
    archive.prune(TODAY, 90)
    assert [d.dish for d in archive.days.values()] == ["Ret 10"]


def test_archive_round_trip_and_bad_data():
    archive = Archive()
    archive.record(
        dinner(
            TODAY,
            "Laks",
            minutes=25,
            description="Ovnbagt",
            ingredients=["600 g laks"],
            steps=["Bag"],
            status="cooked",
            leftovers_from=None,
            portions=2.8,
            estimated_cost=80.5,
            meal_cost=75.0,
        )
    )
    again = Archive.from_list(archive.to_list())
    assert again.to_list() == archive.to_list()
    broken = Archive.from_list(
        [
            {"day": "nej", "dish": "x"},
            {"day": "2026-12-01", "dish": ""},
            {"day": "2026-12-02", "dish": "Ok", "minutes": "x", "status": "?", "meal_cost": "NaN"},
            "rod",
        ]
    )
    item = broken.get(date(2026, 12, 2))
    assert list(broken.days) == ["2026-12-02"]
    assert item.minutes == 0 and item.status == "planned" and item.meal_cost is None
    assert Archive.from_list(None).days == {}


def test_from_attributes_reads_the_status():
    attrs = {"date": "2026-12-20", "dish": "Pasta", "cooked": True, "skipped": False}
    assert ArchivedDinner.from_attributes(attrs).status == "cooked"
    attrs = {"date": "2026-12-20", "dish": "Pasta", "cooked": False, "skipped": True}
    assert ArchivedDinner.from_attributes(attrs).status == "skipped"


def test_valid_keep_days():
    assert valid_keep_days("365") == 365
    assert valid_keep_days(182) == 182
    assert valid_keep_days(1000) == DEFAULT_KEEP_DAYS
    assert valid_keep_days(None) == DEFAULT_KEEP_DAYS
