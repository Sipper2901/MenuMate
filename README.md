<p align="center"><img src="docs/logo-wide.svg" alt="MenuMate – madplan med tilbud" width="420"></p>

*[English version](README.en.md)*

MenuMate laver ugens aftensmad til jeres husstand i Home Assistant, regner portionerne ud
for hver enkelt i familien og sætter varerne på en indkøbsliste – gerne dem, der er på
tilbud i butikkerne i nærheden.

> **Status: tidlig version (0.2).** Virker i testmiljø, men er endnu ikke prøvet i hverdagen.
> Se [Begrænsninger](#begrænsninger).

## Hvad den kan

- **Hele husstanden:** navn, køn og alder på alle, og for hver person om vedkommende spiser som
  **voksen eller barn**. Portionerne regnes ud fra det – et barn på 7 spiser mindre end en
  voksen mand, og en teenager, du vælger som voksen, får mindst en voksenportion. Alderen
  tæller automatisk op hvert år.
- **Sparemodus (standard):** MenuMate bruger tilbuddene til at spare penge. AI'en laver
  dobbelt så mange retter, som der skal bruges, hver ret får en pris ud fra ugens tilbud, og de
  billigste vælges – dog ikke så mange af samme slags, at ugen bliver ensformig. Hver ret viser
  sin skønnede pris og hvilke varer, der er på tilbud. Sparemodus kan slås fra eller sættes til
  tre gange så mange retter (langsommere).
- **Antal butikker og faste butikker:** vælg, at du højst vil handle i fx 2 butikker. MenuMate
  vælger de kæder, der samlet har de billigste varer i ugens aviser, og holder hele
  indkøbslisten dér. Vælg desuden 1-2 **faste butikker**, som altid er med: AI'en får
  butikkens tilbud at bygge på, retter med varer derfra foretrækkes i sparemodus, deres tilbud
  vælges, hvis de højst er 20 % dyrere end den billigste vare, og der købes mindst to varer
  dér (hvis butikken har tilbud, der passer). Mangler det, står det som en note på menuen.
- **Kost og smag:** børnevenlig, fedtfattig, højt proteinindhold, kulhydratfattig, vegetarisk,
  vegansk, glutenfri, laktosefri, uden svinekød, én gryde og ekstra grønt. Hvor krydret maden må
  være: ikke krydret, mild, middel, stærk eller meget stærk. *Vegetarisk*, *vegansk* og
  *uden svinekød* kontrolleres også af MenuMate selv, så en ret med kød bliver afvist, selv om
  AI'en glemmer det.
- **Ret menuen til:** byt en eller flere retter ud med nye – med et ønske, hvis du vil
  (*"noget uden fisk"*). De øvrige dage rører vi ikke, de gamle retter foreslås ikke igen, og
  priser og indkøbsliste regnes om.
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
- **Eget kort** til dashboardet med ugens retter, priser, tilbud, opskrifter, bedømmelser og
  indkøb. Se [MenuMate-kortet](#menumate-kortet).
- **Hver søndag** laves en ny menu automatisk (tid og ugedag kan ændres eller slås fra).
- Alt kører i Home Assistant. AI-delen bruger Home Assistants **AI-opgave**, så den kan
  være en lokal model (fx Ollama) – ingen sky nødvendig.

## Sådan virker det

1. MenuMate henter ugens billige varer hos kæderne i nærheden og giver AI'en et udvalg som
   inspiration.
2. Home Assistants AI-opgave foreslår retter og skriver opskrifter (på dansk).
3. Selve regnearbejdet laves af almindelig kode, ikke af AI'en: portioner, tidsgrænse,
   kostkontrol, gentagelsesregler, matchning af varer mod tilbud, pris pr. ret, valg af de
   billigste retter, lager og indkøbsliste.
4. Tilbudsdata kommer fra eTilbudsavis' officielle, åbne MCP-tjeneste
   (`https://etilbudsavis.dk/mcp`, ingen login). MenuMate regner selv kilopris eller literpris
   ud for hvert tilbud og kontrollerer den mod kildens egen.

## Installation

<p align="center"><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Sipper2901&repository=MenuMate&category=integration"><img src="docs/add-to-home-assistant.svg" alt="Tilføj MenuMate til Home Assistant" width="340"></a></p>

Tryk på knappen ovenfor, så sættes det hele i gang i din egen Home Assistant. Det kræver
Home Assistant 2026.11 eller nyere, som har **Marketplace** indbygget. Du skal ikke selv taste
nogen adresse ind.

1. Tryk på knappen. Første gang spørger *My Home Assistant*, hvad adressen på din Home
   Assistant er (fx `http://homeassistant.local:8123`), og husker den bagefter.
2. Marketplace åbner og foreslår at tilføje **MenuMate**. Bekræft. Første gang vil
   Home Assistant have forbindelse til en GitHub-konto: du får en kode, som du taster ind på
   github.com. Din adgangskode kommer aldrig til Home Assistant.
3. Tryk **Download** og derefter **Genstart Home Assistant**.
4. *Indstillinger → Enheder & tjenester → Tilføj integration → MenuMate*. Der spørges kun om
   den første person, din by eller dit postnummer og hvor langt væk, der skal kigges efter
   tilbud.
5. Du skal have en **AI-opgave** (*AI Task*) i Home Assistant, fx med Ollama. Findes der kun én,
   bruger MenuMate den selv. Ellers vælger du den under *Konfigurér → AI og basisvarer*.
6. Tilføj kortet på et dashboard: *Tilføj kort → MenuMate*, og tryk *Lav menu*. Kortet følger
   med integrationen, så der er ingen ressource at tilføje.

**Virker knappen ikke?** Åbn *Indstillinger → Marketplace → Tilføj fra link*, skriv
`https://github.com/Sipper2901/MenuMate`, vælg typen *Integration* og tryk *Tilføj*. Resten er
som ovenfor. Med en Home Assistant før 2026.11 åbner knappen i stedet [HACS](https://hacs.xyz/)
(har du det), som kan det samme.

**Opdatering:** Marketplace tjekker selv for nye versioner af MenuMate (for et repository, der er
tilføjet fra et link, ca. hver 48. time og kun med GitHub-forbindelsen). Så dukker en opdatering
op under *Indstillinger → Opdateringer*. Tryk *Installér*, og genstart Home Assistant.
Dine personer, lager, bedømmelser og indstillinger bliver, hvor de er.

Under opsætningen angiver du den første person (også om vedkommende er voksen eller barn) samt
by/postnummer og radius. **Alt det øvrige står på én side** under *Konfigurér* på
integrationen, og det gemmes, når du trykker *Send*: personer, kost, krydderi, antal retter,
tidsgrænse, sparemodus, højst antal butikker, faste butikker, radius, gentagelser, AI og ugentlig tid. Lageret ændrer du med
handlingerne herunder. Skriver du ingen by, bruges Home Assistants hjemmeposition.

## Brug

| Entitet | Hvad |
| --- | --- |
| `sensor` Ugens menu | Antal retter. Attributterne har alle retter, opskrifter, kæder og husstandens portioner |
| `sensor` Dagens ret | Dagens ret med mængder til jer og fremgangsmåde |
| `sensor` Skønnet pris | Pris for de varer, der er fundet på tilbud |
| `sensor` Lager | Hvad I har |
| `todo` Indkøbsliste | Varer, kæde, skønnet pris og tilbudsperiode |
| `button` Lav ugens menu | Laver en ny menu med det samme |

### MenuMate-kortet

Kortet følger med integrationen og kan vælges på dashboardet under *Tilføj kort → MenuMate*,
eller skrives i YAML. Der er ingen opsætning:

```yaml
type: custom:menumate-card
```

Kortet viser ugens retter som dagskort med tilberedningstid, skønnet pris og tilbud. Tryk på
en ret for opskrift, bedømmelse (*Et hit*, *Ganske fin*, *Ikke for mig* – og hvem der ikke
kunne lide den) og **Byt ret**. *Vælg flere* skifter flere retter på én gang. Nederst ses den
samlede pris fordelt på butikker, og *Lav menu* laver en ny menu med en statuslinje, mens AI'en
arbejder. Valgfrit: `title`, `entity` (ugens menu-sensor), `show_shopping: false`,
`show_steps: false`.

Et færdigt dashboard med to faner (madplan og test) ligger i
[`docs/dashboard.yaml`](docs/dashboard.yaml). Se [`docs/dashboard.md`](docs/dashboard.md) for
opsætning, entitets-id'er og en testguide.

### Handlinger

| Handling | Bruges til |
| --- | --- |
| `menumate.generate_plan` | Lav en ny menu. Valgfrit, kun for denne gang: `dinners`, `max_minutes`, `wishes`, `start_date`, `diets` (liste), `spice`, `saving` (sparemodus til/fra), `max_stores` (0 = ingen grænse), `favorite_stores` (højst to navne) |
| `menumate.replace_dish` | Skift retter på menuen. `dishes` (navne) og/eller `dates`, valgfrit `wishes` til de nye retter |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` eller `dislike`. Valgfrit `dish` (standard: dagens ret) og `disliked_by` (navne; tom = hele husstanden) |
| `menumate.add_pantry_item` | Læg noget på lageret (`name`, valgfrit `amount`, `unit`, `use_first`, `expires`) |
| `menumate.remove_pantry_item` | Fjern fra lageret |

Kostvalg er `kid_friendly`, `low_fat`, `high_protein`, `low_carb`, `vegetarian`, `vegan`,
`gluten_free`, `lactose_free`, `no_pork`, `one_pot` og `extra_veg`. Krydderi er `none`, `mild`,
`medium`, `hot` eller `very_hot`.

Eksempel – skift tirsdagens ret ud med noget uden fisk:

```yaml
action: menumate.replace_dish
data:
  dates: ["2026-12-22"]
  wishes: noget uden fisk
```

Eksempel – Emil kunne ikke lide aftensmaden:

```yaml
action: menumate.rate_dish
data:
  verdict: dislike
  disliked_by:
    - Emil
```

## Hvad bliver sendt hvorhen

- **Til AI'en:** antal voksne og børn, børnenes alder, tidsgrænse, kostvalg, krydderi, ønsker,
  nogle billige varer fra ugens tilbud og hvilke retter der ikke må foreslås. **Aldrig** navne
  eller køn.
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
- Butikkerne vælges ud fra ugens billige standardvarer (kød, grønt, pasta, ris, æg), før menuen
  laves. Det er en god tommelfingerregel, men ikke en samlet optimering af hele kurven.
  Varer uden tilbud står på listen uden butik og kan købes i en af de valgte butikker.
- **Sparemodus tager længere tid**, fordi AI'en laver flere retter. På en lokal model uden
  grafikkort kan en menu tage nogle minutter. Sæt *Spar penge på tilbud* til *Fra* under
  *Konfigurér*, hvis det er for langsomt. En ret uden fundne priser tæller med et skøn, så den
  ikke ser billig ud blot fordi varerne ikke blev fundet.
- Kostkontrollen i koden bygger på ord i retnavn og ingredienser. Den fanger de almindelige
  tilfælde, men er ikke en garanti. **Brug ikke MenuMate som eneste sikring ved allergi.**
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
