"""Passer rettens navn med ingredienserne?

Små lokale modeller kan kalde en ret «Oksekødsgryde med pasta og tomater» og så glemme pastaen
i ingredienslisten. Så mangler varen på indkøbslisten. Her tjekkes de vigtigste ting, et navn
kan love (pasta, ris, kartofler, kød, fisk, tomater …): står de i navnet, skal mindst én
ingrediens svare til dem. Ellers afvises retten, og AI'en bliver bedt om en anden.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

# Hver gruppe: (ord i rettens navn, ord der tæller i ingredienserne).
# Ordene i navnet skal stå i starten af et ord ("oksekødgryde", men ikke "pariserbøf" for "ris").
# Ingrediensordene må stå hvor som helst i varenavnet ("hakkede tomater", "basmatiris").
_PASTA_ING = (
    "pasta",
    "spaghetti",
    "penne",
    "fusilli",
    "farfalle",
    "tagliatelle",
    "pappardelle",
    "linguine",
    "makaroni",
    "macaroni",
    "rigatoni",
    "lasagne",
    "tortellini",
    "ravioli",
    "gnocchi",
    "orzo",
    "conchiglie",
    "fettuccine",
    "cannelloni",
    "bucatini",
    "vermicelli",
    "mafalda",
)
_GROUPS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (
        (
            "pasta",
            "spaghetti",
            "penne",
            "fusilli",
            "tagliatelle",
            "lasagne",
            "makaroni",
            "macaroni",
            "linguine",
            "rigatoni",
            "tortellini",
            "ravioli",
            "gnocchi",
        ),
        _PASTA_ING,
    ),
    (("nudl", "noodle", "ramen", "udon"), ("nudl", "noodle", "ramen", "udon", "soba")),
    (("ris", "rice", "risotto"), ("ris", "rice", "arborio", "basmati", "jasmin", "jasmine")),
    (("kartof", "potato"), ("kartof", "potato")),
    (("kylling", "chicken"), ("kylling", "chicken")),
    (
        ("oksekød", "okse", "beef"),
        (
            "okse",
            "beef",
            "hakket kød",
            "kalv",
            "culotte",
            "bøf",
            "entrecote",
            "steak",
            "tyksteg",
            "ribeye",
            "roastbeef",
            "mørbrad",
            "højreb",
        ),
    ),
    (
        ("svinekød", "svin", "flæsk", "pork"),
        (
            "svin",
            "flæsk",
            "pork",
            "nakke",
            "kotelet",
            "mørbrad",
            "ribben",
            "kamsteg",
            "skinke",
            "bacon",
            "schnitzel",
            "gris",
            "medister",
        ),
    ),
    (("laks", "salmon"), ("laks", "salmon")),
    (("torsk", "cod"), ("torsk", "cod")),
    (("rejer", "shrimp", "prawn"), ("reje", "shrimp", "prawn")),
    (("tomat", "tomato"), ("tomat", "tomato", "passata", "flåede", "peeled")),
    (("bønne", "bean"), ("bønne", "bean")),
    (("linse", "lentil"), ("linse", "lentil")),
    (("kikært", "chickpea"), ("kikært", "chickpea")),
)

# Ord, der ligner, men ikke lover varen ("tomatsauce" lover tomater, men "risengrød" er ris).
_NOT_A_PROMISE = ("rispapir", "rice paper")


# "ristede tomater" og "rist" lover ikke ris
_NOT_AFTER = {"ris": r"(?!t)"}


# Ord, der kun lige har varens bogstaver i sig: der er ikke ris i "friske tomater" eller
# "grisekød", og kyllingebouillon er ikke kylling.
_RICE = re.compile(r"(?<![a-zæøå])ris(?!t)|(?<![gk])ris(?![a-zæøå])")
_NOT_THE_ITEM = re.compile(
    r"[a-zæøå]*(?:bouillon|fond|krydderi|kartoffelmel|rispapir)[a-zæøå]*"
    r"|(?:karry|curry|tomat|miso|chili|tamarind|oliven|sesam)\s?pasta"
)


def _holds(word: str, name: str) -> bool:
    return _RICE.search(name) is not None if word == "ris" else word in name


def _word_start(word: str, title: str) -> bool:
    pattern = rf"(?<![a-zæøå]){re.escape(word)}{_NOT_AFTER.get(word, '')}"
    return re.search(pattern, title) is not None


def missing_from_title(title: str, ingredient_names: Iterable[str]) -> list[str]:
    """Ord fra navnet, som ingen ingrediens svarer til (tom liste = alt i orden)."""
    text = title.lower()
    for skip in _NOT_A_PROMISE:
        text = text.replace(skip, " ")
    text = _NOT_THE_ITEM.sub(" ", text)
    names = [_NOT_THE_ITEM.sub(" ", n.lower()) for n in ingredient_names if n]
    missing: list[str] = []
    for title_words, ingredient_words in _GROUPS:
        hit = next((w for w in title_words if _word_start(w, text)), None)
        if hit is None:
            continue
        if not any(_holds(word, name) for name in names for word in ingredient_words):
            missing.append(hit)
    return missing


_STEP_WORD = re.compile(r"[a-zæøå]+")
# Ord, der godt kan stå i et trin uden at være en vare for sig: "server med salat ved siden af"
# er en vare, men "salatskål" er ikke.
_STEP_SKIP = frozenset({"salatskål", "pastavand", "kartoffelskræller", "pandekagepande"})


def missing_from_steps(steps: Iterable[str], ingredients: Iterable[str]) -> list[str]:
    """Varer, fremgangsmåden bruger, som ikke står i ingredienserne (fx "tilsæt broccoli").

    Kun almindelige varer fra pristabellen tæller, ikke krydderier, salt eller vand, så en
    advarsel betyder, at der nok mangler noget på indkøbslisten."""
    from .pricebook import REFERENCE_PRICES  # undgå ring-import
    from .rema import _same

    vocabulary = sorted(
        (k for k in REFERENCE_PRICES if " " not in k and len(k) >= 4), key=len, reverse=True
    )
    have = [w for text in ingredients for w in _STEP_WORD.findall(str(text).casefold())]
    joined = " ".join(str(t).casefold() for t in ingredients)

    def present(word: str) -> bool:
        # Fanger bøjninger: "kartoffel" i trinet er "kartofler" i ingredienserne.
        if word in joined or any(_same(word, w) for w in have):
            return True
        return any(len(w) >= 4 and (w.startswith(word) or word.startswith(w)) for w in have)

    found: list[str] = []
    for step in steps:
        # "Smør rugbrødet med leverpostej": først i en sætning er smør noget, man gør.
        text = re.sub(r"(?:^|[.!?:]\s+)smør\s", " ", str(step).casefold().strip())
        for token in _STEP_WORD.findall(text):
            if token in _STEP_SKIP or len(token) < 4:
                continue
            word = next((v for v in vocabulary if token.startswith(v)), None)
            if word is None or word in found or present(word):
                continue
            found.append(word)
    return found[:4]


# Er mængden ikke nævnt, gættes den efter afdelingen, til opskriftens grundportioner (4).
_USUAL: dict[str, tuple[float, str]] = {
    "produce": (400, "g"),
    "meat_fish": (500, "g"),
    "dairy": (200, "ml"),
}
_USUAL_OTHER = (200, "g")


def missing_amount(item: str, steps: Iterable[str]) -> tuple[float, str, bool]:
    """Mængden af en vare, der kun står i trinene: (antal, enhed, gættet)."""
    from .aisles import classify

    number = re.compile(
        r"(\d+(?:[.,]\d+)?)\s*(kg|g|gram|ml|dl|l|spsk|tsk|stk)?\.?\s+(?!min|time|sek|grad|hour)(?:[^\W\d]+\s+)?"
        + re.escape(item.casefold())
    )
    for step in steps:
        hit = number.search(str(step).casefold())
        if hit:
            amount = float(hit.group(1).replace(",", "."))
            if amount > 0:
                unit = {"gram": "g", None: "stk"}.get(hit.group(2), hit.group(2))
                return amount, str(unit), False
    amount, unit = _USUAL.get(classify(item), _USUAL_OTHER)
    return amount, unit, True
