from datetime import date, timedelta

import pytest

from engine.history import History, RepeatRules, dish_tokens, same_dish
from engine.models import Verdict

TODAY = date(2026, 12, 20)


def test_same_dish_ignores_word_order_and_filler():
    assert same_dish("Spaghetti bolognese", "Bolognese med spaghetti")
    assert same_dish("Frikadeller med kartofler", "frikadeller med kartofler!")
    assert not same_dish("Spaghetti bolognese", "Spaghetti carbonara")
    assert not same_dish("Kylling i karry", "Kylling i fad")
    assert dish_tokens("Mad og drikke") == {"mad", "drikke"}


def test_unknown_dish_is_free():
    assert not History().check("Lasagne", TODAY, RepeatRules()).blocked


def test_normal_dish_blocked_for_repeat_weeks():
    history = History()
    history.record_served("Lasagne", TODAY - timedelta(weeks=1))
    rules = RepeatRules(repeat_weeks=3)
    info = history.check("Lasagne", TODAY, rules)
    assert info.blocked
    assert info.until == TODAY + timedelta(weeks=2)
    assert not history.check("Lasagne", TODAY + timedelta(weeks=2), rules).blocked


def test_fine_rating_is_like_unrated():
    history = History()
    history.record_served("Lasagne", TODAY)
    history.rate("Lasagne", Verdict.FINE, TODAY)
    rules = RepeatRules(repeat_weeks=4)
    assert history.check("Lasagne", TODAY + timedelta(weeks=3), rules).blocked
    assert not history.check("Lasagne", TODAY + timedelta(weeks=4), rules).blocked


def test_hit_comes_back_sooner():
    history = History()
    history.record_served("Tacos", TODAY)
    history.rate("Tacos", Verdict.HIT, TODAY)
    rules = RepeatRules(repeat_weeks=4)  # hit: halvdelen = 2 uger
    assert history.check("Tacos", TODAY + timedelta(weeks=1), rules).blocked
    assert not history.check("Tacos", TODAY + timedelta(weeks=2), rules).blocked
    assert history.liked_dishes() == ["Tacos"]


def test_explicit_hit_weeks():
    rules = RepeatRules(repeat_weeks=4, hit_repeat_weeks=1)
    assert rules.hit_weeks == 1


def test_disliked_by_everyone_blocks_long():
    history = History()
    history.record_served("Fiskefrikadeller", TODAY)
    history.rate("Fiskefrikadeller", Verdict.DISLIKE, TODAY)
    rules = RepeatRules(repeat_weeks=2, dislike_block_weeks=12)
    assert history.check("Fiskefrikadeller", TODAY + timedelta(weeks=11), rules).blocked
    assert not history.check("Fiskefrikadeller", TODAY + timedelta(weeks=12), rules).blocked


def test_disliked_by_some_blocks_half_as_long():
    history = History()
    history.record_served("Linsesuppe", TODAY)
    history.rate("Linsesuppe", Verdict.DISLIKE, TODAY, disliked_by=("p3",))
    rules = RepeatRules(dislike_block_weeks=12)
    info = history.check("Linsesuppe", TODAY + timedelta(weeks=5), rules)
    assert info.blocked
    assert info.reason == "Nogle kan ikke lide den"
    assert not history.check("Linsesuppe", TODAY + timedelta(weeks=6), rules).blocked


def test_never_again_when_nobody_likes_it():
    history = History()
    history.record_served("Leverpostej", TODAY - timedelta(weeks=200))
    history.rate("Leverpostej", Verdict.DISLIKE, TODAY - timedelta(weeks=200))
    rules = RepeatRules(dislike_block_weeks=None)
    assert history.check("Leverpostej", TODAY, rules).blocked
    assert history.check("Leverpostej", TODAY, rules).until is None


def test_never_again_with_partial_dislike_is_not_forever():
    history = History()
    history.record_served("Leverpostej", TODAY - timedelta(weeks=40))
    history.rate("Leverpostej", Verdict.DISLIKE, TODAY, disliked_by=("p2",))
    rules = RepeatRules(dislike_block_weeks=None)
    assert not history.check("Leverpostej", TODAY, rules).blocked


def test_new_rating_replaces_old():
    history = History()
    history.record_served("Gullasch", TODAY)
    history.rate("Gullasch", Verdict.DISLIKE, TODAY)
    history.rate("Gullasch", Verdict.HIT, TODAY)
    assert history.latest_for("Gullasch").verdict is Verdict.HIT
    assert history.latest_for("Gullasch").disliked_by == ()


def test_only_dislike_can_name_people():
    history = History()
    with pytest.raises(ValueError):
        history.rate("Gullasch", Verdict.HIT, TODAY, disliked_by=("p1",))


def test_rate_unknown_dish_adds_entry():
    history = History()
    entry = history.rate("Boller i karry", Verdict.FINE, TODAY)
    assert entry.served_on == TODAY
    assert len(history.entries) == 1


def test_rating_applies_to_latest_serving():
    history = History()
    history.record_served("Lasagne", TODAY - timedelta(weeks=10))
    history.record_served("Lasagne", TODAY - timedelta(days=1))
    history.rate("Lasagne", Verdict.HIT, TODAY)
    old, new = sorted(history.entries, key=lambda e: e.served_on)
    assert old.verdict is None
    assert new.verdict is Verdict.HIT


def test_record_served_is_idempotent_per_day():
    history = History()
    history.record_served("Lasagne", TODAY)
    history.record_served("lasagne", TODAY)
    assert len(history.entries) == 1


def test_dislikes_of_person():
    history = History()
    history.record_served("Linsesuppe", TODAY)
    history.rate("Linsesuppe", Verdict.DISLIKE, TODAY, disliked_by=("p3",))
    history.record_served("Fiskefrikadeller", TODAY)
    history.rate("Fiskefrikadeller", Verdict.DISLIKE, TODAY)
    household = {"p1", "p2", "p3"}
    assert history.dislikes_of("p3", household) == ["Linsesuppe", "Fiskefrikadeller"]
    assert history.dislikes_of("p1", household) == ["Fiskefrikadeller"]


def test_remove_person_cleans_ratings():
    history = History()
    history.record_served("Linsesuppe", TODAY)
    history.rate("Linsesuppe", Verdict.DISLIKE, TODAY, disliked_by=("p3", "p4"))
    history.record_served("Spinatsuppe", TODAY)
    history.rate("Spinatsuppe", Verdict.DISLIKE, TODAY, disliked_by=("p3",))
    history.remove_person("p3")
    assert history.latest_for("Linsesuppe").disliked_by == ("p4",)
    # Ingen tilbage: bedømmelsen giver ikke længere mening, retten regnes som uvurderet.
    assert history.latest_for("Spinatsuppe").verdict is None


def test_forget_and_prune():
    history = History()
    history.record_served("Lasagne", TODAY - timedelta(days=900))
    history.record_served("Tacos", TODAY - timedelta(days=10))
    history.record_served("Leverpostej", TODAY - timedelta(days=900))
    history.rate("Leverpostej", Verdict.DISLIKE, TODAY)
    history.prune(TODAY)
    assert {e.dish for e in history.entries} == {"Tacos", "Leverpostej"}
    assert history.forget("tacos") == 1


def test_roundtrip_storage():
    history = History()
    history.record_served("Lasagne", TODAY)
    history.rate("Lasagne", Verdict.DISLIKE, TODAY, disliked_by=("p1",))
    restored = History.from_list(history.to_list())
    assert restored.entries == history.entries


def test_blocked_dishes_lists_each_once():
    history = History()
    history.record_served("Lasagne", TODAY - timedelta(days=30))
    history.record_served("Lasagne", TODAY - timedelta(days=2))
    history.record_served("Tacos", TODAY - timedelta(days=1))
    blocked = history.blocked_dishes(TODAY, RepeatRules(repeat_weeks=3))
    assert sorted(name for name, _ in blocked) == ["Lasagne", "Tacos"]


def test_rules_validate():
    with pytest.raises(ValueError):
        RepeatRules(repeat_weeks=-1)
    with pytest.raises(ValueError):
        RepeatRules(partial_dislike_factor=0)
