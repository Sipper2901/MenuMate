import pytest

from engine.matcher import guess_department, name_matches


@pytest.mark.parametrize(
    ("ingredient", "product"),
    [
        ("kartofler", "Danske brune kartofler"),
        ("kartofler", "Kartoffel 2 kg"),
        ("løg", "Danske rødløg"),
        ("gulerødder", "Gulerod 1 kg"),
        ("gulerod", "Gulerødder"),
        ("mælk", "Coop Mælk"),
        ("hakket oksekød", "MADVÆRKET Hakket oksekød"),
        ("kyllingebryst", "Rose Kylling Brystfilet"),
        ("kyllingebryst", "Rose kyllingebrystfilet eller -hele lår"),
        ("flæskesteg", "Økologisk flæskesteg"),
        ("ris", "Basmati ris 1 kg"),
        ("ris", "Jasminris"),
        ("løg", "Hvidløg"),
        ("æg", "Skrabeæg 10 stk"),
        ("æg", "Økologiske æg"),
        ("ost", "Skiveost 45+"),
        ("rødkål", "Rødkål"),
    ],
)
def test_matches(ingredient, product):
    assert name_matches(ingredient, product)


@pytest.mark.parametrize(
    ("ingredient", "product"),
    [
        ("kartofler", "Kartoffelmos"),
        ("kyllingebryst", "Kyllingelår"),
        ("kyllingebryst", "Hel kylling"),
        ("hakket oksekød", "REMA 1000 Hakket dansk oksekød med grønt"),
        ("hakket oksekød", "Hakket okse- eller grise/kalvekød"),
        ("løg", "Hundefoder med okse"),
        ("æg", ""),
        # Korte ord må ikke findes inde i andre ord
        ("ris", "REMA 1000 Frilandsgris Ovnklar flæskesteg"),
        ("ris", "Risalamande"),
        ("løg", "Katalog"),
        ("ost", "Frost grøntsager"),
        ("æg", "Leg og fest"),
    ],
)
def test_does_not_match(ingredient, product):
    assert not name_matches(ingredient, product)


def test_exclusion_is_lifted_when_asked_for():
    assert name_matches("hakket oksekød med grønt", "REMA 1000 Hakket dansk oksekød med grønt")


def test_empty_ingredient_matches_nothing():
    assert not name_matches("", "Kartofler")
    assert not name_matches("og med", "Kartofler")


@pytest.mark.parametrize(
    ("ingredient", "department"),
    [
        ("kyllingebryst", "meat-and-fish"),
        ("hakket oksekød", "meat-and-fish"),
        ("laksfilet", "meat-and-fish"),
        ("kartofler", "fruits-and-vegetables"),
        ("rødløg", "fruits-and-vegetables"),
        ("hvidløg", "fruits-and-vegetables"),
        ("mælk", "dairy-and-cold"),
        ("cheddarost", "dairy-and-cold"),
        ("æg", "dairy-and-cold"),
        ("pasta", "colonial"),
        ("hakkede tomater", "colonial"),
        ("ris", "colonial"),
        ("mandel", None),
        ("paris", None),  # indeholder "ris", men er ikke ris
    ],
)
def test_guess_department(ingredient, department):
    assert guess_department(ingredient) == department
