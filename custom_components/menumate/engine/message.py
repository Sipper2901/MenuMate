"""Del en kopieret besked op i varer, én pr. linje. Kender ikke Home Assistant."""

from __future__ import annotations

import re

MAX_ITEMS = 100

# "[28.12.2026 14.03] Mor: mælk" og "28/12/2026, 14:03 - Mor: mælk"
_STAMP = re.compile(
    r"^(?:\[[^\]\n]*\d{1,2}[.:]\d{2}[^\]\n]*\]|\d{1,2}[./-]\d{1,2}[./-]\d{2,4},? \d{1,2}[.:]\d{2}"
    r"(?:[.:]\d{2})?(?: [AP]M)? -)\s*(?:[^:\n]{1,40}:(?:\s+|$))?",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^(?:\[[ xX✓]?\]|[-–—*•●▪◦‣·>☐☑✅✔]\ufe0f?|\d{1,2}(?:[.)](?=\s)|\)))\s*")
_INLINE = re.compile(r"\s*[•●▪◦‣☐☑✅✔]\ufe0f?\s*|\s+\+\s+")
# Punktum deler kun mellem hele ord, så "Dr. Oetker" og "St. Agur" bliver samlet
_SENTENCE = re.compile(
    r"(?<=[^\W\d_]{2})(?<!\b(?:Dr|St|Mr|ca|ps|pk))(?<!\bstk)[.!?]+\s+(?=[A-ZÆØÅ0-9])",
)
_LINK = re.compile(r"https?://\S+", re.IGNORECASE)
_HELLO = re.compile(
    r"^(?:hej(?:sa)?|hey|hi|hello|godmorgen|goddag|kære|dear)\b[^,:.!?\n]{0,25}(?:[,:.!?]+\s*|$)",
    re.IGNORECASE,
)
_BYE = re.compile(
    r"^(?:(?:mange |tusind )?tak(?: skal du have| for hjælpen| skat)?|på forhånd tak|thanks?"
    r"(?: you)?|(?:de bedste |med venlig |kærlig |mange )?hilsen\b.*|(?:kh|mvh|vh|knus|kram|xx?)\b"
    r".{0,20}"
    r"|vi ses|see you|ok|okay)$",
    re.IGNORECASE,
)
_ASK = re.compile(
    r"^(?:(?:og |and )?(?:(?:kan|vil|gider|kunne) (?:du|i)|husk(?: også)?(?: lige)?(?: at)?"
    r"|vi mangler"
    r"|jeg mangler|mangler|vi skal (?:have|bruge|købe)|køb|"
    r"(?:can|could|will|would) you|remember(?: to)?|we need|i need|we're out of|please|buy)"
    r"\b[\s:]*)"
    r"(?:(?:ikke |lige |også |please |venligst )*(?:tage|købe|hente|handle|få|buy|get|grab"
    r"|pick up)\b\s*)?"
    r"(?:(?:lige|også|noget|nogle|some)\s+)*(?:(?:med hjem|ind)[\s:]+)?",
    re.IGNORECASE,
)
_TAIL = re.compile(
    r"\s+(?:med hjem|på vejen(?: hjem)?|on (?:the|your) way(?: home)?|please|tak)$", re.IGNORECASE
)
_AND = re.compile(r"\s+(?:og|samt|and|&)\s+", re.IGNORECASE)
_WITH = re.compile(r"\b(?:med|uden|with|without)\b", re.IGNORECASE)
# "smør, saltet" og "æg, 10 stk" er én vare
_MORE = re.compile(
    r"^(?:(?:ca\.? )?[\d½¼¾][\d.,\s½¼¾/-]*(?:%|x|g|gram|kg|l|liter|dl|cl|ml|stk\.?|pcs|pk"
    r"|ps|pakker?|poser?"
    r"|dåser?|bakker?|flasker?|bundt(?:er)?)?"
    r"|(?:u?saltet|økologiske?|øko|laktosefri|glutenfri|sukkerfri|frosne|frossen|friske?|ferske?"
    r"|store|små|hakkede?|skrællede?|modne?|unsalted|salted|organic|fresh|frozen|ripe|large|small))$",
    re.IGNORECASE,
)
_LETTER = re.compile(r"[^\W\d_]")
# Hjerter, smileys og madbilleder i enderne. Afkrydsningstegn er taget før
_EMOJI = r"[\u2190-\u2bff\ufe0f\u200d\U0001f000-\U0001faff]+"
_FACES = re.compile(rf"^{_EMOJI}\s*|\s*{_EMOJI}$")


def _commas(text: str) -> list[str]:
    """Del ved komma og semikolon, men ikke i "1,5 l" og ikke inde i en parentes."""
    parts, depth, start = [], 0, 0
    for n, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == ";" or char == ",":
            number = text[n - 1 : n].isdigit() and text[n + 1 : n + 2].isdigit()
            if (depth and ")" in text[n:]) or (char == "," and number):
                continue
            parts.append(text[start:n])
            start = n + 1
    return [p.strip() for p in [*parts, text[start:]] if p.strip()]


def _items(line: str) -> list[str]:
    """Varerne på én linje."""
    asked = False
    if match := _HELLO.match(line):
        line = line[match.end() :]
    found: list[str] = []
    for sentence in _SENTENCE.split(line):
        sentence = sentence.strip()
        if (match := _ASK.match(sentence)) and match.end() < len(sentence):
            sentence, asked = sentence[match.end() :], True
        sentence = _TAIL.sub("", sentence.strip(" .!?"))
        for block in _INLINE.split(sentence):
            parts = _commas(block)
            # "mælk, æg og brød" er tre varer, men "salt og peber" alene bliver stående
            if parts and (len(parts) > 1 or asked) and not _WITH.search(parts[-1]):
                parts[-1:] = _AND.split(parts[-1])
            for n, part in enumerate(parts):
                part = re.sub(r"^(?:og|samt|and)\s+", "", part, flags=re.IGNORECASE) if n else part
                part = _FACES.sub("", part.strip(" .!?:")).strip(" .!?:")
                if n and found and _MORE.match(part):
                    found[-1] = f"{found[-1]}, {part}"
                elif _LETTER.search(part) and not _BYE.match(part):
                    found.append(part)
    return found


def split_message(text: str) -> list[tuple[str, str]]:
    """Varerne i en besked som (overskrift, vare). Hilsner, punkttegn og tidspunkter ryger ud.

    Overskriften er linjen over, fx "Netto:", så varen kan komme i den rigtige butik."""
    found: list[tuple[str, str]] = []
    heading = ""
    lines = [" ".join(line.split()) for line in str(text).splitlines()]
    lines = [line for line in lines if line]
    for line in lines:
        line = _LINK.sub("", _STAMP.sub("", line)).strip()
        line = _BULLET.sub("", line).strip(" *_~")
        line = _FACES.sub("", line).strip() or line
        if len(lines) > 1 and line.endswith(":"):
            heading = line[:-1].strip()
            continue
        if len(lines) > 1 and _BYE.match(line.strip(" .!,")):
            continue
        # "Netto: mælk, æg"
        head, colon, rest = line.partition(": ")
        if colon and len(head) <= 25 and "," not in head and _LETTER.search(rest):
            found += [(head.strip(), item) for item in _items(rest)]
            continue
        found += [(heading, item) for item in _items(line)]
    if not found and len(lines) == 1:  # én linje bliver aldrig smidt væk
        found = [("", lines[0])]
    return list(dict.fromkeys(found))[:MAX_ITEMS]
