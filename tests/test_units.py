from datetime import date

import pytest

from engine.models import Offer
from engine.units import is_usable_on, local_date, parse_package, price_offer


@pytest.mark.parametrize(
    ("text", "amount", "unit", "is_range"),
    [
        ("400 g / pk. Pr. kg 74,88", 0.4, "kg", False),
        ("400 g\n62.50 pr. kg", 0.4, "kg", False),
        ("14-18 % fedt. 800 g / pk. Pr. kg 91,19", 0.8, "kg", False),
        ("600-1000 g. 4-7% fedt. Pr. kg max. 81,67", 0.6, "kg", True),
        ("1,65-3 kg. Pr. kg max. 53.94", 1.65, "kg", True),
        ("Danske\n2 kg\n3.50 pr. kg", 2.0, "kg", False),
        ("1,5 kg. Danmark. Pr. kg 10.-", 1.5, "kg", False),
        ("Flere varianter\n1l\nDansk produceret", 1.0, "l", False),
        ("75 cl", 0.75, "l", False),
        ("6 x 33 cl", 1.98, "l", False),
        ("4 stk. à 125 g", 0.5, "kg", False),
        ("30 stk", 30.0, "stk", False),
        ("1.000 g", 1.0, "kg", False),
        ("Pr. 1/2 kg\nPr. kg 69,90", 0.5, "kg", False),
        ("Pr. ½ kg", 0.5, "kg", False),
    ],
)
def test_parse_package(text, amount, unit, is_range):
    quantity = parse_package(text)
    assert quantity is not None
    assert quantity.unit == unit
    assert quantity.amount == pytest.approx(amount)
    assert quantity.is_range is is_range


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Pr. kg 74,88",
        "Pr. 100 g 12,00",
        "Maks. 3 pk. pr. kunde.",
        "8 skiver",
        "Flere varianter",
        "Ved køb af flere end 2 stk. pr. dag",
        "Max 3 stk. pr. kunde",
    ],
)
def test_parse_package_none(text):
    assert parse_package(text) is None


def test_purchase_limit_is_not_a_package():
    # "flere end 2 stk. pr. dag" er en købsbegrænsning og må ikke gøre pakken til 2 stk.
    quantity = parse_package(
        "Flæskesteg. 1,2 kg. Ved køb af flere end 2 stk. pr. dag. Pr. kg 49,95"
    )
    assert quantity is not None
    assert (quantity.amount, quantity.unit) == (pytest.approx(1.2), "kg")


def test_comparison_unit_after_pr_is_ignored():
    # "pr. 100 g" er en sammenligningspris, ikke pakkens størrelse.
    quantity = parse_package("500 g. Pr. 100 g 8,50")
    assert quantity is not None
    assert quantity.amount == pytest.approx(0.5)


def test_local_date_converts_utc_to_danish_date():
    # 23:00 UTC om vinteren er midnat i Danmark, altså næste dag.
    assert local_date("2026-12-16T23:00:00+0000") == date(2026, 12, 17)
    assert local_date("2026-12-23T22:59:59+0000") == date(2026, 12, 23)
    # Sommertid: 22:00 UTC er midnat.
    assert local_date("2026-05-02T22:00:00+0000") == date(2026, 5, 3)
    assert local_date(None) is None
    assert local_date("ikke en dato") is None


def test_real_prices_match_source(real_offers):
    """Rigtige tilbud: egen beregning skal stemme med kildens kilopris."""
    checked = 0
    for offers in real_offers.values():
        for offer in offers:
            priced = price_offer(offer, use_app_price=False)
            if offer.price is None or offer.unit_price is None:
                continue
            assert priced.unit_price == pytest.approx(offer.unit_price, rel=0.02), offer.name
            assert not priced.suspicious, offer.name
            checked += 1
    assert checked >= 20


def test_range_uses_lowest_weight(real_offers):
    steg = next(o for o in real_offers["flæskesteg"] if o.id == "B6b1xGMb-fEZ2WrvZO9r3")
    priced = price_offer(steg)
    assert priced.package_amount == pytest.approx(1.5)
    assert priced.unit_price == pytest.approx(39.33, abs=0.01)
    assert any("varierende" in w for w in priced.warnings)


def test_half_kg_price(real_offers):
    steg = next(o for o in real_offers["flæskesteg"] if o.id == "tsjrd8YBn9GxRdQ__FWil")
    priced = price_offer(steg)
    assert priced.unit == "kg"
    assert priced.unit_price == pytest.approx(69.9)


def test_app_price_used_when_cheaper(real_offers):
    lidl = next(o for o in real_offers["flæskesteg"] if o.id == "ANM-Ob_qwYRSLK0fiQufT")
    with_app = price_offer(lidl, use_app_price=True)
    without = price_offer(lidl, use_app_price=False)
    assert with_app.uses_app_price
    assert with_app.unit_price == pytest.approx(9.9)
    assert not without.uses_app_price
    assert without.unit_price == pytest.approx(13.9)


def test_app_price_only_offer(real_offers):
    madvaerket = next(o for o in real_offers["hakket oksekød"] if o.id == "q6lJ89lwt5CMFu4y8_XV9")
    assert price_offer(madvaerket, use_app_price=True).unit_price == pytest.approx(72.5)
    assert not price_offer(madvaerket, use_app_price=False).rankable


def test_alternatives_warns_but_is_rankable(real_offers):
    rose = next(o for o in real_offers["kyllingebryst"] if o.id == "vqo_Jov52Y9p2IMeSvPea")
    priced = price_offer(rose)
    assert priced.rankable
    assert any("alternativer" in w for w in priced.warnings)


def test_source_unit_price_in_pieces_for_meat_is_suspicious(synthetic_offers):
    priced = price_offer(synthetic_offers["syn-svinebryst"], department="meat-and-fish")
    assert priced.suspicious
    assert not priced.rankable


def test_half_kg_in_text_beats_wrong_source_unit(synthetic_offers):
    priced = price_offer(synthetic_offers["syn-flaeske"], department="meat-and-fish")
    assert priced.unit == "kg"
    assert priced.unit_price == pytest.approx(17.9)
    assert priced.basis == "tekst"
    assert priced.warnings  # kildens enhed passer ikke


def test_eggs_use_text_not_broken_source(synthetic_offers):
    priced = price_offer(synthetic_offers["syn-aeg"])
    assert priced.unit == "stk"
    assert priced.unit_price == pytest.approx(0.054, abs=0.001)
    assert priced.package_amount == 30


def test_multi_offer_is_not_rankable(synthetic_offers):
    priced = price_offer(synthetic_offers["syn-frit"])
    assert priced.multi
    assert not priced.rankable


def test_offer_without_price(synthetic_offers):
    priced = price_offer(synthetic_offers["syn-uden-pris"])
    assert priced.price is None
    assert not priced.rankable


def _offer(valid_from, valid_until) -> Offer:
    return Offer(
        "x", "x", "", "b", "B", 1.0, None, None, None, valid_from, valid_until, "publication"
    )


def test_is_usable_on():
    day = date(2026, 12, 20)
    assert is_usable_on(_offer(date(2026, 12, 17), date(2026, 12, 23)), day)
    assert not is_usable_on(_offer(date(2026, 12, 10), date(2026, 12, 19)), day)
    assert is_usable_on(_offer(date(2026, 12, 22), date(2026, 12, 29)), day)  # starter om 2 dage
    assert not is_usable_on(_offer(date(2026, 12, 28), date(2027, 1, 3)), day)
    assert is_usable_on(_offer(None, None), day)
