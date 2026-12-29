"""Opskrifter delt som tekst: det, der sendes, skal kunne læses ind igen."""

from engine.cookbook import RecipeInfo
from engine.recipes import make_recipe
from engine.webrecipe import read_shared, share_text


def test_a_shared_recipe_reads_back_the_same():
    from engine.webrecipe import read_lines

    items, sections, _ = read_lines(
        ["Bund:", "200 g mel", "2 æg", "Creme:", "2½ dl fløde", "1 knsp salt"]
    )
    recipe = make_recipe(
        "Hindbærsnitte", 45, items, ["Bag bunden.", "Pisk fløden."], "Som hos bageren.", 12
    )
    info = RecipeInfo(makes="stykker", source="https://eksempel.dk/kage", sections=sections)
    for language in ("da", "en"):
        draft = read_shared(share_text(recipe, info, language))
        assert (draft.name, draft.minutes, draft.servings) == ("Hindbærsnitte", 45, 12)
        assert draft.makes == "stykker"
        assert draft.ingredients == items
        assert draft.sections == sections
        assert draft.steps == list(recipe.steps)
        assert draft.source == info.source
        assert draft.description == "Som hos bageren."
        assert not draft.unread


def test_people_and_no_steps():
    draft = read_shared("Suppe\n30 min · 4 personer\n\nIngredienser:\n- 1 kg gulerødder\n")
    assert (draft.name, draft.servings, draft.makes, draft.steps) == ("Suppe", 4, "", [])


def test_other_text_is_left_to_the_ai():
    assert read_shared("Husk at købe mælk") is None
    assert read_shared("Ingredienser\n1 æg") is None
    assert read_shared("Kage\nIngredienser\n") is None
    assert read_shared("") is None
