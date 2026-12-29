# Dashboard til MenuMate

Filen [`dashboard.yaml`](dashboard.yaml) er et færdigt dashboard med to faner. Det kræver
Home Assistant 2026.5 eller nyere, fordi det bruger kortet *shortcut* til knapperne.

> **Vil du have det flotte?** Fra version 0.2 følger et eget kort med: `type: custom:menumate-card` (fra 0.3 også med gæster pr. dag, indkøbslister pr. butik og lager).
> Det viser ugens retter med pris og tilbud, opskrifter, bedømmelser, *Byt ret* og indkøb i ét
> kort, uden at du skal rette entitets-id'er. Dashboardet her er stadig godt til test og status.
> Fra 0.7 kan kortet også stoppe kokken, vælge dage og stor ret med rester, tage imod ønsker til
> næste menu, markere retter som *Lavet* eller *Sprunget over*, rette antal på lageret med −/+,
> vise basisvarer og foretrukne varer og tilføje egne varer under hver butik.

## Vægskærm

Til en tablet i køkkenet: aftenens ret i stort format med nedtælling til, I skal i gang. Lav en
fane af typen *Panel (ét kort)*, og indsæt:

```yaml
type: custom:menumate-card
view: wall
```

Trykker du på *Kogetilstand*, fylder opskriften hele skærmen med ét trin ad gangen.

## Hvad er der på det?

**Fanen "Madplan"**

| Sektion | Indhold |
| --- | --- |
| Ugens menu | Retterne med ugedag, dato og tilberedningstid. Viser "laver menu …" mens AI'en arbejder, og en fejl hvis det gik galt. Knapper: *Lav ugens menu* og *Prøv med 3 retter* |
| Dagens ret | Mængder til jeres husstand og fremgangsmåde. Er der ingen ret i dag, står den næste. Under den: *Hit*, *Ganske fin* og *Kan ikke lide* |
| Indkøb | Indkøbslisten (kan afkrydses) og den skønnede pris |
| Lager | Det, der ligger på lageret, med mængde, holdbarhed og om det skal bruges først |

Bedømmelsesknapperne vises kun, når der er en ret i dag. *Kan ikke lide* gælder hele
husstanden og spørger først. Vil du kun registrere, at nogle ikke kunne lide retten, bruger du
handlingen `menumate.rate_dish` med `disliked_by` (se herunder).

**Fanen "Test og status"**

Husstanden med portionsstørrelser, hvilke butikker der indgår, om der laves en menu lige nu,
seneste fejl og versionen. Der er også en trin-for-trin-test og knapper til at lægge
kartofler på lager og fjerne dem igen.

## Sådan sætter du det op

1. Installér MenuMate og sæt integrationen op (se [README](../README.md)).
2. Find dine entitets-id'er under *Indstillinger → Enheder & tjenester → MenuMate*.
3. Åbn filen [`dashboard.yaml`](dashboard.yaml) og ret entitets-id'erne, hvis de ikke er
   standardnavnene (se næste afsnit).
4. *Indstillinger → Dashboards → Tilføj dashboard → Nyt dashboard fra bunden.* Giv det et navn,
   fx "MenuMate", og slå *Vis i sidepanelet* til.
5. Åbn det nye dashboard, tryk på blyanten (*Rediger*), tre prikker øverst til højre, og
   vælg *Rå konfigurationseditor*.
6. Slet det, der står, indsæt hele indholdet af `dashboard.yaml`, tryk *Gem*, og luk editoren.

Der kan også oprettes et dashboard, som styres fra en YAML-fil. Så skal filen registreres
under `lovelace: dashboards:` i `configuration.yaml`. Det er ikke nødvendigt for at bruge
dette dashboard.

## Entitets-id'erne

Filen bruger standardnavnene. Din Home Assistant kan have et præfiks, hvis enheden ligger i
et område. I en rigtig installation hed de fx `sensor.kokken_menumate_ugens_menu`. Brug søg
og erstat på disse seks, som optræder flere gange:

| I filen | Hvad |
| --- | --- |
| `sensor.menumate_ugens_menu` | Ugens menu |
| `sensor.menumate_dagens_ret` | Dagens ret |
| `sensor.menumate_lager` | Lager |
| `sensor.menumate_skonnet_pris_for_indkob` | Skønnet pris |
| `sensor.menumate_brugt_pa_mad_i_denne_maned` | Brugt på mad i denne måned (Økonomi-fanen) |
| `todo.menumate_indkobsliste` | Indkøbsliste |
| `button.menumate_lav_ugens_menu` | Knappen *Lav ugens menu* |

Entiteten `update.menumate` på fanen "Test og status" findes kun, hvis du har installeret
MenuMate via Marketplace. Ellers sletter du det kort.

## Bedømmelse for enkelte personer

Navnene i `disliked_by` skal være de samme som under *Konfigurér* i MenuMate. Vil du have en
knap for en bestemt person, kan du tilføje et kort som dette ved siden af de andre
bedømmelsesknapper (her "Emil"):

```yaml
- type: shortcut
  label: Kun Emil
  icon: mdi:account-child
  grid_options: {columns: 4}
  visibility:
    - condition: state
      entity: sensor.menumate_dagens_ret
      state_not: unknown
  tap_action:
    action: perform-action
    perform_action: menumate.rate_dish
    data:
      verdict: dislike
      disliked_by:
        - Emil
```

## Test trin for trin

Fanen "Test og status" har samme trin:

1. Tryk **Prøv med 3 retter** på fanen "Madplan". Med en lokal model (Ollama på en CPU) tager
   det et par minutter. Mens det kører, står der "MenuMate laver menuen …".
2. Tjek, at menuen, indkøbslisten og den skønnede pris er fyldt ud.
3. Starter menuen i dag, kan du trykke **Hit** på dagens ret. Starter den først i morgen
   (fx hvis du laver den i weekenden, så begynder den mandag), vises knapperne ikke endnu.
   Brug i stedet handlingen *MenuMate: Bedøm ret* under *Udviklerværktøjer → Handlinger*, og
   skriv retten i feltet *Ret*.
4. Tryk **Læg kartofler på lager**, og lav en ny menu. Kartoflerne skal bruges først og stå
   som "har hjemme" i stedet for på listen over varer, der skal købes.
5. Tryk **Fjern kartofler** for at rydde op.

## Hvad der er kontrolleret

- Alle skabeloner i dashboardet er kørt mod en rigtig Home Assistant med MenuMate, både uden
  menu og med en færdig menu (`tests/ha/test_dashboard_doc.py`).
- Alle knapper kalder handlinger, der findes, med data, som MenuMate accepterer. Det samme gælder
  bedømmelse, lager og "Prøv med 3 retter".
- Dashboardet er lagt ind i en rigtig Home Assistant 2026.12 og skabelonerne er renderet mod
  rigtige entiteter dér, men før der var lavet en menu. Selve skærmbilledet er ikke set, og
  rækkefølgen og størrelsen af kortene bør du kigge på selv.
