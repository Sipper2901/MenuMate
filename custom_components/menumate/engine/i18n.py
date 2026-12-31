"""Tekster, der vises til brugeren eller sendes til AI'en, på dansk og engelsk.

Hele MenuMate følger ét sprog, som man vælger i indstillingerne: noter, fejl, indkøbsliste og
selve beskeden til AI'en. Alt står samlet her, så de to sprog kan holdes ens.
"""

from __future__ import annotations

from typing import Any

LANGUAGES = ("da", "en")
DEFAULT_LANGUAGE = "da"


def valid_language(value: Any, fallback: str = DEFAULT_LANGUAGE) -> str:
    text = str(value or "").strip().lower()[:2]
    return text if text in LANGUAGES else fallback


MESSAGES: dict[str, dict[str, str]] = {
    "da": {
        # --- forløbet ---
        "no_persons": "Tilføj mindst én person i husstanden først",
        "dinners_min": "Antal aftensmåltider skal være mindst 1",
        "nobody_eats": "Ingen i husstanden regnes som spisende",
        "no_days": "Ingen af de valgte dage har en ret på menuen",
        "stores_failed": "Kunne ikke hente butikker, så menuen laves uden priser ({err})",
        "no_stores": "Ingen dagligvarebutikker inden for {radius} km, så menuen laves uden priser",
        "featured_failed": "Kunne ikke hente ugens billige varer ({err})",
        "offers_failed": "Kunne ikke hente tilbud til indkøbslisten ({err})",
        "rema_none": "REMA 1000's priser kunne ikke hentes, så varer uden tilbud er skønnet",
        "rema_old": "REMA 1000's priser kunne ikke hentes i dag. Priserne fra {date} er brugt",
        "rema_item": "REMA-pris: {name}",
        "salling_no_key": "Skriv din Salling-nøgle under Konfigurér → Tilbud og butikker først",
        "salling_key": (
            "Salling-nøglen har ikke adgang til {apis}, så priser i Netto, føtex og Bilka er "
            "skønnet. Tjek nøglen og dens «Scope»"
        ),
        "salling_down": "Salling svarede ikke, så nogle priser i Netto, føtex og Bilka er skønnet",
        "shelf_item": "{store}-pris: {name}",
        "waste_before": "før {price} kr.",
        "waste_stock": "{n} stk tilbage",
        "waste_ends": "til og med {date}",
        "waste_title": "Madspild til jeres liste",
        "prompt_waste": (
            "Disse varer er sat ned i dag på grund af kort dato: {items}. Brug gerne en eller to "
            "af dem i en ret, hvis de passer, men lav aldrig en ret, der kun virker med dem."
        ),
        "menu_failed": "Kunne ikke lave en menu: {detail}",
        "no_usable_dishes": "AI'en gav ingen brugbare retter",
        "few_dishes": "Kun {n} af {count} retter levede op til kravene efter {attempts} forsøg",
        "saving_picked": "Sparemodus: valgte de {n} billigste af {total} retter",
        "saving_cheaper": " (ca. {amount} kr. billigere end et gennemsnit)",
        "saving_no_prices": (
            "Sparemodus: der blev ikke fundet tilbud at sammenligne med, så de første "
            "{count} retter blev valgt"
        ),
        "fav_none": "Ingen af ugens tilbud fra {name} passede til menuen",
        "fav_one": (
            "Der er kun 1 vare fra {name} på listen, da der ikke var flere passende tilbud"
        ),
        "fav_few": (
            "Der er kun {count} varer fra {name} på listen, da der ikke var flere passende tilbud"
        ),
        # --- butikker ---
        "store_missing": "{name} har ingen butik inden for radius og blev sprunget over",
        "limit_raised": (
            "Du har valgt højst {limit} butikker, men {count} faste, så der handles i {count}"
        ),
        "stores_one": "Indkøb i 1 butik: {label}",
        "stores_many": "Indkøb i {count} butikker: {label}",
        "favorite_mark": "{name} (fast)",
        "favorites_line": "Faste butikker: {names}",
        # --- indkøbsliste ---
        "on_hand": "Har på lager",
        "covered_by_pantry": "Dækket af lageret",
        "pantry_other_unit": "Lager i anden enhed, kontrollér selv",
        "pantry_partial": "Har {amount} på lager",
        "pack_buy": "Køb {packs}: menuen bruger {need}, og {rest} kommer på lageret",
        "pack_rest": "{amount} tilovers kommer på lageret",
        "menu_uses": "menuen bruger {amount}",
        "no_offer": "Ingen tilbud fundet",
        "not_comparable": "Tilbud kan ikke sammenlignes",
        "needs_app": "Kræver butikkens app",
        "favorite_pick": "Valgt, fordi {store} er en fast butik",
        "not_organic": "Ikke et økologisk tilbud, vælg økologisk i butikken, hvis du kan",
        "no_organic": "Intet økologisk tilbud fundet, køb økologisk i butikken",
        "main_store_note": "Ikke på tilbud",
        "other_items": "Øvrige varer",
        "my_list": "Fra din liste",
        "shopping_generic": "Indkøb",
        # --- AI ---
        "prompt_role": "Du er en dansk madplanlægger. Svar altid på dansk.",
        "adult_one": "1 voksen",
        "adult_many": "{n} voksne",
        "child_one": "1 barn",
        "child_many": "{n} børn",
        "household_ages": "{family} i alderen {ages} år",
        "prompt_ask": "Foreslå {count} forskellige aftensmadsretter til en husstand med {family}.",
        "prompt_time": "Hver ret må højst tage {minutes} minutter fra start til servering.",
        "prompt_time_mixed": (
            "Tiden er forskellig fra dag til dag. Lav {parts} fra start til servering."
        ),
        "prompt_time_part": "{n} retter på højst {minutes} minutter",
        "prompt_time_part_one": "1 ret på højst {minutes} minutter",
        "too_slow_for_day": "{dish} tager {minutes} min, men {day} er sat til højst {limit} min",
        "prompt_style": "Retterne skal være almindelig dansk hverdagsmad{kids}, og må gerne "
        "variere i {variety}.",
        "prompt_kids": ", som børn også kan lide",
        "variety_veg": "grønt",
        "variety_all": "kød, fisk og grønt",
        "prompt_units": (
            "Skriv alle mængder til {servings} voksenportioner. "
            "Brug kun enhederne g, kg, ml, dl, l, stk, tsk, spsk, fed. "
            "Skriv kun selve varen som navn, uden butik og uden bemærkninger i parentes."
        ),
        "prompt_offers_saving": (
            "Det vigtigste er, at maden bliver billig. Disse varer er på tilbud denne uge. "
            "Byg retterne over dem, så mange af ingredienserne som muligt står på listen, "
            "og undgå dyre ingredienser, der ikke gør en forskel:"
        ),
        "prompt_offers": "Disse varer er billige denne uge. Brug gerne nogle af dem:",
        "prompt_regular": (
            "Disse varer er IKKE på tilbud, men har deres normale pris. Brug dem, når de er "
            "billige eller passer til retten:"
        ),
        "prompt_favorites": (
            "Husstanden handler altid i {stores}. Lav retterne, så hovedvarerne kan købes dér, "
            "og brug gerne mindst to af varerne fra listen ovenfor."
        ),
        "prompt_staples": (
            "Det her har vi altid i skabet, så det må frit bruges, men skriv det stadig i "
            "ingredienslisten: {items}."
        ),
        "prompt_example": (
            "Teksten og tallene i formatet er kun et eksempel. Skriv rettens egen tid i "
            "minutes: hele tiden fra start til servering, og højst {minutes}."
        ),
        "prompt_only_stores": (
            "Hele ugens indkøb skal kunne klares i disse butikker: {stores}. "
            "Brug kun tilbud derfra."
        ),
        "prompt_use_first": (
            "VIGTIGT: Det her har vi allerede hjemme, og det skal bruges først: {items}. "
            "Lav retterne ud fra så mange af dem som muligt, og lad dem gå forud for tilbuddene. "
            "Hvis en ting er angivet med en mængde, så brug højst så meget."
        ),
        "prompt_season": (
            "I sæson i Danmark lige nu: {items}. Brug gerne noget af det i nogle af retterne, hvor "
            "det passer. Det, vi har hjemme, og tilbuddene går forud."
        ),
        "prompt_freezer": (
            "I fryseren har vi: {items}. Det holder længe og haster ikke: brug det gerne i en "
            "eller to retter, hvis det passer, men lad det andet, vi har hjemme, gå forud."
        ),
        "prompt_recent": (
            "Disse retter har vi fået for nylig eller lige haft på menuen: {items}. Lav dem kun "
            "igen, eller noget der ligner dem, hvis de bruger noget af det, der skal bruges først."
        ),
        "prompt_kitchen": (
            "Vores køkken har: {items}. Retterne skal kunne laves med det og almindelige "
            "gryder, pander og redskaber. Brug ikke andre maskiner."
        ),
        "prompt_kitchen_special": (
            "Når det passer, så lav gerne en eller to af retterne, så de udnytter: {items}."
            " Skriv temperatur, tid og indstilling, der passer til netop den maskine. "
            "Kender du ikke modellen, så skriv det, der gælder for typen, og find ikke på "
            "funktioner."
        ),
        "prompt_must": (
            "VIGTIGT: Alle retterne skal være eller passe til: {text}. Det går forud for "
            "tilbuddene."
        ),
        "prompt_must_other": "Lav en anden udgave end disse: {items}.",
        "rej_theme": "er ikke {theme}",
        "rej_machine": "kræver {machine}, som ikke er i køkkenet",
        "theme_failed": ("Kokken fandt ikke en ret til «{theme}», så den dag er valgt frit: {err}"),
        "theme_few": (
            "Kokken fandt kun {n} af {count} retter til «{theme}». Resten er valgt frit."
        ),
        "next_theme_prompt": (
            "Ugens tema er: {theme}. De fleste af retterne skal passe til temaet, men de "
            "skal stadig være forskellige."
        ),
        "next_theme_note": "Tema for ugen: {theme}",
        "why_theme": "Fast dag: {theme}",
        "why_weekly": "Hver uge: {text}",
        "why_pantry": "Bruger fra lageret: {items}",
        "why_offer": "På tilbud: {items}",
        "why_own": "Jeres egen opskrift",
        "why_hit": "I har givet den et hit",
        "why_freezer": "Bruger fra fryseren: {items}",
        "why_quick": "Hurtig nok til dagen ({minutes} min)",
        "why_chef": "Kokkens eget valg",
        "weekly_missing": "{name} står ikke på listen over det, I vil have hver uge",
        "weekly_full": "Der kan højst stå {n} ting på listen",
        "kitchen_exists": "{name} står allerede i køkkenet",
        "kitchen_missing": "{name} står ikke i køkkenet",
        "rema_err_page": "REMA's loginside blev ikke fundet",
        "rema_err_answer": "REMA svarede ikke som ventet",
        "rema_err_redirect": "REMA sendte login et uventet sted hen",
        "rema_err_login": "REMA gav ikke et login tilbage",
        "rema_err_no_list": "kontoen har ingen indkøbsliste",
        "rema_err_list": "listen i appen kunne ikke læses",
        "rema_app_none": (
            "Der er ingen REMA-konto. Tilføj en under Konfigurér → Indkøbslisten i REMA-appen"
        ),
        "rema_app_which": "Vælg, hvilken REMA-konto listen skal over til: {names}",
        "rema_app_empty": "Der er ikke noget at sende: ingen åbne varer til REMA 1000 på listen",
        "rema_app_login": (
            "REMA 1000 afviste login for {name}. Ret e-mail eller adgangskode under Konfigurér"
        ),
        "rema_app_failed": "Listen kom ikke over i REMA-appen: {err}",
        "rema_app_partly": "Kun {n} af {count} varer kom over i REMA-appen: {err}",
        "step_adjust": "retter {dish}",
        "adjust_ask": (
            "Du skal rette en opskrift. BEHOLD retten «{dish}»: samme hovedingrediens, "
            "tilbehør, mængder og fremgangsmåde. Ændr KUN dette: {change}. Skal noget væk, "
            "så fjern det både i ingredienserne og i trinene, og ret navnet, hvis det "
            "nævner det. Erstat det kun med noget andet, hvis ændringen beder om det, eller"
            " retten ellers ikke virker."
        ),
        "adjust_recipe": (
            "Opskriften er til {servings} portioner, og den nye skal være til det samme "
            "antal: {recipe}"
        ),
        "adjust_again": "Dit forrige svar kunne ikke bruges: {problem}. Prøv igen.",
        "adjust_still": "der er stadig {item} i retten",
        "adjust_other": "det blev en helt anden ret",
        "adjust_failed": "Retten blev ikke rettet, og menuen er som før: {err}",
        "adjust_empty": "Skriv, hvad der skal ændres, fx «uden rødkål»",
        "adjust_leftovers": "Den dag er rester. Ret retten den dag, den laves",
        "adjust_done": ("Retten er lavet eller fra en dag, der er gået, så den kan ikke rettes"),
        "pending_store": "Venter på butik",
        "place_none": "Der er ingen egne varer at fordele",
        "own_elsewhere": "På tilbud i {store}: {price} kr.",
        "own_failed": (
            "Tilbuddene kunne ikke hentes lige nu, så der står kun skøn. Prøv igen lidt senere"
        ),
        "change_title": "MenuMate er opdateret",
        "change_new_menu": "Ny madplan:",
        "change_menu": "Madplanen er ændret:",
        "change_day_off": "Taget af madplanen: {days}",
        "change_list_new_one": "Indkøbslisten: 1 vare",
        "change_list_new": "Indkøbslisten: {n} varer",
        "change_added": "Ny på listen: {items}",
        "change_edited": "Ændret på listen: {items}",
        "change_removed": "Væk fra listen: {items}",
        "change_more": "og {n} mere",
        "tell_none": "Vælg mindst én mobil",
        "tell_unknown": "Home Assistant kender ikke {name}",
        "tell_failed": "Beskeden kom ikke frem til {name}",
        "store_others": "Til andre butikker: {stores}",
        "store_not_here": "Listen er lavet til {planned}, ikke {store}. Det mangler:",
        "store_budget": "Tilbage i budgettet: {amount} kr.",
        "store_person": "{name} findes ikke som person i Home Assistant",
        "store_no_shops": "Butikkerne kunne ikke hentes lige nu. Prøv igen lidt senere",
        "store_nothing": "Der mangler ikke noget på listen, så der er ikke noget at sende",
        "feedback_unknown": "{dish} har ikke været på menuen",
        "feedback_intro": (
            "Husstanden har sagt dette om tidligere retter. Lær af det, men lav ikke de "
            "samme retter igen:"
        ),
        "feedback_too_long": (
            "- Tog for lang tid: {dishes}. Vælg retter, der er hurtigere, og regn hele "
            "tiden med, også at skrælle, snitte og varme op."
        ),
        "feedback_too_hard": "- For besværlige: {dishes}. Brug færre trin og færre gryder.",
        "feedback_bland": (
            "- Manglede smag: {dishes}. Giv mere smag med krydderurter, syre, brunet kød "
            "eller løg og en god sovs."
        ),
        "feedback_too_strong": "- For stærke eller krydrede: {dishes}. Hold smagen mildere.",
        "feedback_too_expensive": "- For dyre: {dishes}. Vælg billigere råvarer.",
        "feedback_kids_liked": "- Børnene kunne lide: {dishes}. Lav gerne noget i samme stil.",
        "feedback_easy": "- Nemme at lave: {dishes}. Den slags må der gerne være flere af.",
        "feedback_comments": "- Kommentarer: {comments}.",
        "log_start": "Kokken går i gang",
        "log_end": "Færdig",
        "log_stopped": "Stoppet",
        "log_rejected": "Sorteret fra: {dish} ({why})",
        "missing_unknown": "{item} mangler ikke i den ret",
        "adjust_none": "Retten er ikke rettet, så der er ikke noget at fortryde",
        "why_adjusted": "Rettet af jer: {change}",
        "pantry_expires": "udløber {date}",
        "pantry_keep": "bruges ikke først",
        "pantry_unused": "Ikke brugt i menuen, men stadig på lageret: {items}.",
        "pantry_parse": (
            "Kunne ikke forstå '{text}'. Skriv fx '2 kg kartofler', '6 æg' eller 'mælk'."
        ),
        "prompt_liked": (
            "Disse retter var et hit: {items}. Lav gerne et par af retterne i samme stil (samme "
            "slags smag, køkken eller tilberedning), men ikke de samme retter og ikke bare små "
            "ændringer af dem. Resten af menuen skal være noget andet."
        ),
        "prompt_avoid": "Foreslå IKKE disse retter, eller noget der ligner dem: {items}.",
        "prompt_already": "Disse retter er allerede valgt, så foreslå noget andet: {items}.",
        "prompt_variety": (
            "Hver ret skal være tydeligt forskellig fra de andre: brug forskellige hovedproteiner "
            "og forskelligt tilbehør, og lav aldrig to udgaver af den samme ret."
        ),
        "prompt_title_match": (
            "Alt, hvad rettens navn nævner (fx pasta, ris, kartofler, kød, fisk, tomater), skal "
            "også stå i ingredienslisten med en mængde."
        ),
        "prompt_core_temp": (
            "Er der kød, fjerkræ eller fisk i retten, så skriv i trinnet, hvilken kernetemperatur "
            "det skal have, før det er færdigt (kylling og hakket kød 75 °C, laks 52 °C)."
        ),
        "rej_too_similar": "for lig {other}",
        "rej_same_protein": "der er allerede nok retter med {protein}",
        "price_each": "{price} kr. pr. stk",
        "price_per": "{price} kr./{unit}",
        "price_buy": "køb {n}",
        "prompt_wishes": "Ønsker: {text}",
        "prompt_organic_prefer": (
            "Køb helst økologiske varer. Skriv varenavnene uden ordet 'økologisk'."
        ),
        "prompt_organic_only": (
            "Alle varer skal kunne købes økologiske. Vælg retter med varer, der findes som "
            "økologiske i en dansk dagligvarebutik, og skriv varenavnene uden ordet 'økologisk'."
        ),
        "prompt_detailed": (
            "Skriv detaljerede opskrifter med 6-12 trin. Angiv i hvert trin præcis, hvad man "
            "gør: ovntemperatur i grader og ovnprogram (fx 200 °C varmluft eller over-/under"
            "varme), tid i minutter, blusstyrke på komfuret (fx middel varme, 6 af 9), størrelse "
            "på gryde, pande eller bradepande, og hvordan man ser, at det er færdigt (fx "
            "kernetemperatur eller farve). Husk at forvarme ovnen i et eget trin."
        ),
        "prompt_json": (
            "Svar KUN med gyldig JSON, uden forklaring og uden kodeblokke, i dette format:\n"
            '{{"dishes":[{{"name":"Retnavn","minutes":30,"description":"Én sætning",'
            '"ingredients":[{{"name":"hakket oksekød","amount":500,"unit":"g"}},'
            '{{"name":"olie","amount":1,"unit":"spsk"}}],'
            '"steps":["Første trin","Andet trin"]}}]}}'
        ),
        # --- AI-svar der ikke kunne bruges ---
        "ai_no_json": "Ingen læsbar JSON i svaret",
        "ai_no_list": "Svaret indeholder ingen liste med retter",
        "ai_no_dishes": "Svaret indeholder ingen retter",
        # --- kost ---
        "diet_low_fat": (
            "Retterne skal være fedtfattige: magert kød eller fisk, lidt olie, smør og "
            "fløde, og meget grønt."
        ),
        "diet_high_protein": (
            "Retterne skal have et højt proteinindhold: en solid del kød, fisk, æg, "
            "bælgfrugter eller mejeriprodukter."
        ),
        "diet_low_carb": (
            "Retterne skal være kulhydratfattige: lidt pasta, ris, kartofler og brød, "
            "og mere grønt og protein."
        ),
        "diet_vegetarian": "Alle retter skal være vegetariske: uden kød, fisk og skaldyr.",
        "diet_vegan": (
            "Alle retter skal være veganske: uden kød, fisk, skaldyr, æg, mejeriprodukter "
            "og honning."
        ),
        "diet_gluten_free": (
            "Alle retter skal være glutenfri: ingen hvede, rug, byg, havre, "
            "almindelig pasta, brød, rasp eller sojasauce. "
            "Skriv den fulde vare hver gang, fx «glutenfri pasta»."
        ),
        "diet_lactose_free": (
            "Alle retter skal være laktosefri: ingen almindelig mælk, fløde, ost, "
            "yoghurt eller smør, medmindre varen er laktosefri. "
            "Skriv den fulde vare hver gang, fx «laktosefri mælk»."
        ),
        "diet_no_pork": "Ingen retter må indeholde svinekød, bacon, skinke, flæsk eller medister.",
        "diet_kid_friendly": (
            "Retterne skal være børnevenlige: milde, genkendelige smage, ikke for "
            "mange rå løg eller stærke sager, og gerne ting man kan spise med fingrene eller "
            "dyppe i."
        ),
        "diet_one_pot": (
            "Retterne skal kunne laves i én gryde, pande eller bradepande, så der er lidt opvask."
        ),
        "diet_extra_veg": (
            "Retterne skal have ekstra meget grønt: mindst to slags grøntsager i hver ret."
        ),
        "spice_none": (
            "Maden må ikke være krydret: ingen chili, ingen stærke krydderier og ingen stærk karry."
        ),
        "spice_mild": (
            "Maden må gerne have lidt krydderi, men kun mild: tænk på en mild karry eller "
            "paprika, og næsten ingen chili."
        ),
        "spice_medium": (
            "Maden må gerne være middel krydret: tydelig smag af chili eller karry, men "
            "ikke brændende."
        ),
        "spice_hot": "Maden må gerne være stærk: brug rigeligt med chili og stærke krydderier.",
        "spice_very_hot": (
            "Maden må gerne være meget stærk: brug masser af chili og kraftige krydderier."
        ),
        "spice_kids": (
            "Der er børn med: brug chili og de stærke krydderier, så de kan tilsættes ved "
            "bordet, og lad selve retten være mild."
        ),
        "diet_not_vegetarian": "ikke vegetarisk ({word})",
        "diet_not_vegan": "ikke vegansk ({word})",
        "diet_has_pork": "indeholder svinekød ({word})",
        "diet_has_gluten": "ikke glutenfri ({word})",
        "diet_has_lactose": "ikke laktosefri ({word})",
        # --- manager og handlinger ---
        "progress_market": "Kokken kokkerer: finder butikker og tilbud",
        "progress_ai": "{text} (svar nr. {n})",
        "cancelled": "{chef} er stoppet. Den gamle menu er ikke ændret.",
        "step_stores": "finder butikker inden for {radius} km",
        "step_offers": "henter ugens tilbud fra {stores} butikker",
        "step_ask_first": "beder AI'en om {asked} retter",
        "step_ask": "beder AI'en om {asked} retter mere – har {have} af {want}",
        "step_got": "har {have} af {want} retter",
        "step_got_rejected": "har {have} af {want} retter ({rejected} sorteret fra)",
        "step_prices": "finder priser på {items} varer til {dishes} retter",
        "step_cheapest": "vælger de {n} billigste af {total} retter",
        "step_list": "skriver indkøbslisten",
        "step_home": "vælger de {n} af {total} retter, der bruger mest af det, I har",
        "step_ask_saving_first": "beder AI'en om {asked} forslag",
        "step_ask_saving": "beder AI'en om {asked} forslag mere – har {have} af {want}",
        "step_got_saving": "har {have} af {want} forslag",
        "step_saving_one": "sparemodus vælger det billigste til 1 ret",
        "step_saving_many": "sparemodus vælger de {count} billigste",
        "prompt_like_items": (
            "Vi kan godt lide disse ting, så brug dem gerne tit i ugens retter (ikke i dem alle): "
            "{items}."
        ),
        "prompt_always": ("Brug disse ting i alle retter, hvor de passer naturligt ind: {items}."),
        "prompt_seasoning_light": (
            "Krydringen skal være mild og enkel: salt, peber og lidt krydderurter. Det handler om "
            "smag, ikke om chili; hvor stærk maden må være, står for sig."
        ),
        "prompt_seasoning_rich": (
            "Krydr maden godt: brug rigeligt med krydderier, krydderurter, hvidløg og smagsgivere. "
            "Det handler om smag, ikke om chili; hvor stærk maden må være, står for sig."
        ),
        "prompt_seasoning_bold": (
            "Maden skal være meget krydret og fuld af smag: masser af krydderier, krydderurter, "
            "hvidløg, ingefær, citrus og umami. Det handler om smag, ikke om chili; hvor stærk "
            "maden må være, står for sig."
        ),
        "favorite_exists": "'{name}' står allerede på listen over ting, I gerne vil have",
        "favorite_missing": "'{name}' står ikke på listen over ting, I gerne vil have",
        "favorite_avoided": "'{name}' står på listen over ting, I ikke vil have. Fjern det først.",
        "prompt_avoid_items": (
            "Brug aldrig disse ting, heller ikke som pynt eller i saucen: {items}."
        ),
        "rest_note": (
            "{amount} {item} bliver tilovers og kommer på lageret, så næste menu bruger det først"
        ),
        "skip_dates_note": "Ingen aftensmad fra MenuMate på {days} (dage uden aftensmad)",
        "no_days_this_week": "Der er ingen valgte dage tilbage i ugen. Vælg «Fra næste mandag»",
        "skip_dates_all": "Alle dage i menuen er sat som dage uden aftensmad",
        "steps_missing_note": (
            "{dish}: fremgangsmåden nævner {items}, som ikke står i ingredienserne"
        ),
        "prompt_cold_none": "Alle retter skal være varm aftensmad. Ingen kold mad.",
        "prompt_cold_max": (
            "Højst {n} af retterne må være kold mad (fx smørrebrød, rugbrød med pålæg eller en"
            " kold salat). Resten skal være varm aftensmad."
        ),
        "rej_too_cold": "for mange kolde retter",
        "prompt_soft_avoid": (
            "Brug helst ikke: {items}. Det har været i retter, nogen i husstanden ikke kunne lide."
        ),
        "rej_avoid": "indeholder {item}, som I ikke vil have",
        # --- allergier, fryser, madpakker og gæster ---
        "allergy_guest": "en gæst",
        "allergy_stop": "{dish} indeholder noget, der ikke tåles: {items}",
        "freezer_used": (
            "Et af de ekstra måltider af {dish} er allerede spist eller lagt på en dag. "
            "Fjern det fra dagen først"
        ),
        "freezer_unknown": "Det måltid ligger ikke i fryseren mere",
        "week_unknown": "Den gemte uge findes ikke mere",
        "week_empty": "Der er ingen retter på menuen at gemme",
        "week_long": "En gemt uge kan højst have {n} retter",
        "weeks_full": "Der kan højst gemmes {n} uger. Slet en først",
        "week_name": "Uge {n}",
        "week_no_room": "Der er ingen ledige dage at lægge den gemte uge på",
        "week_offers": "⭐ {name}: {n} varer på tilbud",
        "week_left": "Der var ikke plads til: {dishes}",
        "freezer_empty": "Der er ikke flere måltider tilbage af den ret",
        "freezer_same_day": "Retten blev lavet den dag. Vælg en senere dag",
        "frozen_note": "Færdiglavet fra fryseren, lavet {day}. Skal kun varmes",
        "frozen_thaw": "{dish} (færdiglavet)",
        "batch_theme": "en gryderet, sovs, suppe eller et fad, der er god at fryse og varme igen",
        "lunch_days": "Vælg 1-{n} dage fra i dag og frem",
        "party_guests": "Skriv, hvor mange gæster der kommer (1-{n})",
        "party_exists": "Der er allerede planlagt gæster den dag. Aflys først",
        "guest_unknown": "Der er ikke noget gæstekort til {name}",
        "guest_name": "Skriv, hvad gæsten hedder",
        "guest_exists": "{name} har allerede et gæstekort",
        "guests_full": "Der kan højst gemmes {n} gæstekort. Slet et først",
        "guest_had": "{names} fik {dish} den {day}",
        "guest_avoid": "{dish} indeholder {item}, som {names} ikke kan lide",
        "party_none": "Der er ikke planlagt gæster den dag",
        "party_no_dish": "Der er ingen ret at beholde den dag",
        "party_dish": "Gæstemiddag",
        "party_failed": "Kokken fandt ikke på en ret til gæsterne. Prøv igen",
        "party_no_drinks": "BarMate svarede ikke, så drinks er ikke med på listen",
        "party_no_safe_drinks": "BarMate har ingen drinks, som alle tåler",
        "backup_has": "Personer: {persons}, egne opskrifter: {recipes}, varer på lager: {items}",
        "mate_start": "Start kl. {time}",
        "mate_guests": "Gæster: {guests} {time}",
        "mate_receipt": "Kvittering {store}",
        "mate_failed": "{app} kunne ikke gemme den. Prøv igen.",
        "mate_thaw": "Tag {items} op af fryseren",
        "mate_cake": "Skal der kage eller livretten på menuen?",
        "mate_recipe": "Opskrift",
        "mate_pantry": "På lager",
        "mate_expires": "{name} skal bruges",
        "mate_reading": "MenuMate læser kvitteringen. Den kommer under Økonomi om lidt.",
        "mate_week": "Fortæl hver søndag, hvad vi brugte og sparede på mad",
        "mate_saved": "Sparet på tilbud",
        "mate_rescued": "Mad reddet fra skraldespanden",
        "mate_away_one": "Madplanen holder pause: 1 aften er taget af menuen og indkøbslisten",
        "mate_away": "Madplanen holder pause: {n} aftener er taget af menuen og indkøbslisten",
        "mate_away_none": "Madplanen holder pause, mens I er væk",
        "mate_back": "Madplanen er i gang igen",
        "share_people": "personer",
        "share_ingredients": "Ingredienser",
        "share_steps": "Fremgangsmåde",
        "share_source": "Åbn den rigtige opskrift",
        "share_footer": "Delt fra MenuMate. Linket virker i en uge.",
        "party_wish": (
            "Der kommer gæster ({guests}), så lav noget lidt festligt, der er nemt at lave til "
            "mange, og hvor det meste kan gøres klar i forvejen."
        ),
        "side_failed": "Kokken fandt ikke på noget, der kan bruges: {detail}",
        "side_lunch": (
            "Foreslå {count} forskellige madpakker. De skal kunne spises kolde af en madkasse med "
            "fryseklods, være nemme at pakke og mætte godt. Ingen opvarmning og intet råt kød, "
            "rå fisk eller rå æg."
        ),
        "side_lunch_context": (
            "Aftensmaden dagen før. Byg gerne madpakken over den, så man laver lidt ekstra om "
            "aftenen og køler det hurtigt ned. Skriv hele mængden til madpakken i ingredienserne:"
        ),
        "side_starter": "Foreslå {count} forret til et måltid med gæster. Små portioner.",
        "side_starter_context": "Den skal passe til resten af menuen:",
        "side_dessert": "Foreslå {count} dessert til et måltid med gæster.",
        "side_dessert_context": "Den skal passe til resten af menuen:",
        "side_stock": "Det her har vi hjemme, så brug det gerne: {items}.",
        "rej_allergy": "indeholder {word}, og én i husstanden tåler ikke {item}",
        "prompt_allergy": (
            "ALLERGI, det vigtigste af alt: Ingen ret må indeholde noget med: {items}. Det gælder "
            "også saucer, marinader, bouillon, færdigvarer, tilbehør og pynt. Bruger du en sikker "
            "erstatning, så skriv den fulde vare hver gang, fx «glutenfri pasta», «havrefløde» "
            "eller «laktosefri mælk»."
        ),
        "avoid_exists": "'{name}' står allerede på listen over ting, I ikke vil have",
        "avoid_missing": "'{name}' står ikke på listen over ting, I ikke vil have",
        "milk_note": "{day}: {dish} bruger {recipe}, men I plejer at bruge {usual}",
        "no_milk_chosen": "Vælg først, hvilken mælk I plejer at bruge",
        "milk_not_in_dish": "{recipe} står ikke i retten den dag",
        "use_up_wish": (
            "Hele menuen skal laves af det, vi har hjemme. Køb så lidt som muligt: højst to eller "
            "tre billige ting pr. ret, og gerne ingen. Brug forskellige ting i hver ret, så så "
            "meget som muligt bliver brugt op."
        ),
        "use_up_empty": "Der er ikke noget på lageret at lave en menu af. Skriv det ind først",
        "use_up_used": "♻️ Menuen bruger {n} af de {total} ting, I har hjemme.",
        "use_up_buy": "Der skal kun købes {n} varer.",
        "use_up_buy_one": "Der skal kun købes 1 vare.",
        "use_up_buy_none": "Der skal ikke købes noget.",
        "leftovers_wish": (
            "Én af retterne laves i dobbelt portion, så resterne kan spises dagen efter. Lav "
            "mindst én ret, der er god som rester og kan varmes op, fx en gryderet eller lasagne."
        ),
        "not_generating": "Der laves ingen menu lige nu",
        "preferences_prompt": "Vi køber altid disse udgaver, så brug dem i opskrifterne: {items}.",
        "next_wishes_prompt": "Ønsker til netop denne menu: {wishes}",
        "staple_exists": "'{name}' er allerede en basisvare",
        "not_a_staple": "'{name}' er ikke en basisvare",
        "pantry_amount": "Angiv en mængde, en ændring eller noget andet, der skal rettes",
        "pantry_no_amount": "'{name}' har ingen mængde på lageret. Angiv mængde og enhed.",
        "pantry_other_unit_change": "'{name}' kan ikke ændres med {unit}. Brug samme slags enhed.",
        "no_such_store": "Kender ikke butikken '{store}'. Butikker: {known}",
        "not_cooked_yet": "{day} er ikke markeret som lavet",
        "cooked_used": "Brugt fra lageret: {items}",
        "preference_missing": "'{name}' er ikke en af jeres foretrukne varer",
        "busy": "Der laves allerede en menu. Vent et øjeblik.",
        "no_ai": (
            "Der er ingen AI-opgave at bruge. Vælg en under Indstillinger → Enheder & "
            "tjenester → MenuMate → Konfigurér → AI og basisvarer ({err})"
        ),
        "ai_error": "AI-opgaven fejlede: {err}",
        "unexpected": "Der skete en uventet fejl i MenuMate: {err}. Se loggen for mere",
        "ai_cut_short_one": "AI'en gik i stå undervejs, så menuen er den ene ret, den nåede",
        "ai_cut_short": "AI'en gik i stå undervejs, så menuen er valgt af de {n} retter, den nåede",
        "ai_down": "{name} svarer ikke. Tjek, at computeren med AI'en er tændt",
        "ai_spare_log": "AI'en svarer ikke, så reserven tager over",
        "ai_spare_note": "Jeres almindelige AI svarede ikke, så reserve-AI'en hjalp med menuen",
        "timer_done": "Tiden er gået",
        "timer_done_text": "Uret i køkkenet ringer",
        "timer_full": "Der kan højst være {n} ure i gang",
        "vote_title": "Stem på ugens retter",
        "vote_unknown": "Retten er ikke blandt dagens forslag mere",
        "vote_closed": "Menuen er godkendt, så der kan ikke stemmes mere",
        "offer_search_failed": "Tilbuddene kunne ikke hentes lige nu",
        "barmate_missing": "BarMate er ikke tilgængelig lige nu",
        "bottle_no_dinner": "Der er ingen aftensmad den dag",
        "bottle_taken": "Der er allerede valgt en flaske den dag. Fortryd den først",
        "barcode_bad": "Det er ikke en gyldig stregkode",
        "bargain_title": "Usædvanligt billigt lige nu",
        "bargain_line": "{name}: {price} i {store} ({percent} % under normalprisen)",
        "report_title": "Ugens opgørelse",
        "report_spent": "Brugt på mad: {amount} kr.",
        "report_saved": "Sparet på tilbud: ca. {amount} kr.",
        "report_meals": "Aftensmad lavet: {n}",
        "report_rescued": "Reddet fra skraldespanden: {items}",
        "report_thrown": "Smidt ud: ca. {amount} kr.",
        "limit_title": "Hold øje med indkøbene",
        "limit_near": "{name}: I har brugt {amount} kr. af de {limit} kr. om måneden",
        "limit_over": "{name}: grænsen på {limit} kr. er nået. I har brugt {amount} kr.",
        "ai_empty": "AI-opgaven gav intet svar",
        "no_menu_to_change": "Der er ingen menu at ændre endnu",
        "no_such_day": "Der er ingen ret på {day}. Dage på menuen: {known}",
        "minutes_range": "Tiden skal være mellem 5 og 240 minutter",
        "swap_leftovers": "En restedag kan ikke flyttes. Flyt dagen, retten laves.",
        "swap_done": "Retten {day} er lavet eller dagen er gået, så den kan ikke flyttes",
        "no_such_alternative": "{dish} er ikke et af de andre forslag. Forslagene er: {known}",
        "action_approve": "Godkend",
        "receipt_read_failed": "Kvitteringen kunne ikke læses af AI'en: {err}",
        "receipt_unreadable": (
            "AI'en kunne ikke finde en total på billedet. Prøv et skarpere billede, eller skriv"
            " beløbet selv."
        ),
        "receipt_from_photo": "Læst fra billede",
        "receipt_step_read": "AI'en læser billedet …",
        "receipt_step_sort_one": "Beløbet er gemt. AI'en finder ud af, hvad linjen er …",
        "receipt_step_sort": "Beløbet er gemt. AI'en finder ud af, hvad de {n} linjer er …",
        "receipt_done": (
            "Kvitteringen er læst: {items} varer, {stored} lagt på lageret, {learned} priser"
            " husket til skøn."
        ),
        "receipt_unsorted": "Beløbet er gemt, men AI'en kunne ikke sige, hvad varerne er.",
        "receipt_needs_date": "Datoen kunne ikke læses, så skriv den selv.",
        "receipt_duplicate": "Den kvittering er allerede gemt, så den tæller ikke to gange.",
        "receipt_stopped": "Kvitteringen blev afbrudt. Prøv igen.",
        "receipt_unknown_lines_one": "1 linje blev ikke genkendt. Tryk på kvitteringen og ret den.",
        "receipt_unknown_lines": "{n} linjer blev ikke genkendt. Tryk på kvitteringen og ret dem.",
        "receipt_line_unknown": "Linjen findes ikke på kvitteringen",
        "receipt_line_amount": "Skriv mængden som fx 200 g, 1,5 l eller 3 stk",
        "receipt_future": "Datoen kan ikke ligge i fremtiden",
        "clear_none": "Der er ikke krydset noget af",
        "line_not_food": "Den linje kan ikke ligge på lageret. Ret "
        "navn, mængde eller kategori først",
        "line_already_there": "Det, I købte, ligger der allerede: {item}",
        "have_some": "noget",
        "nothing_to_undo": "Der er ikke fjernet en ret, der kan komme tilbage",
        "day_taken": "Der står allerede en ret på den dag",
        "check_unknown": "Det kan ikke rettes på den måde. Prøv at tjekke igen",
        "check_no_store": "ukendt butik",
        "check_duplicate": "Kvitteringen fra {store} på {amount} ser ud til at være gemt to gange.",
        "check_date": "Kvitteringen fra {store} på {amount} mangler dato. Skriv den under "
        "Kvitteringer.",
        "check_sum_over": "Linjerne på kvitteringen fra {store} {day} giver "
        "{lines}, men beløbet er "
        "{amount}.",
        "check_sum_under": "Linjerne på kvitteringen fra {store} {day} giver "
        "kun {lines} af {amount}. Der "
        "mangler nok varer.",
        "check_link": "{name} ({amount}, krydset af {day}) tæller som skøn, men står nok på "
        "kvitteringen fra {receipt_store} {receipt_day}.",
        "check_estimate": "{name} ({amount}, krydset af {day}) tæller som "
        "skøn og har ingen kvittering.",
        "check_gone": "{item} er købt, men ligger ikke på lageret, og ingen ret har brugt det.",
        "check_list": "Lageret eller menuen er ændret, siden indkøbslisten blev lavet.",
        "check_do_remove": "Fjern",
        "check_do_keep": "Behold",
        "check_do_set": "Brug linjernes sum",
        "check_do_link": "Hører til kvitteringen",
        "check_do_used": "Er brugt",
        "check_do_back": "Læg på lageret",
        "check_do_recalc": "Regn listen om",
        "clear_failed": "Varerne kunne ikke slettes på jeres egen liste. Prøv igen lidt senere",
        "budget_near": "Madbudgettet er snart brugt",
        "budget_near_text": "Der er {amount} kr. tilbage af {budget} kr. "
        "Det er ca. {day} kr. om dagen resten af måneden.",
        "budget_spent": "Madbudgettet er brugt",
        "budget_spent_text": "I har brugt {amount} kr. mere end budgettet på {budget} kr. "
        "Dage tilbage i måneden: {days}.",
        "budget_over": "Obs: listen er ca. {amount} kr. over det, der er tilbage af budgettet",
        "busy_note": "{day}: {event} i kalenderen, så retten tager højst {minutes} min.",
        "action_swap_priciest": "Byt dyreste ret",
        "notify_approved_title": "Menuen er godkendt",
        "notify_approved": "Varerne står på indkøbslisten (ca. {total} kr.)",
        "notify_swapped_title": "{old} er byttet med {new}",
        "guests_range": "Antal gæster skal være mellem 0 og 20",
        "leftovers_of_leftovers": "Den dag er selv en restedag. Vælg dagen, retten laves.",
        "leftovers_no_next_day": "Der er ingen dag efter på menuen, der kan få resterne",
        "leftovers_next_has_leftovers": (
            "Dagen efter laves der selv mad med rester til næste dag. Slå de rester fra først."
        ),
        "leftovers_name": "Rester: {dish}",
        "leftovers_note": "Rester fra {day}",
        "leftovers_cook_double": "Lav nok til i morgen",
        "notify_ready_title": "Ugens menu er klar",
        "phone_action_failed": "MenuMate kunne ikke udføre det",
        "notify_failed_title": "Ugens menu kunne ikke laves",
        "notify_failed": "MenuMate kunne ikke lave menuen: {err}",
        "retry_at": "Prøver igen kl. {time}",
        "notify_total": "Indkøb ca. {total} kr.",
        "guests_nobody": "Så ville ingen spise med den dag. Meld færre fra, eller tilføj gæster.",
        "not_on_menu": "'{name}' står ikke på menuen. Retter: {known}",
        "say_which": "Angiv, hvilke retter eller dage der skal skiftes",
        "no_dish_to_rate": "Der er ingen ret at bedømme endnu",
        "unknown_person": "Kender ikke '{name}'. Personer: {known}",
        "only_dislike_people": "Kun 'kan ikke lide' kan knyttes til personer",
        "not_set_up": "MenuMate er ikke sat op",
        "need_unit": "Angiv en enhed (fx kg, g, l, stk) sammen med mængden",
        "not_in_pantry": "'{name}' findes ikke på lageret",
        "item_needs_name": "Varen skal have et navn",
        "need_town": "Angiv en by eller et postnummer i indstillingerne",
        # --- afvisning af AI-retter ---
        "rej_unreadable_ingredient": "kan ikke læse ingrediensen '{text}'",
        "rej_unknown_ingredient": "ingrediens har et ukendt format",
        "rej_no_ingredient_name": "ingrediens uden navn",
        "rej_no_amount": "ingrediensen '{name}' mangler en mængde",
        "rej_unknown_unit": "ukendt enhed '{unit}' ved '{name}'",
        "rej_no_danish_name": "ingrediensen '{name}' mangler det danske navn (name_da)",
        "rej_unknown_dish": "ret har et ukendt format",
        "rej_no_name": "retten mangler et brugbart navn",
        "rej_no_time": "mangler tilberedningstid",
        "rej_too_slow": "tager {minutes} min, mere end de {limit} min, der er tilladt",
        "rej_no_ingredients": "mangler ingredienser",
        "rej_bad_ingredients": "for mange ingredienser kunne ikke læses: {problems}",
        "rej_no_steps": "mangler fremgangsmåde",
        "rej_title_mismatch": "navnet nævner {words}, men det er ikke blandt ingredienserne",
        "own_used_one": "1 af jeres egne opskrifter er med på menuen.",
        "own_used": "{n} af jeres egne opskrifter er med på menuen.",
        "paid_unknown": "Varen findes ikke på menuens indkøbsliste",
        "paid_positive": "Prisen skal være over 0 kr.",
        "recipe_parse": "Ingredienserne kunne ikke læses. Skriv én pr. linje, fx «400 g pasta»",
        "recipe_unknown": "Der er ingen egen opskrift, der hedder «{name}»",
        "recipe_not_binned": "Opskriften ligger ikke i skraldespanden mere",
        "recipe_restored": "gendannet",
        "recipe_from_file": "fra fil",
        "recipe_file_bad": "Filen er ikke en fil med opskrifter fra MenuMate",
        "picture_bad": "Billedet kan ikke bruges. Vælg et billede som JPG, PNG eller WebP",
        "picture_failed": "Billedet kunne ikke gemmes: {err}",
        "upload_big": "Filen er for stor. Den må højst fylde {mb} MB",
        "recipe_exists": "Der er allerede en egen opskrift, der hedder «{name}»",
        "recipe_full": "Der kan højst være {n} egne opskrifter",
        "recipe_saved": "«{name}» er gemt som egen opskrift",
        "recipe_line": "Linjen «{line}» kunne ikke læses. Skriv fx «400 g mel»",
        "recipe_busy": "Der bliver allerede læst en opskrift. Vent, til den er færdig",
        "recipe_reading": "Læser opskriften …",
        "recipe_reading_ai": "AI'en læser sidens tekst. Det kan tage et par minutter",
        "recipe_ready": "«{name}» er klar til, at du ser den igennem",
        "recipe_stopped": "Læsningen blev afbrudt. Prøv igen",
        "recipe_ai_failed": "AI'en kunne ikke læse billedet: {err}",
        "recipe_unreadable": "Der var ingen opskrift at læse. Prøv et skarpere billede, "
        "eller skriv den selv",
        "recipe_bad_link": "Linket kan ikke bruges. Det skal være til en almindelig hjemmeside",
        "recipe_page_failed": "Siden kunne ikke hentes ({err}). Tag evt. et skærmbillede, "
        "eller skriv den selv",
        "extra_unknown": "Den opskrift ligger ikke på nogen dag mere",
        "week_changed": "Tjek retter og ledige dage. Intet er tilføjet.",
        "extra_day": "Vælg en dag fra i dag og højst {n} dage frem",
        "extra_people": "Skriv et antal mellem 1 og {n}",
        "extra_item": "«{name}» er ikke en af varerne til opskriften",
        "start_title": "I aften: {dish}",
        "start_body": "Start kl. {start} for at spise kl. {eat}. Retten tager ca. {minutes} min.",
        "start_body_late": "Start nu for at spise kl. {eat}. Retten tager ca. {minutes} min.",
        "dinner_time_bad": "Skriv spisetiden som TT:MM, fx 18:00",
        "rej_duplicate": "samme ret er allerede valgt",
        "rej_blocked": "spærret",
        # --- todo ---
        # --- økonomi, nem aften og lager ---
        "receipt_amount": "Skriv et beløb over 0 kr.",
        "receipt_unknown": "Kvitteringen findes ikke (måske er den allerede slettet)",
        "easy_no_day": "Der er ingen ret i dag eller senere på menuen",
        "easy_cooked": "Retten er allerede lavet. Fortryd 'Lavet' først, hvis den skal skiftes",
        "easy_leftovers": "Det er en restedag. Vælg dagen med den store ret i stedet",
        # --- tø op, køleskab og kok ---
        "thaw_title": "Tag op af fryseren",
        "thaw_body": (
            "{items} til {day}: {dish}. Læg det i en skål i køleskabet; det tager ca. {time}."
        ),
        "thaw_late": (
            "{items} til {day}: {dish}. Det tager ca. {time} i køleskabet og når det nok ikke. Læg "
            "det i en tæt pose i koldt vand, skift vandet hver halve time, og tilbered det straks "
            "efter, eller byt dag."
        ),
        "thaw_tomorrow": "i morgen",
        "thaw_hours": "{n} timer",
        "thaw_days": "{n} døgn",
        "cooks_off": "Slå «Hvem laver mad» til først",
        "cook_line": "{name} laver mad.",
        "fridge_empty": "Skriv, hvad I har, eller læg noget på lageret først",
        "fridge_empty_freezer": "Intet er markeret som i fryseren. Tryk ❄️ på Lager-fanen først",
        "fridge_also": "I skabet har vi også: {items}.",
        "fridge_none": "Der er ingen ret fra køleskabet lige nu",
        "fridge_failed": "Kunne ikke finde på en ret: {detail}",
        "fridge_wish": (
            "Retterne er forslag til én enkelt aftensmad i dag, lavet af det, der er i huset. "
            "Brug så få andre varer som muligt, helst kun ting, de fleste altid har, som olie, "
            "salt og krydderier. Du behøver ikke bruge det hele."
        ),
        # --- priskontrol og gennemgang ---
        "check_conflict": (
            "Avisen siger {leaflet} kr., men {store} selv siger {price} kr. Butikkens pris er brugt"
        ),
        "check_fake": (
            "Tilbuddet er ikke billigst: {name} koster {price} kr./{unit} uden tilbud ({store})"
        ),
        "check_elsewhere": "Ca. {amount} kr. billigere i {store}",
        "step_review": "læser {items} varer på listen igennem",
        "review_empty": "Der er ingen varer på listen at gennemgå",
        "review_unreadable": "AI'ens svar kunne ikke læses. Prøv igen",
        "instead_of": "i stedet for {item}",
        "review_gone": "Forslaget findes ikke længere",
        "review_no_swap": "{item} er ikke byttet",
        "review_intro": (
            "Her er indkøbslisten til ugens aftensmad. For hver vare står ingrediensen, mængden, "
            "den vare, der er valgt i butikken, og retterne, den bruges i:"
        ),
        "review_intro_own": (
            "Her er familiens indkøbsliste. For hver vare står navnet, mængden og den vare, der "
            "er valgt i butikken:"
        ),
        "review_own": (
            "Varer uden en ret har familien selv skrevet. Byt dem kun, når det næsten er det "
            'samme (fx samme vare af et andet mærke), og ret gerne stavefejl med "search".'
        ),
        "review_line": "- {item} | {amount} | valgt: {product} | til: {d}",
        "review_no_product": "ingen fundet",
        "review_diets": "Maden skal overholde: {diets}.",
        "review_rules": (
            "Gennemgå listen, og foreslå kun ændringer, du er sikker på:\n"
            '- "wrong": den valgte vare er ikke det, opskriften mener (fx en marineret vare).\n'
            '- "same": samme vare som en anden på listen; skriv den andens navn i "to".\n'
            '- "search": ingen vare fundet; skriv et almindeligt dansk butiksnavn i "to".\n'
            '- "cheaper": en anden vare, der plejer at være billigere og fungerer lige så godt i '
            'alle retterne; skriv den i "to".\n'
            "Piskefløde og madlavningsfløde er to forskellige varer og må aldrig byttes. "
            "Skriv aldrig priser. Er der intet at rette, så svar med en tom liste.\n"
            'Svar kun med JSON: {{"suggestions": [{{"type": "cheaper", "item": '
            '"forårsløg", "to": "porre", "reason": "kort begrundelse"}}]}}'
        ),
        "easy_wish": (
            "Nem aften: en hurtig og nem ret på højst {minutes} minutter med få trin og få "
            "gryder. Brug helst det, der er på lageret, så der skal købes så lidt ind som muligt"
        ),
        "expired_on": "udløb {date}",
        "expires_today": "udløber i dag",
        "expires_tomorrow": "udløber i morgen",
        "expires_in": "udløber om {days} dage",
        "expiry_title_one": "MenuMate: 1 ting på lageret skal bruges snart",
        "expiry_title": "MenuMate: {n} ting på lageret skal bruges snart",
        "stock_title": "Har I stadig det her på lageret?",
        "stock_more": "… og {n} mere. Se resten på kortet under Lager",
        "stock_yes": "Ja, den er der",
        "stock_all": "Ja, det hele",
        "stock_gone": "Nej, den er brugt",
        "stock_later": "Spørg om en uge",
        "reset_what": "Vælg, hvad der skal nulstilles: retter, priser eller økonomi",
        "history_order": "Startdatoen skal ligge før slutdatoen",
        "history_span": "Vælg højst et år ad gangen",
        "approx_price": "ca. {price} kr.",
        "offer_until": "tilbud til og med {date}",
        "offer_today": "tilbuddet slutter i dag",
        "offer_tomorrow": "tilbuddet slutter i morgen",
        "offer_ended": "tilbuddet sluttede {date}",
        "offer_short": "tilbud t.o.m. {date}",
        "store_list_name": "Indkøb {store}",
        "voice_title": "Kokken svarer",
        "voice_failed": "Det gik galt. Prøv igen.",
        "voice_nothing": (
            "Det forstod jeg ikke. Sig «kokken, hvad kan jeg sige», så får du eksempler."
        ),
        "voice_unknown": "Det her forstod jeg ikke: {text}.",
        "voice_thinking": "{chef} tænker lidt over det. Svaret kommer som en besked.",
        "voice_slow": "{chef} går i gang. Det tager lidt tid.",
        "voice_help": (
            "Du kan sige flere ting på én gang, fx: Sæt mælk og kaffe på listen, vi har brugt"
            " smør, og vi spiser ude på fredag. Du kan også spørge: Hvad skal vi have i "
            "morgen, hvad mangler vi, eller har vi æg hjemme."
        ),
        "voice_and": "og",
        "voice_in": "i",
        "voice_more": "{n} mere",
        "voice_today": "i dag",
        "voice_tomorrow": "i morgen",
        "voice_on_day": "på {day}",
        "voice_dish": "Det er {dish} {day}.",
        "voice_leftovers": "Der er rester {day}: {dish}.",
        "voice_no_dish": "Der er ingen ret {day}.",
        "voice_next_dish": "Der er ingen ret {day}. Næste er {dish} {next}.",
        "voice_no_menu": "Der er ingen menu endnu.",
        "voice_out": "I spiser ude {day}.",
        "voice_start": "Gå i gang kl. {time}.",
        "voice_takes": "{dish} tager {minutes} minutter.",
        "voice_recipe": "Til {dish} skal du bruge: {items}.",
        "voice_list": "På listen står {items}.",
        "voice_list_empty": "Der mangler ikke noget på listen.",
        "voice_stock": "I har {items}.",
        "voice_stock_empty": "Der står ikke noget på lageret.",
        "voice_have": "Ja, I har {items}.",
        "voice_have_not": "Der står ikke {items} på lageret.",
        "voice_expiring": "Brug først {items}.",
        "voice_expiring_none": "Der er ikke noget, der haster.",
        "voice_menu_cost": "Varerne til menuen koster cirka {amount} kroner.",
        "voice_menu_guess": "Noget af det er et skøn.",
        "voice_menu_left": "I mangler at købe for cirka {amount} kroner.",
        "voice_spent": "I har brugt {amount} kroner på mad i denne måned.",
        "voice_left": "Der er {amount} kroner tilbage af budgettet.",
        "voice_cook": "{name} laver mad {day}.",
        "voice_cook_none": "Der er ikke valgt nogen til at lave mad {day}.",
        "voice_added": "{items} står på listen.",
        "voice_added_one": "{items} står på listen.",
        "voice_removed": "{items} er taget af listen.",
        "voice_removed_one": "{items} er taget af listen.",
        "voice_not_listed": "{items} stod ikke på listen.",
        "voice_not_listed_one": "{items} stod ikke på listen.",
        "voice_stocked": "{items} er lagt på lageret.",
        "voice_stocked_one": "{items} er lagt på lageret.",
        "voice_frozen": "{items} er lagt i fryseren.",
        "voice_frozen_one": "{items} er lagt i fryseren.",
        "voice_bought": "{items} er købt.",
        "voice_bought_one": "{items} er købt.",
        "voice_used": "{items} er trukket fra lageret.",
        "voice_used_one": "{items} er trukket fra lageret.",
        "voice_not_stocked": "{items} stod ikke på lageret.",
        "voice_not_stocked_one": "{items} stod ikke på lageret.",
        "voice_still": "Godt, {items} er der stadig.",
        "voice_still_one": "Godt, {items} er der stadig.",
        "voice_recalculated": "Indkøbslisten er regnet om.",
        "voice_placed": "Varerne er fordelt: {items}.",
        "voice_rema_one": "1 vare er sendt til REMA-appen.",
        "voice_rema": "{n} varer er sendt til REMA-appen.",
        "voice_cooked": "Velbekomme. Varerne er trukket fra lageret.",
        "voice_skipped": "Retten {day} er sprunget over.",
        "voice_eat_out": "Noteret: I spiser ude {day}.",
        "voice_eat_in": "Noteret: I spiser hjemme {day}.",
        "voice_guests": "Der bliver lavet mad til {n} ekstra {day}.",
        "voice_away": "{names} spiser ikke med {day}.",
        "voice_swapped": "Retterne {a} og {b} har byttet plads.",
        "voice_double": "Der laves nok til dagen efter.",
        "voice_stopped": "{chef} er stoppet.",
        "voice_approved": "Menuen er godkendt.",
        "voice_rated": "Tak, det er noteret om {dish}.",
        "voice_avoid": "{items} bliver ikke brugt mere.",
        "voice_avoid_one": "{items} bliver ikke brugt mere.",
        "voice_favorite": "{items} bliver brugt oftere.",
        "voice_favorite_one": "{items} bliver brugt oftere.",
        "voice_wish": "Ønsket er gemt til næste menu: {text}.",
        "voice_timer": "Uret går: {minutes} minutter.",
        "voice_timer_one": "Uret går: 1 minut.",
        "voice_timer_stopped": "Køkkenurene er stoppet.",
    },
    "en": {
        "no_persons": "Add at least one person to the household first",
        "dinners_min": "The number of dinners must be at least 1",
        "nobody_eats": "Nobody in the household counts as eating",
        "no_days": "None of the chosen days has a dish on the menu",
        "stores_failed": "Could not fetch stores, so the menu is made without prices ({err})",
        "no_stores": "No grocery stores within {radius} km, so the menu is made without prices",
        "featured_failed": "Could not fetch this week's cheap items ({err})",
        "offers_failed": "Could not fetch offers for the shopping list ({err})",
        "rema_none": "Could not fetch REMA 1000's prices, so items without offers are estimated",
        "rema_old": "Could not fetch REMA 1000's prices today. Prices from {date} were used",
        "rema_item": "REMA price: {name}",
        "salling_no_key": "Enter your Salling key under Configure → Offers and stores first",
        "salling_key": (
            "The Salling key has no access to {apis}, so prices in Netto, føtex and Bilka are "
            'estimates. Check the key and its "Scope"'
        ),
        "salling_down": (
            "Salling did not answer, so some prices in Netto, føtex and Bilka are estimates"
        ),
        "shelf_item": "{store} price: {name}",
        "waste_before": "was {price} kr.",
        "waste_stock": "{n} left",
        "waste_ends": "until {date}",
        "waste_title": "Food waste offers for your list",
        "prompt_waste": (
            "These items are reduced today because of a short date: {items}. Feel free to use one "
            "or two of them in a dish if they fit, but never make a dish that only works with them."
        ),
        "menu_failed": "Could not make a menu: {detail}",
        "no_usable_dishes": "The AI gave no usable dishes",
        "few_dishes": "Only {n} of {count} dishes met the requirements after {attempts} tries",
        "saving_picked": "Saving mode: picked the {n} cheapest of {total} dishes",
        "saving_cheaper": " (about {amount} kr. cheaper than average)",
        "saving_no_prices": (
            "Saving mode: no offers were found to compare with, so the first {count} dishes "
            "were picked"
        ),
        "fav_none": "None of this week's offers from {name} fit the menu",
        "fav_one": (
            "There is only 1 item from {name} on the list, as there were no more fitting offers"
        ),
        "fav_few": (
            "There are only {count} items from {name} on the list, "
            "as there were no more fitting offers"
        ),
        "store_missing": "{name} has no store within the radius and was skipped",
        "limit_raised": (
            "You chose at most {limit} stores but {count} favourites, so the shopping is done "
            "in {count}"
        ),
        "stores_one": "Shopping in 1 store: {label}",
        "stores_many": "Shopping in {count} stores: {label}",
        "favorite_mark": "{name} (favourite)",
        "favorites_line": "Favourite stores: {names}",
        "on_hand": "In the pantry",
        "covered_by_pantry": "Covered by the pantry",
        "pantry_other_unit": "Pantry is in another unit, check yourself",
        "pantry_partial": "{amount} in the pantry",
        "pack_buy": "Buy {packs}: the menu uses {need}, and {rest} goes to the pantry",
        "pack_rest": "{amount} left over goes to the pantry",
        "menu_uses": "the menu uses {amount}",
        "no_offer": "No offer found",
        "not_comparable": "Offer cannot be compared",
        "needs_app": "Needs the store's app",
        "favorite_pick": "Chosen because {store} is a favourite store",
        "not_organic": "Not an organic offer, choose organic in the store if you can",
        "no_organic": "No organic offer found, buy organic in the store",
        "main_store_note": "Not on offer",
        "other_items": "Other items",
        "my_list": "From your list",
        "shopping_generic": "Shopping",
        "prompt_role": (
            "You are a meal planner for a household in Denmark. Always answer in English."
        ),
        "adult_one": "1 adult",
        "adult_many": "{n} adults",
        "child_one": "1 child",
        "child_many": "{n} children",
        "household_ages": "{family} aged {ages}",
        "prompt_ask": "Suggest {count} different dinner dishes for a household with {family}.",
        "prompt_time": "Each dish may take at most {minutes} minutes from start to serving.",
        "prompt_time_mixed": (
            "The time differs from day to day. Make {parts} from start to serving."
        ),
        "prompt_time_part": "{n} dishes of at most {minutes} minutes",
        "prompt_time_part_one": "1 dish of at most {minutes} minutes",
        "too_slow_for_day": "{dish} takes {minutes} min, but {day} is set to at most {limit} min",
        "prompt_style": "The dishes should be ordinary everyday home cooking that is easy to buy "
        "in Danish supermarkets{kids}, and may vary in {variety}.",
        "prompt_kids": ", and that children like too",
        "variety_veg": "vegetables",
        "variety_all": "meat, fish and vegetables",
        "prompt_units": (
            "Write all amounts for {servings} adult portions. "
            "Use only the units g, kg, ml, dl, l, pcs, tsp, tbsp, clove. "
            "Write only the item itself as the name, without a store and without notes in "
            "brackets."
        ),
        "prompt_offers_saving": (
            "The most important thing is that the food is cheap. These items are on offer this "
            "week. Build the dishes around them, so as many of the ingredients as possible are "
            "on the list, and avoid expensive ingredients that do not make a difference:"
        ),
        "prompt_offers": "These items are cheap this week. Feel free to use some of them:",
        "prompt_regular": (
            "These items are NOT on offer, but have their normal price. Use them when they are "
            "cheap or suit the dish:"
        ),
        "prompt_favorites": (
            "The household always shops at {stores}. Make the dishes so that the main "
            "ingredients can be bought there, and preferably use at least two items from the "
            "list above."
        ),
        "prompt_staples": (
            "We always have these in the cupboard, so use them freely, but still write them in "
            "the ingredient list: {items}."
        ),
        "prompt_example": (
            "The text and numbers in the format are only an example. In minutes, write the "
            "dish's own time: all of it from start to serving, and at most {minutes}."
        ),
        "prompt_only_stores": (
            "All of the week's shopping must be possible in these stores: {stores}. "
            "Only use offers from them."
        ),
        "prompt_use_first": (
            "IMPORTANT: We already have these at home, and they must be used first: {items}. "
            "Build the dishes around as many of them as possible, and put them before the "
            "offers. If an item has an amount, use no more than that."
        ),
        "prompt_season": (
            "In season in Denmark right now: {items}. Feel free to use some of it in a few of the "
            "dishes where it fits. What we have at home and the offers come first."
        ),
        "prompt_freezer": (
            "In the freezer we have: {items}. It keeps for long and is not urgent: feel free to "
            "use it in one or two dishes if it fits, but let the other things we have come first."
        ),
        "prompt_recent": (
            "We had these dishes recently or just had them on the menu: {items}. Only make them "
            "again, or something similar, if they use something that must be used first."
        ),
        "prompt_kitchen": (
            "Our kitchen has: {items}. The dishes must work with that and ordinary pots, "
            "pans and utensils. Do not use other machines."
        ),
        "prompt_kitchen_special": (
            "Where it fits, make one or two of the dishes so they make good use of: "
            "{items}. Give the temperature, time and setting for that very machine. If you "
            "do not know the model, give what applies to the type, and do not invent "
            "features."
        ),
        "prompt_must": (
            "IMPORTANT: All the dishes must be or fit: {text}. This comes before the offers."
        ),
        "prompt_must_other": "Make a different version than these: {items}.",
        "rej_theme": "is not {theme}",
        "rej_machine": "needs {machine}, which is not in the kitchen",
        "theme_failed": (
            "The chef found no dish for «{theme}», so that day was chosen freely: {err}"
        ),
        "theme_few": (
            "The chef found only {n} of {count} dishes for «{theme}». The rest were chosen freely."
        ),
        "next_theme_prompt": (
            "The theme of the week is: {theme}. Most of the dishes must fit the theme, but "
            "they must still be different."
        ),
        "next_theme_note": "Theme of the week: {theme}",
        "why_theme": "Fixed day: {theme}",
        "why_weekly": "Every week: {text}",
        "why_pantry": "Uses from the pantry: {items}",
        "why_offer": "On offer: {items}",
        "why_own": "Your own recipe",
        "why_hit": "You rated it a hit",
        "why_freezer": "Uses from the freezer: {items}",
        "why_quick": "Quick enough for the day ({minutes} min)",
        "why_chef": "The chef's own choice",
        "weekly_missing": "{name} is not on the list of what you want every week",
        "weekly_full": "There can be at most {n} things on the list",
        "kitchen_exists": "{name} is already in the kitchen",
        "kitchen_missing": "{name} is not in the kitchen",
        "rema_err_page": "REMA's login page was not found",
        "rema_err_answer": "REMA did not answer as expected",
        "rema_err_redirect": "REMA sent the login to an unexpected place",
        "rema_err_login": "REMA did not return a login",
        "rema_err_no_list": "the account has no shopping list",
        "rema_err_list": "the list in the app could not be read",
        "rema_app_none": (
            "There is no REMA account. Add one under Configure → Shopping list in the REMA app"
        ),
        "rema_app_which": "Choose which REMA account to send the list to: {names}",
        "rema_app_empty": "Nothing to send: no open items for REMA 1000 on the list",
        "rema_app_login": (
            "REMA 1000 rejected the login for {name}. Change the e-mail or password under Configure"
        ),
        "rema_app_failed": "The list did not reach the REMA app: {err}",
        "rema_app_partly": "Only {n} of {count} items reached the REMA app: {err}",
        "step_adjust": "changing {dish}",
        "adjust_ask": (
            "You must change a recipe. KEEP the dish «{dish}»: same main ingredient, sides,"
            " amounts and method. Change ONLY this: {change}. If something must go, remove "
            "it from both the ingredients and the steps, and change the name if it mentions"
            " it. Only replace it with something else if the change asks for it, or the "
            "dish would not work otherwise."
        ),
        "adjust_recipe": (
            "The recipe is for {servings} servings, and the new one must be for the same "
            "number: {recipe}"
        ),
        "adjust_again": "Your previous answer could not be used: {problem}. Try again.",
        "adjust_still": "there is still {item} in the dish",
        "adjust_other": "it became a completely different dish",
        "adjust_failed": "The dish was not changed, and the menu is as before: {err}",
        "adjust_empty": "Write what to change, e.g. «without red cabbage»",
        "adjust_leftovers": "That day is leftovers. Change the dish on the day it is cooked",
        "adjust_done": (
            "The dish is cooked or from a day that has passed, so it cannot be changed"
        ),
        "pending_store": "Waiting for a store",
        "place_none": "There are no own items to share out",
        "own_elsewhere": "On offer at {store}: DKK {price}",
        "own_failed": (
            "The offers could not be fetched right now, so there are only estimates"
            ". Try again a little later"
        ),
        "change_title": "MenuMate is updated",
        "change_new_menu": "New menu:",
        "change_menu": "The menu has changed:",
        "change_day_off": "Taken off the menu: {days}",
        "change_list_new_one": "Shopping list: 1 item",
        "change_list_new": "Shopping list: {n} items",
        "change_added": "New on the list: {items}",
        "change_edited": "Changed on the list: {items}",
        "change_removed": "Off the list: {items}",
        "change_more": "and {n} more",
        "tell_none": "Choose at least one phone",
        "tell_unknown": "Home Assistant does not know {name}",
        "tell_failed": "The message did not reach {name}",
        "store_others": "For other stores: {stores}",
        "store_not_here": "The list is for {planned}, not {store}. Still missing:",
        "store_budget": "Left in the budget: DKK {amount}",
        "store_person": "{name} is not a person in Home Assistant",
        "store_no_shops": "The stores could not be fetched right now. Try again a little later",
        "store_nothing": "Nothing is missing on the list, so there is nothing to send",
        "feedback_unknown": "{dish} has not been on the menu",
        "feedback_intro": (
            "The household said this about earlier dishes. Learn from it, but do not make"
            " the same dishes again:"
        ),
        "feedback_too_long": (
            "- Took too long: {dishes}. Choose quicker dishes, and count all the time, "
            "including peeling, chopping and heating up."
        ),
        "feedback_too_hard": "- Too much work: {dishes}. Use fewer steps and fewer pots.",
        "feedback_bland": (
            "- Lacked flavour: {dishes}. Add more flavour with herbs, acidity, browned "
            "meat or onions and a good sauce."
        ),
        "feedback_too_strong": "- Too spicy or strong: {dishes}. Keep the flavour milder.",
        "feedback_too_expensive": "- Too expensive: {dishes}. Choose cheaper ingredients.",
        "feedback_kids_liked": (
            "- The kids liked: {dishes}. Feel free to make something in the same style."
        ),
        "feedback_easy": "- Easy to make: {dishes}. More of that kind is welcome.",
        "feedback_comments": "- Comments: {comments}.",
        "log_start": "The chef starts",
        "log_end": "Done",
        "log_stopped": "Stopped",
        "log_rejected": "Left out: {dish} ({why})",
        "missing_unknown": "{item} is not missing in that dish",
        "adjust_none": "The dish has not been changed, so there is nothing to undo",
        "why_adjusted": "Changed by you: {change}",
        "pantry_expires": "expires {date}",
        "pantry_keep": "not used first",
        "pantry_unused": "Not used in the menu, but still in the pantry: {items}.",
        "pantry_parse": (
            "Could not understand '{text}'. Write for example '2 kg potatoes', '6 eggs' or 'milk'."
        ),
        "prompt_liked": (
            "These dishes were a hit: {items}. Make a couple of the dishes in the same style "
            "(similar flavours, cuisine or cooking method), but not the same dishes and not just "
            "small changes to them. The rest of the menu should be something else."
        ),
        "prompt_avoid": "Do NOT suggest these dishes, or anything similar: {items}.",
        "prompt_already": "These dishes are already chosen, so suggest something else: {items}.",
        "prompt_variety": (
            "Every dish must be clearly different from the others: use different main proteins "
            "and different sides, and never make two versions of the same dish."
        ),
        "prompt_title_match": (
            "Everything the dish name mentions (for example pasta, rice, potatoes, meat, fish, "
            "tomatoes) must also be in the ingredient list with an amount."
        ),
        "prompt_core_temp": (
            "If the dish has meat, poultry or fish, write in the step which core temperature it "
            "must reach before it is done (chicken and minced meat 75 °C, salmon 52 °C)."
        ),
        "rej_too_similar": "too similar to {other}",
        "rej_same_protein": "there are already enough dishes with {protein}",
        "price_each": "{price} kr. each",
        "price_per": "{price} kr./{unit}",
        "price_buy": "buy {n}",
        "prompt_wishes": "Wishes: {text}",
        "prompt_organic_prefer": (
            "Prefer organic items. Write the item names without the word 'organic'."
        ),
        "prompt_organic_only": (
            "All items must be available as organic. Choose dishes with items that exist as "
            "organic in a Danish supermarket, and write the item names without the word "
            "'organic'."
        ),
        "prompt_detailed": (
            "Write detailed recipes with 6-12 steps. In every step say exactly what to do: oven "
            "temperature in degrees and oven programme (for example 200 °C fan or top and bottom "
            "heat), time in minutes, hob heat (for example medium heat, 6 out of 9), size of "
            "pot, pan or baking tray, and how to tell it is done (for example core temperature "
            "or colour). Preheat the oven in a separate step."
        ),
        "prompt_json": (
            "Answer ONLY with valid JSON, with no explanation and no code blocks, in this "
            "format:\n"
            '{{"dishes":[{{"name":"Dish name","minutes":30,"description":"One sentence",'
            '"ingredients":[{{"name":"minced beef","name_da":"hakket oksekød","amount":500,'
            '"unit":"g"}},{{"name":"oil","name_da":"olie","amount":1,"unit":"tbsp"}}],'
            '"steps":["First step","Second step"]}}]}}\n'
            '"name_da" is required for every ingredient: the Danish name of the item as it is '
            "written in Danish supermarket leaflets (for example kartofler, løg, hakket "
            "oksekød). It is used to find offers."
        ),
        "ai_no_json": "No readable JSON in the answer",
        "ai_no_list": "The answer contains no list of dishes",
        "ai_no_dishes": "The answer contains no dishes",
        "diet_low_fat": (
            "The dishes must be low in fat: lean meat or fish, little oil, butter and cream, "
            "and lots of vegetables."
        ),
        "diet_high_protein": (
            "The dishes must be high in protein: a solid portion of meat, fish, eggs, "
            "legumes or dairy."
        ),
        "diet_low_carb": (
            "The dishes must be low in carbohydrates: little pasta, rice, potatoes and bread, "
            "and more vegetables and protein."
        ),
        "diet_vegetarian": "All dishes must be vegetarian: no meat, fish or shellfish.",
        "diet_vegan": ("All dishes must be vegan: no meat, fish, shellfish, eggs, dairy or honey."),
        "diet_gluten_free": (
            "All dishes must be gluten free: no wheat, rye, barley, oats, ordinary pasta, "
            "bread, breadcrumbs or soy sauce. Write the full product every time, e.g. "
            "“gluten-free pasta”."
        ),
        "diet_lactose_free": (
            "All dishes must be lactose free: no ordinary milk, cream, cheese, yoghurt or "
            "butter, unless the item is lactose free. Write the full product every time, e.g. "
            "“lactose-free milk”."
        ),
        "diet_no_pork": "No dish may contain pork, bacon, ham or Danish pork sausage.",
        "diet_kid_friendly": (
            "The dishes must be child friendly: mild, familiar flavours, not too many raw "
            "onions or hot things, and preferably things you can eat with your fingers or dip."
        ),
        "diet_one_pot": (
            "The dishes must be possible to make in one pot, pan or baking tray, so there is "
            "little washing up."
        ),
        "diet_extra_veg": (
            "The dishes must have extra vegetables: at least two kinds of vegetables in each dish."
        ),
        "spice_none": "The food must not be spicy: no chilli, no hot spices and no hot curry.",
        "spice_mild": (
            "The food may have a little spice, but only mild: think of a mild curry or "
            "paprika, and almost no chilli."
        ),
        "spice_medium": (
            "The food may be medium spicy: a clear taste of chilli or curry, but not burning."
        ),
        "spice_hot": "The food may be hot: use plenty of chilli and hot spices.",
        "spice_very_hot": "The food may be very hot: use lots of chilli and strong spices.",
        "spice_kids": (
            "There are children: use chilli and the hot spices so they can be added at the "
            "table, and keep the dish itself mild."
        ),
        "diet_not_vegetarian": "not vegetarian ({word})",
        "diet_not_vegan": "not vegan ({word})",
        "diet_has_pork": "contains pork ({word})",
        "diet_has_gluten": "not gluten free ({word})",
        "diet_has_lactose": "not lactose free ({word})",
        "progress_market": "The chef is cooking: finding stores and offers",
        "progress_ai": "{text} (answer no. {n})",
        "cancelled": "{chef} has stopped. The old menu is unchanged.",
        "step_stores": "finding stores within {radius} km",
        "step_offers": "fetching this week's offers from {stores} stores",
        "step_ask_first": "asking the AI for {asked} dishes",
        "step_ask": "asking the AI for {asked} more dishes – has {have} of {want}",
        "step_got": "has {have} of {want} dishes",
        "step_got_rejected": "has {have} of {want} dishes ({rejected} left out)",
        "step_prices": "finding prices for {items} items for {dishes} dishes",
        "step_cheapest": "picking the {n} cheapest of {total} dishes",
        "step_list": "writing the shopping list",
        "step_home": "picking the {n} of {total} dishes that use the most of what you have",
        "step_ask_saving_first": "asking the AI for {asked} suggestions",
        "step_ask_saving": "asking the AI for {asked} more suggestions – has {have} of {want}",
        "step_got_saving": "has {have} of {want} suggestions",
        "step_saving_one": "saving mode picks the cheapest for 1 dish",
        "step_saving_many": "saving mode picks the {count} cheapest",
        "prompt_like_items": (
            "We like these things, so use them often in this week's dishes (not in all of them): "
            "{items}."
        ),
        "prompt_always": "Use these things in every dish where they fit naturally: {items}.",
        "prompt_seasoning_light": (
            "Keep the seasoning mild and simple: salt, pepper and a few herbs. This is about "
            "flavour, not chilli; how hot the food may be is stated separately."
        ),
        "prompt_seasoning_rich": (
            "Season the food well: plenty of spices, herbs, garlic and flavour boosters. This is "
            "about flavour, not chilli; how hot the food may be is stated separately."
        ),
        "prompt_seasoning_bold": (
            "The food should be richly spiced and full of flavour: lots of spices, herbs, garlic, "
            "ginger, citrus and umami. This is about flavour, not chilli; how hot the food may be "
            "is stated separately."
        ),
        "favorite_exists": "'{name}' is already on the list of things you like",
        "favorite_missing": "'{name}' is not on the list of things you like",
        "favorite_avoided": "'{name}' is on the list of things you do not want. Remove it first.",
        "prompt_avoid_items": (
            "Never use these things, not even as garnish or in the sauce: {items}."
        ),
        "rest_note": (
            "{amount} {item} is left over and goes to the pantry, so the next menu uses it first"
        ),
        "skip_dates_note": "No dinner from MenuMate on {days} (days without dinner)",
        "no_days_this_week": "No chosen days are left this week. Choose «From next Monday»",
        "skip_dates_all": "Every day of the menu is set as a day without dinner",
        "steps_missing_note": (
            "{dish}: the method mentions {items}, which is not in the ingredients"
        ),
        "prompt_cold_none": "All dishes must be a hot dinner. No cold food.",
        "prompt_cold_max": (
            "At most {n} of the dishes may be cold food (e.g. open sandwiches or a cold salad)."
            " The rest must be a hot dinner."
        ),
        "rej_too_cold": "too many cold dishes",
        "prompt_soft_avoid": (
            "Preferably do not use: {items}. They were in dishes someone in the household did not"
            " like."
        ),
        "rej_avoid": "contains {item}, which you do not want",
        # --- allergies, freezer, packed lunches and guests ---
        "allergy_guest": "a guest",
        "allergy_stop": "{dish} contains something that isn't tolerated: {items}",
        "freezer_used": (
            "One of the extra meals of {dish} has already been eaten or put on a day. "
            "Remove it from the day first"
        ),
        "freezer_unknown": "That meal is no longer in the freezer",
        "week_unknown": "The saved week no longer exists",
        "week_empty": "There are no dishes on the menu to save",
        "week_long": "A saved week can have {n} dishes at most",
        "weeks_full": "{n} weeks can be saved at most. Delete one first",
        "week_name": "Week {n}",
        "week_no_room": "There are no free days to put the saved week on",
        "week_offers": "⭐ {name}: {n} items on offer",
        "week_left": "There was no room for: {dishes}",
        "freezer_empty": "There are no meals left of that dish",
        "freezer_same_day": "The dish was made that day. Choose a later day",
        "frozen_note": "Ready-made from the freezer, made on {day}. Just heat it",
        "frozen_thaw": "{dish} (ready-made)",
        "batch_theme": "a stew, sauce, soup or bake that freezes and reheats well",
        "lunch_days": "Choose 1-{n} days from today onwards",
        "party_guests": "Enter how many guests are coming (1-{n})",
        "party_exists": "Guests are already planned that day. Cancel first",
        "guest_unknown": "There is no guest card for {name}",
        "guest_name": "Enter the guest's name",
        "guest_exists": "{name} already has a guest card",
        "guests_full": "{n} guest cards can be saved at most. Delete one first",
        "guest_had": "{names} had {dish} on {day}",
        "guest_avoid": "{dish} contains {item}, which {names} doesn't like",
        "party_none": "No guests are planned that day",
        "party_no_dish": "There is no dish to keep that day",
        "party_dish": "Guest dinner",
        "party_failed": "The chef couldn't come up with a dish for the guests. Try again",
        "party_no_drinks": "BarMate didn't answer, so drinks are not on the list",
        "party_no_safe_drinks": "BarMate has no drinks that everyone can have",
        "backup_has": "People: {persons}, own recipes: {recipes}, items in stock: {items}",
        "mate_start": "Start at {time}",
        "mate_guests": "Guests: {guests} {time}",
        "mate_receipt": "Receipt {store}",
        "mate_failed": "{app} could not save it. Try again.",
        "mate_thaw": "Take {items} out of the freezer",
        "mate_cake": "Time for cake, or their favourite dinner?",
        "mate_recipe": "Recipe",
        "mate_pantry": "In stock",
        "mate_expires": "Use up {name}",
        "mate_reading": "MenuMate is reading the receipt. It will be under Economy in a moment.",
        "mate_week": "Tell us every Sunday what we spent and saved on food",
        "mate_saved": "Saved on offers",
        "mate_rescued": "Food saved from the bin",
        "mate_away_one": "The meal plan is paused: 1 evening is off the menu and the shopping list",
        "mate_away": "The meal plan is paused: {n} evenings are off the menu and the shopping list",
        "mate_away_none": "The meal plan is paused while you are away",
        "mate_back": "The meal plan is running again",
        "share_people": "people",
        "share_ingredients": "Ingredients",
        "share_steps": "Method",
        "share_source": "Open the original recipe",
        "share_footer": "Shared from MenuMate. The link works for a week.",
        "party_wish": (
            "Guests are coming ({guests}), so make something a little festive that is easy to "
            "make for many, and where most can be prepared ahead."
        ),
        "side_failed": "The chef couldn't come up with anything usable: {detail}",
        "side_lunch": (
            "Suggest {count} different packed lunches. They must be eaten cold from a lunch box "
            "with an ice pack, be easy to pack and filling. No reheating and no raw meat, raw "
            "fish or raw egg."
        ),
        "side_lunch_context": (
            "The dinner the evening before. Feel free to build the lunch on it, so a little extra "
            "is cooked in the evening and cooled quickly. List the full amount for the lunch in "
            "the ingredients:"
        ),
        "side_starter": "Suggest {count} starter for a meal with guests. Small portions.",
        "side_starter_context": "It must go with the rest of the menu:",
        "side_dessert": "Suggest {count} dessert for a meal with guests.",
        "side_dessert_context": "It must go with the rest of the menu:",
        "side_stock": "We have this at home, so feel free to use it: {items}.",
        "rej_allergy": "contains {word}, and someone in the household can't have {item}",
        "prompt_allergy": (
            "ALLERGY, more important than anything else: No dish may contain anything with: "
            "{items}. That includes sauces, marinades, stock, ready-made products, sides and "
            "garnish. If you use a safe substitute, write the full product every time, e.g. "
            '"gluten-free pasta", "oat cream" or "lactose-free milk".'
        ),
        "avoid_exists": "'{name}' is already on the list of things you do not want",
        "avoid_missing": "'{name}' is not on the list of things you do not want",
        "milk_note": "{day}: {dish} uses {recipe}, but you usually use {usual}",
        "no_milk_chosen": "First choose which milk you usually use",
        "milk_not_in_dish": "{recipe} is not in the dish that day",
        "use_up_wish": (
            "The whole menu must be made from what we have at home. Buy as little as possible: at "
            "most two or three cheap things per dish, and preferably none. Use different things in "
            "each dish, so as much as possible is used up."
        ),
        "use_up_empty": "There is nothing in the pantry to make a menu from. Enter it first",
        "use_up_used": "♻️ The menu uses {n} of the {total} things you have at home.",
        "use_up_buy": "You only need to buy {n} items.",
        "use_up_buy_one": "You only need to buy 1 item.",
        "use_up_buy_none": "You don't need to buy anything.",
        "leftovers_wish": (
            "One of the dishes is made as a double portion, so the leftovers can be eaten the "
            "next day. Make at least one dish that is good as leftovers and can be reheated, "
            "such as a stew or lasagne."
        ),
        "not_generating": "No menu is being made right now",
        "preferences_prompt": "We always buy these versions, so use them in the recipes: {items}.",
        "next_wishes_prompt": "Requests for this menu only: {wishes}",
        "staple_exists": "'{name}' is already a staple",
        "not_a_staple": "'{name}' is not a staple",
        "pantry_amount": "Give an amount, a change or something else to update",
        "pantry_no_amount": "'{name}' has no amount in the pantry. Give an amount and a unit.",
        "pantry_other_unit_change": (
            "'{name}' cannot be changed by {unit}. Use the same kind of unit."
        ),
        "no_such_store": "Unknown store '{store}'. Stores: {known}",
        "not_cooked_yet": "{day} is not marked as cooked",
        "cooked_used": "Used from the pantry: {items}",
        "preference_missing": "'{name}' is not one of your preferred items",
        "busy": "A menu is already being made. Wait a moment.",
        "no_ai": (
            "There is no AI task to use. Choose one under Settings → Devices & services → "
            "MenuMate → Configure → AI and staples ({err})"
        ),
        "ai_error": "The AI task failed: {err}",
        "unexpected": "Something unexpected went wrong in MenuMate: {err}. See the log",
        "ai_cut_short_one": "The AI stopped on the way, so the menu is the one dish it made",
        "ai_cut_short": "The AI stopped on the way, so the menu is made from its {n} dishes",
        "ai_down": "{name} does not answer. Check that the computer with the AI is on",
        "ai_spare_log": "The AI does not answer, so the backup takes over",
        "ai_spare_note": "Your usual AI did not answer, so the backup AI helped make the menu",
        "timer_done": "Time is up",
        "timer_done_text": "The kitchen timer is ringing",
        "timer_full": "At most {n} timers can run",
        "vote_title": "Vote on this week's dishes",
        "vote_unknown": "The dish is no longer among the day's suggestions",
        "vote_closed": "The menu is approved, so voting is closed",
        "offer_search_failed": "The offers could not be fetched right now",
        "barmate_missing": "BarMate is not available right now",
        "bottle_no_dinner": "There is no dinner on that day",
        "bottle_taken": "A bottle has already been chosen for that day. Undo it first",
        "barcode_bad": "That is not a valid barcode",
        "bargain_title": "Unusually cheap right now",
        "bargain_line": "{name}: {price} at {store} ({percent}% below the regular price)",
        "report_title": "The week in food",
        "report_spent": "Spent on food: {amount} kr.",
        "report_saved": "Saved on offers: approx. {amount} kr.",
        "report_meals": "Dinners cooked: {n}",
        "report_rescued": "Rescued from the bin: {items}",
        "report_thrown": "Thrown out: approx. {amount} kr.",
        "limit_title": "Keep an eye on the shopping",
        "limit_near": "{name}: you have spent {amount} kr. of the {limit} kr. a month",
        "limit_over": "{name}: the limit of {limit} kr. is reached. You have spent {amount} kr.",
        "ai_empty": "The AI task gave no answer",
        "no_menu_to_change": "There is no menu to change yet",
        "no_such_day": "There is no dish on {day}. Days on the menu: {known}",
        "minutes_range": "The time must be between 5 and 240 minutes",
        "swap_leftovers": "A leftovers day cannot be moved. Move the day it is cooked.",
        "swap_done": "The dish on {day} is cooked or the day has passed, so it cannot be moved",
        "no_such_alternative": "{dish} is not one of the other suggestions. They are: {known}",
        "action_approve": "Approve",
        "receipt_read_failed": "The AI could not read the receipt: {err}",
        "receipt_unreadable": (
            "The AI found no total in the picture. Try a sharper picture, or type the amount"
            " yourself."
        ),
        "receipt_from_photo": "Read from a picture",
        "receipt_step_read": "The AI is reading the picture …",
        "receipt_step_sort_one": "The amount is saved. The AI is working out what the line is …",
        "receipt_step_sort": "The amount is saved. The AI is working out what the {n} lines are …",
        "receipt_done": (
            "The receipt is read: {items} items, {stored} put in the pantry, {learned} prices"
            " remembered for estimates."
        ),
        "receipt_unsorted": "The amount is saved, but the AI could not tell what the items are.",
        "receipt_needs_date": "The date could not be read, so please enter it.",
        "receipt_duplicate": "That receipt is already saved, so it does not count twice.",
        "receipt_stopped": "Reading the receipt was interrupted. Try again.",
        "receipt_unknown_lines_one": "1 line was not recognised. Tap the receipt to correct it.",
        "receipt_unknown_lines": "{n} lines were not recognised. Tap the receipt to correct them.",
        "receipt_line_unknown": "The line is not on the receipt",
        "receipt_line_amount": "Write the amount as e.g. 200 g, 1.5 l or 3 stk",
        "receipt_future": "The date cannot be in the future",
        "clear_none": "Nothing is ticked",
        "line_not_food": "That line cannot be in the pantry. Correct "
        "the name, amount or category first",
        "line_already_there": "What you bought is already there: {item}",
        "have_some": "some",
        "nothing_to_undo": "No dish has been removed that can come back",
        "day_taken": "There is already a dish on that day",
        "check_unknown": "That cannot be fixed that way. Try checking again",
        "check_no_store": "unknown shop",
        "check_duplicate": "The receipt from {store} for {amount} seems to be saved twice.",
        "check_date": "The receipt from {store} for {amount} has no date. Write it under Receipts.",
        "check_sum_over": "The lines on the receipt from {store} on {day} add "
        "up to {lines}, but the "
        "total is {amount}.",
        "check_sum_under": "The lines on the receipt from {store} on {day} "
        "only add up to {lines} of "
        "{amount}. Items are probably missing.",
        "check_link": "{name} ({amount}, ticked {day}) counts as an estimate, "
        "but is probably on the "
        "receipt from {receipt_store} on {receipt_day}.",
        "check_estimate": "{name} ({amount}, ticked {day}) counts as an "
        "estimate and has no receipt.",
        "check_gone": "{item} was bought, but is not in the pantry, and no dish has used it.",
        "check_list": "The pantry or the menu has changed since the shopping list was made.",
        "check_do_remove": "Remove",
        "check_do_keep": "Keep",
        "check_do_set": "Use the sum of the lines",
        "check_do_link": "Belongs to the receipt",
        "check_do_used": "It is used",
        "check_do_back": "Put in the pantry",
        "check_do_recalc": "Recalculate the list",
        "clear_failed": "The items could not be deleted on your own list. Try again a little later",
        "budget_near": "The food budget is nearly spent",
        "budget_near_text": "{amount} kr. of {budget} kr. is left. "
        "That is about {day} kr. a day for the rest of the month.",
        "budget_spent": "The food budget is spent",
        "budget_spent_text": "You have spent {amount} kr. more than the budget of {budget} kr. "
        "Days left in the month: {days}.",
        "budget_over": "Note: the list is about {amount} kr. over what is left of the budget",
        "busy_note": "{day}: {event} in the calendar, so the dish takes at most {minutes} min.",
        "action_swap_priciest": "Swap priciest dish",
        "notify_approved_title": "The menu is approved",
        "notify_approved": "The items are on the shopping list (about {total} kr.)",
        "notify_swapped_title": "{old} was swapped for {new}",
        "guests_range": "The number of guests must be between 0 and 20",
        "leftovers_of_leftovers": "That day is itself a leftovers day. Pick the day it is cooked.",
        "leftovers_no_next_day": "There is no next day on the menu to get the leftovers",
        "leftovers_next_has_leftovers": (
            "The next day is cooked with leftovers for the day after. Turn those off first."
        ),
        "leftovers_name": "Leftovers: {dish}",
        "leftovers_note": "Leftovers from {day}",
        "leftovers_cook_double": "Make enough for tomorrow",
        "notify_ready_title": "This week's menu is ready",
        "phone_action_failed": "MenuMate could not do that",
        "notify_failed_title": "This week's menu could not be made",
        "notify_failed": "MenuMate could not make the menu: {err}",
        "retry_at": "Trying again at {time}",
        "notify_total": "Shopping approx. {total} kr.",
        "guests_nobody": "Then nobody would eat that day. Mark fewer as away, or add guests.",
        "not_on_menu": "'{name}' is not on the menu. Dishes: {known}",
        "say_which": "Say which dishes or days to swap",
        "no_dish_to_rate": "There is no dish to rate yet",
        "unknown_person": "Do not know '{name}'. People: {known}",
        "only_dislike_people": "Only 'dislike' can be tied to people",
        "not_set_up": "MenuMate is not set up",
        "need_unit": "Give a unit (for example kg, g, l, pcs) together with the amount",
        "not_in_pantry": "'{name}' is not in the pantry",
        "item_needs_name": "The item needs a name",
        "need_town": "Enter a town or postcode in the settings",
        "rej_unreadable_ingredient": "cannot read the ingredient '{text}'",
        "rej_unknown_ingredient": "ingredient has an unknown format",
        "rej_no_ingredient_name": "ingredient without a name",
        "rej_no_amount": "the ingredient '{name}' has no amount",
        "rej_unknown_unit": "unknown unit '{unit}' for '{name}'",
        "rej_no_danish_name": "the ingredient '{name}' has no Danish name (name_da)",
        "rej_unknown_dish": "dish has an unknown format",
        "rej_no_name": "the dish has no usable name",
        "rej_no_time": "has no cooking time",
        "rej_too_slow": "takes {minutes} min, more than the {limit} min allowed",
        "rej_no_ingredients": "has no ingredients",
        "rej_bad_ingredients": "too many ingredients could not be read: {problems}",
        "rej_no_steps": "has no method",
        "rej_title_mismatch": "the name mentions {words}, but it is not among the ingredients",
        "own_used_one": "1 of your own recipes is on the menu.",
        "own_used": "{n} of your own recipes are on the menu.",
        "paid_unknown": "The item is not on the menu's shopping list",
        "paid_positive": "The price must be above 0",
        "recipe_parse": "The ingredients could not be read. Write one per line, e.g. “400 g pasta”",
        "recipe_unknown": "There is no own recipe called “{name}”",
        "recipe_not_binned": "The recipe is no longer in the bin",
        "recipe_restored": "restored",
        "recipe_from_file": "from file",
        "recipe_file_bad": "The file is not a file with recipes from MenuMate",
        "picture_bad": "The picture cannot be used. Choose a photo or a JPG, PNG or WebP picture",
        "picture_failed": "The picture could not be saved: {err}",
        "upload_big": "The file is too big. It can be at most {mb} MB",
        "recipe_exists": "There is already an own recipe called “{name}”",
        "recipe_full": "There can be at most {n} own recipes",
        "recipe_saved": "“{name}” is saved as an own recipe",
        "recipe_line": "The line “{line}” could not be read. Write e.g. “400 g flour”",
        "recipe_busy": "A recipe is already being read. Wait until it is done",
        "recipe_reading": "Reading the recipe …",
        "recipe_reading_ai": "The AI is reading the text of the page. It can take a few minutes",
        "recipe_ready": "“{name}” is ready for you to look through",
        "recipe_stopped": "The reading was interrupted. Try again",
        "recipe_ai_failed": "The AI could not read the picture: {err}",
        "recipe_unreadable": "There was no recipe to read. Try a sharper picture, "
        "or write it yourself",
        "recipe_bad_link": "The link cannot be used. It must be to an ordinary web page",
        "recipe_page_failed": "The page could not be fetched ({err}). Take a screenshot, "
        "or write it yourself",
        "extra_unknown": "That recipe is no longer on any day",
        "week_changed": "Check recipes and free days. Nothing added.",
        "extra_day": "Choose a day from today and at most {n} days ahead",
        "extra_people": "Write a number between 1 and {n}",
        "extra_item": "“{name}” is not one of the items for the recipe",
        "start_title": "Tonight: {dish}",
        "start_body": "Start at {start} to eat at {eat}. The dish takes about {minutes} min.",
        "start_body_late": "Start now to eat at {eat}. The dish takes about {minutes} min.",
        "dinner_time_bad": "Write the dinner time as HH:MM, e.g. 18:00",
        "rej_duplicate": "the same dish is already chosen",
        "rej_blocked": "blocked",
        # --- economy, easy evening and pantry ---
        "receipt_amount": "Enter an amount above 0",
        "receipt_unknown": "The receipt does not exist (maybe it was already deleted)",
        "easy_no_day": "There is no dish today or later on the menu",
        "easy_cooked": "The dish is already cooked. Undo 'Cooked' first if it should change",
        "easy_leftovers": "That is a leftovers day. Choose the day with the big dish instead",
        # --- thawing, fridge and cook ---
        "thaw_title": "Take out of the freezer",
        "thaw_body": (
            "{items} for {day}: {dish}. Put it in a bowl in the fridge; it takes about {time}."
        ),
        "thaw_late": (
            "{items} for {day}: {dish}. It takes about {time} in the fridge and may be too late. "
            "Put it in a sealed bag in cold water, change the water every half hour, and cook it "
            "right away, or swap days."
        ),
        "thaw_tomorrow": "tomorrow",
        "thaw_hours": "{n} hours",
        "thaw_days": "{n} days",
        "cooks_off": 'Turn on "Who cooks" first',
        "cook_line": "{name} is cooking.",
        "fridge_empty": "Write what you have, or add something to the pantry first",
        "fridge_empty_freezer": "Nothing is marked as frozen. Press ❄️ on the Pantry tab first",
        "fridge_also": "In the cupboard we also have: {items}.",
        "fridge_none": "There is no dish from the fridge right now",
        "fridge_failed": "Could not come up with a dish: {detail}",
        "fridge_wish": (
            "The dishes are suggestions for a single dinner today, made from what is in the house. "
            "Use as few other items as possible, preferably only things most people always have, "
            "such as oil, salt and spices. You do not have to use everything."
        ),
        # --- price checks and review ---
        "check_conflict": (
            "The leaflet says {leaflet} kr., but {store} says {price} kr. The store's price is used"
        ),
        "check_fake": (
            "The offer is not the cheapest: {name} costs {price} kr./{unit} without one ({store})"
        ),
        "check_elsewhere": "About {amount} kr. cheaper at {store}",
        "step_review": "reading through {items} items on the list",
        "review_empty": "There are no items on the list to review",
        "review_unreadable": "The AI's answer could not be read. Try again",
        "instead_of": "instead of {item}",
        "review_gone": "The suggestion no longer exists",
        "review_no_swap": "{item} has not been swapped",
        "review_intro": (
            "Here is the shopping list for this week's dinners. Each line has the ingredient (in "
            "Danish), the amount, the product chosen in the store and the dishes it is used in:"
        ),
        "review_intro_own": (
            "Here is the family's shopping list. Each line has the item (in Danish), the amount "
            "and the product chosen in the store:"
        ),
        "review_own": (
            "Items without a dish were written by the family. Only swap them when it is nearly "
            'the same (e.g. the same item of another brand), and fix misspellings with "search".'
        ),
        "review_line": "- {item} | {amount} | chosen: {product} | for: {d}",
        "review_no_product": "none found",
        "review_diets": "The food must follow: {diets}.",
        "review_rules": (
            "Review the list, and only suggest changes you are sure of. Write items in Danish:\n"
            '- "wrong": the chosen product is not what the recipe means (e.g. a marinated one).\n'
            '- "same": the item is the same as another on the list; put that name in "to".\n'
            '- "search": no product found; put a common Danish store name in "to".\n'
            '- "cheaper": another item that is usually cheaper and works just as well in all the '
            'dishes; put it in "to".\n'
            "Piskefløde and madlavningsfløde are two different items and must never be swapped. "
            "Never write prices. If nothing needs changing, answer with an empty list.\n"
            'Answer only with JSON: {{"suggestions": [{{"type": "cheaper", "item": '
            '"forårsløg", "to": "porre", "reason": "short reason in English"}}]}}'
        ),
        "easy_wish": (
            "Easy evening: a quick, simple dish of at most {minutes} minutes with few steps and "
            "few pans. Preferably use what is in the pantry, so little needs to be bought"
        ),
        "expired_on": "expired {date}",
        "expires_today": "expires today",
        "expires_tomorrow": "expires tomorrow",
        "expires_in": "expires in {days} days",
        "expiry_title_one": "MenuMate: 1 pantry item should be used soon",
        "expiry_title": "MenuMate: {n} pantry items should be used soon",
        "stock_title": "Do you still have this in the pantry?",
        "stock_more": "… and {n} more. See the rest on the card under Pantry",
        "stock_yes": "Yes, still here",
        "stock_all": "Yes, all of it",
        "stock_gone": "No, it is used",
        "stock_later": "Ask in a week",
        "reset_what": "Choose what to reset: dishes, prices or economy",
        "history_order": "The start date must be before the end date",
        "history_span": "Choose at most a year at a time",
        "approx_price": "approx. {price} kr.",
        "offer_until": "offer until {date}",
        "offer_today": "offer ends today",
        "offer_tomorrow": "offer ends tomorrow",
        "offer_ended": "offer ended {date}",
        "offer_short": "offer until {date}",
        "store_list_name": "Shopping {store}",
        "voice_title": "The chef answers",
        "voice_failed": "That went wrong. Try again.",
        "voice_nothing": "I did not understand. Say “chef, what can I say” for examples.",
        "voice_unknown": "I did not understand this: {text}.",
        "voice_thinking": "{chef} is thinking about it. The answer comes as a message.",
        "voice_slow": "{chef} is on it. It takes a little while.",
        "voice_help": (
            "You can say several things at once, e.g.: Put milk and coffee on the list, we "
            "have used the butter, and we are eating out on Friday. You can also ask: What's "
            "for dinner tomorrow, what do we need to buy, or do we have eggs at home."
        ),
        "voice_and": "and",
        "voice_in": "in",
        "voice_more": "{n} more",
        "voice_today": "today",
        "voice_tomorrow": "tomorrow",
        "voice_on_day": "on {day}",
        "voice_dish": "It is {dish} {day}.",
        "voice_leftovers": "There are leftovers {day}: {dish}.",
        "voice_no_dish": "There is no dish {day}.",
        "voice_next_dish": "There is no dish {day}. The next is {dish} {next}.",
        "voice_no_menu": "There is no menu yet.",
        "voice_out": "You are eating out {day}.",
        "voice_start": "Start cooking at {time}.",
        "voice_takes": "{dish} takes {minutes} minutes.",
        "voice_recipe": "For {dish} you need: {items}.",
        "voice_list": "On the list: {items}.",
        "voice_list_empty": "Nothing is missing on the list.",
        "voice_stock": "You have {items}.",
        "voice_stock_empty": "There is nothing in the pantry.",
        "voice_have": "Yes, you have {items}.",
        "voice_have_not": "The pantry does not have {items}.",
        "voice_expiring": "Use {items} first.",
        "voice_expiring_none": "Nothing is urgent.",
        "voice_menu_cost": "The groceries for the menu cost about {amount} kroner.",
        "voice_menu_guess": "Some of it is an estimate.",
        "voice_menu_left": "You still need to buy for about {amount} kroner.",
        "voice_spent": "You have spent {amount} kroner on food this month.",
        "voice_left": "There are {amount} kroner left of the budget.",
        "voice_cook": "{name} is cooking {day}.",
        "voice_cook_none": "Nobody is chosen to cook {day}.",
        "voice_added": "{items} are on the list.",
        "voice_added_one": "{items} is on the list.",
        "voice_removed": "{items} are off the list.",
        "voice_removed_one": "{items} is off the list.",
        "voice_not_listed": "{items} were not on the list.",
        "voice_not_listed_one": "{items} was not on the list.",
        "voice_stocked": "{items} are in the pantry.",
        "voice_stocked_one": "{items} is in the pantry.",
        "voice_frozen": "{items} are in the freezer.",
        "voice_frozen_one": "{items} is in the freezer.",
        "voice_bought": "{items} are bought.",
        "voice_bought_one": "{items} is bought.",
        "voice_used": "{items} are taken from the pantry.",
        "voice_used_one": "{items} is taken from the pantry.",
        "voice_not_stocked": "{items} were not in the pantry.",
        "voice_not_stocked_one": "{items} was not in the pantry.",
        "voice_still": "Good, {items} are still there.",
        "voice_still_one": "Good, {items} is still there.",
        "voice_recalculated": "The shopping list is recalculated.",
        "voice_placed": "The items are placed: {items}.",
        "voice_rema_one": "1 item was sent to the REMA app.",
        "voice_rema": "{n} items were sent to the REMA app.",
        "voice_cooked": "Enjoy. The items are taken from the pantry.",
        "voice_skipped": "The dish {day} is skipped.",
        "voice_eat_out": "Noted: you are eating out {day}.",
        "voice_eat_in": "Noted: you are eating at home {day}.",
        "voice_guests": "There will be food for {n} more {day}.",
        "voice_away": "{names} will not be eating {day}.",
        "voice_swapped": "The dishes {a} and {b} have swapped places.",
        "voice_double": "Enough will be made for the day after.",
        "voice_stopped": "{chef} has stopped.",
        "voice_approved": "The menu is approved.",
        "voice_rated": "Thanks, noted about {dish}.",
        "voice_avoid": "{items} will not be used any more.",
        "voice_avoid_one": "{items} will not be used any more.",
        "voice_favorite": "{items} will be used more often.",
        "voice_favorite_one": "{items} will be used more often.",
        "voice_wish": "Saved for the next menu: {text}.",
        "voice_timer": "The timer is running: {minutes} minutes.",
        "voice_timer_one": "The timer is running: 1 minute.",
        "voice_timer_stopped": "The kitchen timers are stopped.",
    },
}


def msg(lang: str, key: str, **values: Any) -> str:
    """Teksten på det valgte sprog. Mangler den, bruges dansk, og ellers selve nøglen."""
    table = MESSAGES.get(lang) or MESSAGES[DEFAULT_LANGUAGE]
    if values.get("n") == 1 and f"{key}_one" in table:
        key += "_one"  # "1 vare", ikke "1 varer"
    text = table.get(key) or MESSAGES[DEFAULT_LANGUAGE].get(key) or key
    try:
        return text.format(**values) if values else text.replace("{{", "{").replace("}}", "}")
    except (KeyError, IndexError):
        return text
