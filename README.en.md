# MenuMate

*[Dansk version](README.md)*

MenuMate plans the week's dinners for your household in Home Assistant, works out a portion
for each person, and puts the groceries on a shopping list – preferably the ones on offer in
nearby stores. The offers come from Danish supermarkets, so the app is for Denmark.

> **Status: early version (0.1).** It works in a test environment but has not been
> used day to day yet. See [Limitations](#limitations).

## Features

- **Everyone in the household:** name, sex and age. Portions are calculated from them – a
  7-year-old eats less than an adult man. Children's ages count up every year.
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
- **Every Sunday** a new menu is made automatically (day and time can be changed or turned off).
- Everything runs in Home Assistant. The AI part uses Home Assistant's **AI Task**, so it can be
  a local model such as Ollama.

## How it works

1. Home Assistant's AI Task suggests dishes and writes the recipes (in Danish).
2. The calculations are done by ordinary code, not the AI: portions, time limit, repeat
   rules, matching ingredients with offers, pantry and shopping list.
3. Offers come from eTilbudsavis' official open MCP service (`https://etilbudsavis.dk/mcp`,
   no login). MenuMate computes the price per kilo or litre itself and checks it against the
   source's own figure.

## Installation

With [HACS](https://hacs.xyz/):

1. HACS → ⋮ → *Custom repositories* → add this repository, category *Integration*.
2. Download **MenuMate** and restart Home Assistant.
3. *Settings → Devices & services → Add integration → MenuMate*.
4. You need an AI Task set up in Home Assistant, for example with Ollama. Under
   *Configure → AI and staples* you can choose which one MenuMate uses.

During setup you enter the first person, a town or postcode and the radius. The rest (more
people, number of dinners, time limit, repeats, store settings, weekly schedule) is under
*Configure*. The pantry is changed with the actions below.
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

A ready-made two-tab dashboard (meal plan and test) is in
[`docs/dashboard.yaml`](docs/dashboard.yaml) (Danish labels). Setup, entity IDs and a test
walkthrough are in [`docs/dashboard.md`](docs/dashboard.md) (Danish).

### Actions

| Action | Purpose |
| --- | --- |
| `menumate.generate_plan` | Make a new menu. Optional: `dinners`, `max_minutes`, `wishes`, `start_date` |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` or `dislike`. Optional `dish` (default: today's dish) and `disliked_by` (names; empty = everyone) |
| `menumate.add_pantry_item` | Add to the pantry (`name`, optional `amount`, `unit`, `use_first`, `expires`) |
| `menumate.remove_pantry_item` | Remove from the pantry |

## What is sent where

- **To the AI:** number of adults and children, the children's ages, the time limit, wishes and
  which dishes must not be suggested. **Never** names or sex.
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
- It picks the cheapest item per ingredient but does not minimise the number of stores.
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
