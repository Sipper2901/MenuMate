# MenuMate

*[English version](README.en.md)*

MenuMate laver ugens aftensmad til jeres husstand i Home Assistant, regner portionerne ud
for hver enkelt i familien og sætter varerne på en indkøbsliste – gerne dem, der er på
tilbud i butikkerne i nærheden.

> **Status: tidlig version (0.1).** Virker i testmiljø, men er endnu ikke prøvet i hverdagen.
> Se [Begrænsninger](#begrænsninger).

## Hvad den kan

- **Hele husstanden:** navn, køn og alder på alle. Portionerne regnes ud fra det – et
  barn på 7 spiser mindre end en voksen mand. Børns alder tæller automatisk op hvert år.
- **Menu til en uge:** vælg hvor mange aftensmåltider, og hvor lang tid en ret højst må tage
  (fx 15, 30 eller 45 minutter). Hver ret har opskrift og tid.
- **Tilbud i nærheden:** angiv en by eller et postnummer og hvor langt væk (i km) der skal
  kigges. Tilbud hentes fra de kæder, der har en butik inden for radius.
- **Bedøm retten bagefter:** *Hit*, *Ganske fin* eller *Kan ikke lide* – og hvem der ikke
  kunne lide den. Retter, I ikke bryder jer om, kommer ikke igen i en periode (eller aldrig).
- **Gentagelser:** vælg hvor mange uger der skal gå, før samme ret må komme igen.
- **Lager:** skriv, hvad I har, så bruges det først og står ikke på indkøbslisten.
- **Indkøbsliste** som almindelig Home Assistant-todoliste med kæde, skønnet pris og
  hvor længe tilbuddet gælder. Den kan krydses af og udvides med egne varer.
- **Hver søndag** laves en ny menu automatisk (tid og ugedag kan ændres eller slås fra).
- Alt kører i Home Assistant. AI-delen bruger Home Assistants **AI-opgave**, så den kan
  være en lokal model (fx Ollama) – ingen sky nødvendig.

## Sådan virker det

1. Home Assistants AI-opgave foreslår retter og skriver opskrifter (på dansk).
2. Selve regnearbejdet laves af almindelig kode, ikke af AI'en: portioner, tidsgrænse,
   gentagelsesregler, matchning af varer mod tilbud, lager og indkøbsliste.
3. Tilbudsdata kommer fra eTilbudsavis' officielle, åbne MCP-tjeneste
   (`https://etilbudsavis.dk/mcp`, ingen login). MenuMate regner selv kilopris eller literpris
   ud for hvert tilbud og kontrollerer den mod kildens egen.

## Installation

Via [HACS](https://hacs.xyz/):

1. HACS → ⋮ → *Brugerdefinerede repositories* → indsæt adressen på dette repo, kategori *Integration*.
2. Hent **MenuMate** og genstart Home Assistant.
3. *Indstillinger → Enheder & tjenester → Tilføj integration → MenuMate*.
4. Du skal have en AI-opgave (*AI Task*) sat op i Home Assistant, fx med Ollama. Under
   *Konfigurér → AI og basisvarer* kan du vælge, hvilken en MenuMate skal bruge.

Under opsætningen angiver du den første person samt by/postnummer og radius. Resten (flere
personer, antal retter, tidsgrænse, gentagelser, butiksindstillinger, ugentlig tid) finder du
under *Konfigurér* på integrationen. Lageret ændrer du med handlingerne herunder. Skriver du ingen by, bruges Home Assistants hjemmeposition.

## Brug

| Entitet | Hvad |
| --- | --- |
| `sensor` Ugens menu | Antal retter. Attributterne har alle retter, opskrifter, kæder og husstandens portioner |
| `sensor` Dagens ret | Dagens ret med mængder til jer og fremgangsmåde |
| `sensor` Skønnet pris | Pris for de varer, der er fundet på tilbud |
| `sensor` Lager | Hvad I har |
| `todo` Indkøbsliste | Varer, kæde, skønnet pris og tilbudsperiode |
| `button` Lav ugens menu | Laver en ny menu med det samme |

Et færdigt dashboard med to faner (madplan og test) ligger i
[`docs/dashboard.yaml`](docs/dashboard.yaml). Se [`docs/dashboard.md`](docs/dashboard.md) for
opsætning, entitets-id'er og en testguide.

### Handlinger

| Handling | Bruges til |
| --- | --- |
| `menumate.generate_plan` | Lav en ny menu. Valgfrit: `dinners`, `max_minutes`, `wishes`, `start_date` |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` eller `dislike`. Valgfrit `dish` (standard: dagens ret) og `disliked_by` (navne; tom = hele husstanden) |
| `menumate.add_pantry_item` | Læg noget på lageret (`name`, valgfrit `amount`, `unit`, `use_first`, `expires`) |
| `menumate.remove_pantry_item` | Fjern fra lageret |

Eksempel – Emil kunne ikke lide aftensmaden:

```yaml
action: menumate.rate_dish
data:
  verdict: dislike
  disliked_by:
    - Emil
```

## Hvad bliver sendt hvorhen

- **Til AI'en:** antal voksne og børn, børnenes alder, tidsgrænse, ønsker og hvilke retter der
  ikke må foreslås. **Aldrig** navne eller køn.
- **Til eTilbudsavis:** din by/postnummer (eller Home Assistants koordinater), radius og
  navne på de varer, der søges tilbud på.
- Menu, lager, bedømmelser og afkrydsninger gemmes lokalt i Home Assistant.

## Begrænsninger

- **Portionstabellen er en tilnærmelse** – en forenklet tabel over energibehov efter alder og
  køn, ikke de officielle nordiske anbefalinger (NNR 2023). Brug den som rettesnor.
- **Varematchning er et kvalificeret gæt.** MenuMate undgår hellere en vare end en forkert vare,
  men læs listen igennem inden du handler. Tilbud med flere varianter, "frit valg" og
  uklare mængder bliver sorteret fra eller markeret.
- Aldi indgår ikke i kilden. Kun dagligvarekæder med tilbud i eTilbudsavis.
- Der vælges den billigste vare pr. ingrediens, men der optimeres ikke for færrest mulige
  butikker.
- Opskrifterne er skrevet af en AI-model. Små lokale modeller kan lave fejl eller svare på
  det forkerte sprog. Kontrollér især tilberedningstider og kødets gennemstegning.
- MenuMate bruger eTilbudsavis' åbne MCP automatisk. Tjek vilkårene, før du bruger det
  i stor stil.

## Test og udvikling

```bash
pip install -r requirements_test.txt
python -m pytest tests -q
ruff check . && ruff format --check .
```

Tilbudskilden kan prøves uden Home Assistant:

```bash
python3 scripts/live_check.py --near "5000 Odense C" --radius 5          # kæder og tilbud
python3 scripts/live_check.py --near "5000 Odense C" --radius 5 --plan   # hel menu uden AI
```

Koden er delt i to: `custom_components/menumate/engine/` er ren Python uden Home
Assistant-afhængigheder (portioner, historik, planlægning, tilbud, indkøbsliste), og resten er
et tyndt Home Assistant-lag ovenpå.

Licens: [MIT](LICENSE).
