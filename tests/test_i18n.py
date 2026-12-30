import re

import pytest

from engine.i18n import DEFAULT_LANGUAGE, LANGUAGES, MESSAGES, msg, valid_language

_FIELD = re.compile(r"\{(\w+)\}")


def test_both_languages_have_exactly_the_same_messages():
    da, en = set(MESSAGES["da"]), set(MESSAGES["en"])
    assert da - en == set(), "mangler på engelsk"
    assert en - da == set(), "mangler på dansk"


def test_messages_take_the_same_values_in_both_languages():
    for key, text in MESSAGES["da"].items():
        assert set(_FIELD.findall(text)) == set(_FIELD.findall(MESSAGES["en"][key])), key


def test_every_message_can_be_filled_in():
    for lang in LANGUAGES:
        for key, text in MESSAGES[lang].items():
            values = {name: "x" for name in _FIELD.findall(text)}
            assert msg(lang, key, **values)


def test_unknown_things_fall_back_gracefully():
    assert valid_language("en") == "en"
    assert valid_language("de") == DEFAULT_LANGUAGE
    assert valid_language(None) == DEFAULT_LANGUAGE
    assert msg("de", "busy") == msg("da", "busy")
    assert msg("en", "findes-ikke") == "findes-ikke"


def test_english_texts_are_in_english():
    # Et par stikprøver på, at den engelske version ikke er en kopi af den danske
    for key in ("busy", "no_persons", "prompt_role", "pantry_unused", "progress_ai"):
        assert MESSAGES["en"][key] != MESSAGES["da"][key]
    assert "The chef is cooking" in msg("en", "progress_market")
    assert "Kokken kokkerer" in msg("da", "progress_market")


@pytest.mark.parametrize("lang", ["da", "en"])
def test_the_prompt_always_asks_for_json_and_the_right_language(lang):
    text = MESSAGES[lang]["prompt_json"]
    assert "JSON" in text
    if lang == "en":
        assert "name_da" in text


@pytest.mark.parametrize("lang", LANGUAGES)
def test_one_of_something_is_written_in_the_singular(lang):
    ones = [k for k in MESSAGES[lang] if k.endswith("_one") and k[:-4] in MESSAGES[lang]]
    assert {"mate_away_one", "change_list_new_one", "receipt_unknown_lines_one"} <= set(ones)
    assert msg(lang, "change_list_new", n=1) == MESSAGES[lang]["change_list_new_one"]
    assert "2" in msg(lang, "change_list_new", n=2)
    # Uden et n er der ikke noget at tælle
    assert msg(lang, "voice_added", items="x") == MESSAGES[lang]["voice_added"].format(items="x")
