<p align="center"><img src="docs/logo-wide.svg" alt="MenuMate – meal plans with offers" width="420"></p>

*[Dansk version](README.md)*

MenuMate plans the week's dinners for your household in Home Assistant, works out a portion
for each person, and puts the groceries on a shopping list – preferably the ones on offer in
nearby stores. The offers come from Danish supermarkets, so the app is for Denmark.

> **Status: early version (0.2).** It works in a test environment but has not been
> used day to day yet. See [Limitations](#limitations).

## Features

- **Everyone in the household:** name, sex and age, and for each person whether they eat as an
  **adult or a child**. Portions are calculated from that – a 7-year-old eats less than an
  adult man, and a teenager you mark as an adult gets at least an adult portion. Ages count up
  every year.
- **Saving mode (default):** MenuMate uses the offers to save money. The AI makes twice as many
  dishes as needed, each dish is priced from this week's offers, and the cheapest are chosen –
  but not so many of one kind that the week gets dull. Every dish shows its estimated price and
  which items are on offer. Saving mode can be turned off or set to three times as many dishes
  (slower).
- **Number of stores and favourite stores:** choose that you want to shop in at most, say, 2
  stores. MenuMate picks the chains that together have the cheapest items in this week's
  leaflets and keeps the whole shopping list there. You can also pick 1-2 **favourite
  stores** that are always included: the AI gets the store's offers to build on, dishes with
  items from there are preferred in saving mode, their offers win if they cost at most 20 %
  more than the cheapest item, and at least two items are bought there (if the store has
  offers that fit). If that falls short, a note on the menu says so.
- **Diet and taste:** kid-friendly, low fat, high protein, low carb, vegetarian, vegan, gluten
  free, lactose free, no pork, one pot and extra vegetables. How spicy the food may be: not
  spicy, mild, medium, hot or very hot. *Vegetarian*, *vegan* and *no pork* are also checked by
  MenuMate itself, so a dish with meat is rejected even if the AI forgets.
- **Adjust the menu:** swap one or more dishes for new ones – with a request if you like
  (*"something without fish"*). The other days are left alone, the old dishes are not suggested
  again, and prices and the shopping list are recalculated.
- **A weekly menu:** choose how many dinners and the maximum cooking time (for example 15,
  30 or 45 minutes). Every dish has a recipe and a time.
- **Nearby offers:** enter a town or postcode and how far away (km) to look. Offers come from
  the chains that have a store within that radius.
- **Rate the dish afterwards:** *Hit*, *Fine* or *Dislike* – and who disliked it. Disliked dishes
  stay away for a period (or forever).
- **Repeats:** choose how many weeks must pass before a dish may come back.
- **Pantry:** tell it what you have, so it is used first and kept off the shopping list.
- **Shopping list** as a normal Home Assistant to-do list with store, estimated price and how
  long the offer lasts. Items can be checked off, and you can add your own.
- **Its own dashboard card** with the week's dishes, prices, offers, recipes, ratings and
  shopping. See [The MenuMate card](#the-menumate-card).
- **Every Sunday** a new menu is made automatically (day and time can be changed or turned off).
- Everything runs in Home Assistant. The AI part uses Home Assistant's **AI Task**, so it can be
  a local model such as Ollama.

## How it works

1. MenuMate fetches this week's cheap items from the chains nearby and gives the AI a selection
   as inspiration.
2. Home Assistant's AI Task suggests dishes and writes the recipes (in Danish).
3. The calculations are done by ordinary code, not the AI: portions, time limit, diet checks,
   repeat rules, matching ingredients with offers, price per dish, choosing the cheapest
   dishes, pantry and shopping list.
4. Offers come from eTilbudsavis' official open MCP service (`https://etilbudsavis.dk/mcp`,
   no login). MenuMate computes the price per kilo or litre itself and checks it against the
   source's own figure.

## Installation

<p align="center"><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Sipper2901&repository=MenuMate&category=integration"><img src="docs/add-to-home-assistant.en.svg" alt="Add MenuMate to Home Assistant" width="340"></a></p>

Press the button above and everything is set up in your own Home Assistant. It needs Home
Assistant 2026.11 or newer, which has the **Marketplace** built in. You do not have to type any
address.

1. Press the button. The first time, *My Home Assistant* asks for the address of your Home
   Assistant (for example `http://homeassistant.local:8123`) and remembers it.
2. The Marketplace opens and offers to add **MenuMate**. Confirm. The first time, Home
   Assistant wants to connect a GitHub account: you get a code to enter on github.com. Your
   password never goes to Home Assistant.
3. Press **Download**, then **Restart Home Assistant**.
4. *Settings → Devices & services → Add integration → MenuMate*. It only asks for the first
   person, your town or postcode and how far away to look for offers.
5. You need an **AI Task** in Home Assistant, for example with Ollama. If there is only one,
   MenuMate uses it by itself. Otherwise choose it under *Configure → AI and staples*.
6. Add the card to a dashboard: *Add card → MenuMate*, and press *Make menu*. The card comes
   with the integration, so there is no resource to add.

**Button does not work?** Open *Settings → Marketplace → Add from link*, enter
`https://github.com/Sipper2901/MenuMate`, choose the type *Integration* and press *Add*. The
rest is as above. On a Home Assistant older than 2026.11 the button opens
[HACS](https://hacs.xyz/) instead (if you have it), which can do the same.

**Updating:** the Marketplace checks for new versions of MenuMate by itself (for a repository
added from a link about every 48 hours, and only with the GitHub connection). An update then
shows up under *Settings → Updates*. Press *Install* and restart Home Assistant. Your people,
pantry, ratings and settings stay where they are.

During setup you enter the first person (including adult or child), a town or postcode and the
radius. **Everything else is on one page** under *Configure* on the integration, and it is
saved when you press *Submit*: people, diet, spice, number of dinners, time limit, saving mode,
maximum number of stores, favourite stores, radius, repeats, AI and the weekly schedule. The pantry is changed with the actions below.
If you leave the town empty, Home Assistant's home location is used.

## Usage

| Entity | What |
| --- | --- |
| `sensor` This week's menu | Number of dishes. Attributes hold all dishes, recipes, stores and portions |
| `sensor` Today's dinner | Today's dish with amounts for your household and the method |
| `sensor` Estimated shopping cost | Price of the items found on offer |
| `sensor` Pantry | What you have |
| `todo` Shopping list | Items, store, estimated price and offer period |
| `button` Make this week's menu | Makes a new menu right away |

### The MenuMate card

The card comes with the integration. Pick it on a dashboard under *Add card → MenuMate*, or
write it in YAML. It needs no setup:

```yaml
type: custom:menumate-card
```

The card shows the week's dishes as day cards with cooking time, estimated price and offers.
Tap a dish for the recipe, a rating (*A hit*, *Pretty good*, *Not for me* – and who disliked it)
and **Swap dish**. *Pick several* swaps more dishes at once. At the bottom you see the total
price split by store, and *Make menu* makes a new menu with a status line while the AI works.
Optional: `title`, `entity` (the weekly menu sensor), `show_shopping: false`,
`show_steps: false`.

A ready-made two-tab dashboard (meal plan and test) is in
[`docs/dashboard.yaml`](docs/dashboard.yaml) (Danish labels). Setup, entity IDs and a test
walkthrough are in [`docs/dashboard.md`](docs/dashboard.md) (Danish).

### Actions

| Action | Purpose |
| --- | --- |
| `menumate.generate_plan` | Make a new menu. Optional, for this time only: `dinners`, `max_minutes`, `wishes`, `start_date`, `diets` (list), `spice`, `saving` (saving mode on/off), `max_stores` (0 = no limit), `favorite_stores` (at most two names) |
| `menumate.replace_dish` | Swap dishes on the menu. `dishes` (names) and/or `dates`, optional `wishes` for the new dishes |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` or `dislike`. Optional `dish` (default: today's dish) and `disliked_by` (names; empty = everyone) |
| `menumate.add_pantry_item` | Add to the pantry (`name`, optional `amount`, `unit`, `use_first`, `expires`) |
| `menumate.remove_pantry_item` | Remove from the pantry |

Diets are `kid_friendly`, `low_fat`, `high_protein`, `low_carb`, `vegetarian`, `vegan`,
`gluten_free`, `lactose_free`, `no_pork`, `one_pot` and `extra_veg`. Spice is `none`, `mild`,
`medium`, `hot` or `very_hot`.

Example – swap Tuesday's dish for something without fish:

```yaml
action: menumate.replace_dish
data:
  dates: ["2026-12-22"]
  wishes: something without fish
```

## What is sent where

- **To the AI:** number of adults and children, the children's ages, the time limit, diet,
  spice, wishes, a few cheap items from this week's offers and which dishes must not be
  suggested. **Never** names or sex.
- **To eTilbudsavis:** your town or postcode (or Home Assistant's coordinates), the radius and
  the names of the ingredients being searched.
- The menu, pantry, ratings and check-offs are stored locally in Home Assistant.

## Limitations

- **The portion table is an approximation** – a simplified table of energy needs by age and
  sex, not the official Nordic recommendations (NNR 2023). Treat it as a guide.
- **Matching products is educated guesswork.** MenuMate prefers no item over a wrong one, but
  read the list before you shop. Multi-variant offers, "free choice" deals and unclear
  amounts are skipped or flagged.
- Aldi is not in the source. Only grocery chains with offers in eTilbudsavis are covered.
- Stores are chosen from this week's cheap staples (meat, vegetables, pasta, rice, eggs) before
  the menu is made. That is a good rule of thumb, not an optimisation of the whole basket.
  Items without an offer are on the list without a store and can be bought in any chosen store.
- **Saving mode takes longer**, because the AI makes more dishes. On a local model without a
  graphics card a menu can take a few minutes. Set *Save money on offers* to *Off* under
  *Configure* if that is too slow. A dish with no prices found is counted with an estimate, so
  it does not look cheap just because its items were not found.
- The diet check in the code is based on words in dish names and ingredients. It catches the
  common cases but is not a guarantee. **Do not rely on MenuMate alone for allergies.**
- Recipes are written by an AI model. Small local models can make mistakes or answer in the
  wrong language. Check cooking times and that meat is cooked through.
- MenuMate calls the open eTilbudsavis MCP automatically. Check the terms before using it
  heavily.

## Development

```bash
pip install -r requirements_test.txt
python -m pytest tests -q
ruff check . && ruff format --check .
```

Try the offer source without Home Assistant:

```bash
python3 scripts/live_check.py --near "5000 Odense C" --radius 5          # chains and offers
python3 scripts/live_check.py --near "5000 Odense C" --radius 5 --plan   # a full menu, no AI
```

The code is split in two: `custom_components/menumate/engine/` is plain Python without Home
Assistant dependencies, and the rest is a thin Home Assistant layer on top.

License: [MIT](LICENSE).
