"""Kokken: navnet og de små tekster, der står, mens menuen laves.

Teksterne følger det, MenuMate faktisk laver: først butikker og tilbud, så AI'en, der finder på
retter. Navnet kan ændres i indstillingerne, fx til "Bent". Så står der "Bent bladrer i
tilbudsaviserne".
"""

from __future__ import annotations

import random

MAX_NAME = 30

DEFAULT_NAME = {"da": "Kokken", "en": "The chef"}

PHRASES: dict[str, dict[str, tuple[str, ...]]] = {
    "da": {
        "market": (
            "{chef} bladrer i tilbudsaviserne",
            "{chef} tjekker, hvad der er på tilbud",
            "{chef} finder butikkerne frem",
            "{chef} jagter de billigste varer",
            "{chef} sammenligner priser med lup",
            "{chef} klipper rabatkuponer ud",
            "{chef} snuser rundt i grøntafdelingen",
            "{chef} spørger slagteren om dagens tilbud",
            "{chef} tæller kroner og øre",
            "{chef} har fundet en kurv og leder videre",
            "{chef} kigger efter gule prisskilte",
            "{chef} tjekker datoerne på mælken",
            "{chef} prøver at huske, hvor smørret står",
            "{chef} slår et smut forbi frostdisken",
            "{chef} vejer en melon i hånden",
            "{chef} kører en tur med indkøbsvognen",
            "{chef} undgår vognen med det skæve hjul",
            "{chef} læser varedeklarationer",
            "{chef} finder ud af, om 3 for 2 kan betale sig",
            "{chef} snakker med kassedamen om vejret",
            "{chef} leder efter de gode tilbud bagerst i hylden",
            "{chef} sammenligner kilopriser",
            "{chef} lugter til de friske krydderurter",
            "{chef} finder ud af, hvilken butik der er billigst i dag",
            "{chef} studerer ugens tilbudsavis med kaffe i hånden",
            "{chef} tæller pantflasker",
            "{chef} undrer sig over prisen på avocado",
            "{chef} lægger mærke til, at agurker er billige",
            "{chef} kigger efter nedsatte varer",
            "{chef} tjekker, om der er tilbud på kaffe (vigtigt)",
        ),
        "ai": (
            "{chef} smager på saucen",
            "{chef} rører i gryderne",
            "{chef} hakker løg og tænker",
            "{chef} bladrer i kogebøgerne",
            "{chef} varmer panden op",
            "{chef} prøver en ny idé af",
            "{chef} smager til med salt og peber",
            "{chef} skriver opskrifterne ned",
            "{chef} leder efter grydeskeen",
            "{chef} har mel på næsen",
            "{chef} nynner, mens vandet koger",
            "{chef} tørrer øjnene efter løgene",
            "{chef} slår et æg ud med én hånd",
            "{chef} river ost og spiser lidt af den",
            "{chef} tænker sig om ved køleskabet",
            "{chef} tager et kig i ovnen",
            "{chef} vender pandekagen i luften",
            "{chef} snupper en smagsprøve",
            "{chef} pynter med persille",
            "{chef} finder det gode skærebræt",
            "{chef} sliber kniven",
            "{chef} kaster spaghetti på væggen for at se, om den er færdig",
            "{chef} diskuterer med sig selv om hvidløg (svaret er mere)",
            "{chef} slår op i bedstemors opskrifter",
            "{chef} prøver at åbne et syltetøjsglas",
            "{chef} rydder op undervejs (næsten)",
            "{chef} smager på det igen. Bare for en sikkerheds skyld",
            "{chef} tænker på, hvad børnene vil spise",
            "{chef} lader dejen hvile, og sig selv lidt med",
            "{chef} brainstormer med krydderihylden",
            "{chef} pisker flødeskum i hånden",
            "{chef} jonglerer med tre kartofler",
            "{chef} tager forklædet på",
            "{chef} skruer op for musikken i køkkenet",
            "{chef} tæller hvidløgsfed (og tager to mere)",
            "{chef} bager brød i tankerne",
            "{chef} giver suppen et kram",
            "{chef} prøver at få kartoflerne til at blive møre af ren viljestyrke",
            "{chef} lader løgene blive gyldne",
            "{chef} rister krydderierne, så det dufter",
            "{chef} smager på sovsen med lillefingeren",
            "{chef} leder efter låget til den store gryde",
            "{chef} fjerner en kartoffel, der trillede ud",
            "{chef} lægger opskrifterne i den rigtige rækkefølge",
            "{chef} tænker over, hvad der passer til tirsdag",
            "{chef} lytter til, om vandet koger",
            "{chef} måler mel med øjemål",
            "{chef} skruer ned for blusset",
            "{chef} vender grøntsagerne på panden",
            "{chef} snupper en gulerod til sig selv",
            "{chef} holder øje med ovnuret",
            "{chef} bager boller i tankerne",
            "{chef} leder efter den sidste dåse tomater",
            "{chef} slår ugens retter op i kogebogen",
            "{chef} smager, om der mangler syre",
            "{chef} river citronskal",
            "{chef} nipper krydderurter",
            "{chef} tæller, hvor mange der skal spise",
            "{chef} dækker bord i tankerne",
            "{chef} prøver at huske mormors hemmelige ingrediens",
            "{chef} folder dumplings (det tager tid)",
            "{chef} koger ris og lader være med at røre",
            "{chef} leder efter skeen og finder den i munden",
            "{chef} beder pastaen om at blive al dente",
            "{chef} får en god idé i brusebadet",
            "{chef} smager på det en tredje gang. Videnskab",
            "{chef} danser lidt, mens ovnen varmer op",
            '{chef} siger "ja, chef!" til sig selv',
        ),
        "shop": (
            "{chef} skriver indkøbssedlen",
            "{chef} regner på priserne",
            "{chef} tæller kartofler",
            "{chef} sorterer varerne efter butik",
            "{chef} tjekker, hvad der er i køleskabet",
            "{chef} skriver med sin pæneste håndskrift",
            "{chef} husker at skrive mælk på listen",
            "{chef} lægger regnestykket sammen to gange",
            "{chef} finder en blyant, der virker",
            "{chef} stryger det, I allerede har",
            "{chef} lægger tilbuddene ved siden af hinanden",
            "{chef} tjekker lageret en ekstra gang",
            "{chef} runder priserne pænt af",
            "{chef} sætter varerne i den rækkefølge, de står i butikken",
            "{chef} finder ud af, hvor meget mælk der skal til",
        ),
    },
    "en": {
        "market": (
            "{chef} is browsing the weekly offers",
            "{chef} is checking what is on offer",
            "{chef} is finding the stores",
            "{chef} is hunting for bargains",
            "{chef} is comparing prices with a magnifying glass",
            "{chef} is clipping coupons",
            "{chef} is sniffing around the produce aisle",
            "{chef} is asking the butcher about today's deals",
            "{chef} is counting every penny",
            "{chef} has grabbed a basket and keeps looking",
            "{chef} is looking for yellow price tags",
            "{chef} is checking the dates on the milk",
            "{chef} is trying to remember where the butter is",
            "{chef} is taking a detour past the freezers",
            "{chef} is weighing a melon by hand",
            "{chef} is taking the shopping cart for a spin",
            "{chef} is avoiding the cart with the wobbly wheel",
            "{chef} is reading the labels",
            "{chef} is working out if 3 for 2 is worth it",
            "{chef} is chatting with the cashier about the weather",
            "{chef} is looking for deals at the back of the shelf",
            "{chef} is comparing prices per kilo",
            "{chef} is smelling the fresh herbs",
            "{chef} is working out which store is cheapest today",
            "{chef} is studying this week's flyer over coffee",
            "{chef} is counting bottle deposits",
            "{chef} is wondering about the price of avocados",
            "{chef} has noticed that cucumbers are cheap",
            "{chef} is looking for reduced items",
            "{chef} is checking if coffee is on offer (important)",
        ),
        "ai": (
            "{chef} is tasting the sauce",
            "{chef} is stirring the pots",
            "{chef} is chopping onions and thinking",
            "{chef} is leafing through cookbooks",
            "{chef} is heating the pan",
            "{chef} is trying out a new idea",
            "{chef} is seasoning to taste",
            "{chef} is writing down the recipes",
            "{chef} is looking for the wooden spoon",
            "{chef} has flour on their nose",
            "{chef} is humming while the water boils",
            "{chef} is wiping away onion tears",
            "{chef} is cracking an egg with one hand",
            "{chef} is grating cheese and eating some of it",
            "{chef} is thinking hard in front of the fridge",
            "{chef} is peeking into the oven",
            "{chef} is flipping a pancake in the air",
            "{chef} is sneaking a taste",
            "{chef} is garnishing with parsley",
            "{chef} is finding the good cutting board",
            "{chef} is sharpening the knife",
            "{chef} is throwing spaghetti at the wall to see if it's done",
            "{chef} is debating garlic with themselves (the answer is more)",
            "{chef} is checking grandma's recipes",
            "{chef} is trying to open a jar of jam",
            "{chef} is tidying up along the way (almost)",
            "{chef} is tasting it again. Just to be sure",
            "{chef} is wondering what the kids will eat",
            "{chef} is letting the dough rest, and themselves a bit too",
            "{chef} is brainstorming with the spice rack",
            "{chef} is whipping cream by hand",
            "{chef} is juggling three potatoes",
            "{chef} is putting on the apron",
            "{chef} is turning up the kitchen music",
            "{chef} is counting garlic cloves (and adding two more)",
            "{chef} is baking bread in their head",
            "{chef} is giving the soup a hug",
            "{chef} is softening the potatoes by sheer willpower",
            "{chef} is letting the onions turn golden",
            "{chef} is toasting the spices until they smell great",
            "{chef} is tasting the sauce with a little finger",
            "{chef} is looking for the lid to the big pot",
            "{chef} is rescuing a potato that rolled away",
            "{chef} is putting the recipes in the right order",
            "{chef} is thinking about what suits Tuesday",
            "{chef} is listening for the water to boil",
            "{chef} is measuring flour by eye",
            "{chef} is turning down the heat",
            "{chef} is tossing the vegetables in the pan",
            "{chef} is sneaking a carrot",
            "{chef} is keeping an eye on the oven timer",
            "{chef} is baking buns in their head",
            "{chef} is looking for the last tin of tomatoes",
            "{chef} is looking up this week's dishes in the cookbook",
            "{chef} is checking if it needs more acidity",
            "{chef} is zesting a lemon",
            "{chef} is picking herbs",
            "{chef} is counting how many will be eating",
            "{chef} is setting the table in their head",
            "{chef} is trying to remember grandma's secret ingredient",
            "{chef} is folding dumplings (it takes a while)",
            "{chef} is cooking rice and not stirring it",
            "{chef} lost the spoon and found it in their mouth",
            "{chef} is asking the pasta to be al dente",
            "{chef} had a great idea in the shower",
            "{chef} is tasting it a third time. Science",
            "{chef} is dancing a little while the oven heats up",
            '{chef} is saying "yes, chef!" to themselves',
        ),
        "shop": (
            "{chef} is writing the shopping list",
            "{chef} is doing the sums",
            "{chef} is counting potatoes",
            "{chef} is sorting the items by store",
            "{chef} is checking what's in the fridge",
            "{chef} is writing in their neatest handwriting",
            "{chef} is remembering to put milk on the list",
            "{chef} is adding it all up twice",
            "{chef} is finding a pen that works",
            "{chef} is crossing out what you already have",
            "{chef} is lining up the offers side by side",
            "{chef} is checking the pantry one more time",
            "{chef} is rounding the prices nicely",
            "{chef} is putting items in the order they are in the store",
            "{chef} is working out how much milk is needed",
        ),
    },
}

# Hvor tit kokkens sjove tekst skifter, mens der arbejdes. Den nyttige del bliver stående.
ROTATE_SECONDS = 6


class PhraseBag:
    """Giver kokkens tekster. Første runde vises de alle i tilfældig rækkefølge uden gentagelser.
    Derefter vælges de tilfældigt, men aldrig en af de seneste, så det ikke føles som en løkke,
    når menuen tager lang tid."""

    RECENT = 8  # så mange af de seneste vises ikke igen lige med det samme

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()
        self._left: dict[tuple[str, str], list[str]] = {}
        self._seen_all: set[tuple[str, str]] = set()
        self._recent: list[str] = []

    def next(self, phase: str, chef: str, language: str) -> str:
        options = PHRASES.get(language, PHRASES["en"]).get(phase) or ("{chef}",)
        key = (language, phase)
        if key not in self._seen_all:
            left = self._left.get(key)
            if left is None:
                left = list(options)
                self._rng.shuffle(left)
                self._left[key] = left
            text = left.pop()
            if not left:
                self._seen_all.add(key)
                del self._left[key]
        else:
            keep = min(self.RECENT, len(options) - 1)
            recent = set(self._recent[-keep:]) if keep > 0 else set()
            text = self._rng.choice([o for o in options if o not in recent] or list(options))
        self._recent = [*self._recent[-(self.RECENT * 2) :], text]
        return text.format(chef=chef)


def chef_name(name: str | None, language: str) -> str:
    """Det navn, kokken har: det, man har valgt, ellers "Kokken"."""
    clean = " ".join(str(name or "").split())[:MAX_NAME]
    return clean or DEFAULT_NAME.get(language, DEFAULT_NAME["en"])


def phrase(phase: str, chef: str, language: str, n: int | None = None) -> str:
    """En tekst til det, kokken laver nu. ``n`` vælger den n'te (ellers en tilfældig)."""
    options = PHRASES.get(language, PHRASES["en"]).get(phase) or ("{chef}",)
    text = options[(n - 1) % len(options)] if n else random.choice(options)
    return text.format(chef=chef)
