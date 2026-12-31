<p align="center"><img src="docs/logo-wide.svg" alt="MenuMate – meal plans with offers" width="420"></p>

*[Dansk version](README.md)*

### 👉 [Getting started: a guide from start to finish with pictures](docs/guide.en.md)

[![Version](https://img.shields.io/github/v/release/Sipper2901/MenuMate?label=version)](https://github.com/Sipper2901/MenuMate/releases/latest)

MenuMate plans the week's dinners for your household in Home Assistant, works out a portion
for each person, and puts the groceries on a shopping list – preferably the ones on offer in
nearby stores. The offers come from Danish supermarkets, so the app is for Denmark.

<p align="center">
<img src="docs/img/menu-en.png" width="210" alt="The week's dishes">
<img src="docs/img/indkoeb-en.png" width="210" alt="The shopping list">
<img src="docs/img/opskrifter-en.png" width="210" alt="Recipes">
<img src="docs/img/moerk-en.png" width="210" alt="Dark theme">
</p>

**Works with** Ollama (free, on your own computer), Google Gemini, OpenAI, Claude, OpenRouter and others that provide an
*AI Task* in Home Assistant. Some are free, others are pay per use: see
[what they cost](docs/guide.en.md#1-choose-an-ai-free-or-paid).

> **Status: early version.** It is used day to day, but only in very few homes so far.
> See [Limitations](#limitations).

## Features

- **Allergies per person:** enter what each person can't have under *Allergies* on the card: the 14 EU
  allergens, lactose or your own, e.g. *kiwi*. Dishes with it are always rejected, whether they come from
  the AI, your own recipes, a swap or *Change dish*. The code reads the name, ingredients and steps, and
  would rather reject one too many. If something unsafe is already on the menu, you get a warning.
  **Always read the label:** MenuMate can't see traces of allergens or what is in ready-made products.
- **Cook once, eat three times:** choose *Extra for the freezer* on a dish and make 1-4 extra meals for all of
  you. They are added to the shopping list. Once the dish is cooked, the meals are listed under *Pantry* and can
  be put on another day, with nothing to buy or cook. With *Fixed freezer day* it happens e.g. every Sunday, and
  the chef picks a dish that freezes well.
- **Save a good week:** *Saved weeks* on the card saves the dishes on the menu. One tap puts them on the rest of
  the week or on next week, on the same weekdays. Offers, prices and the shopping list are today's, and the AI
  is not used. Guests, days out and meals from the freezer stay, and a dish someone can't have is skipped.
  When many of the items for a saved week are on offer, you get a suggestion to use it, once a week at most.
- **The week's nutrition:** average calories, protein, fat and carbohydrates per dinner, how many dinners have
  fish, and how much fruit and vegetables there is. The card says how many of the dinners the numbers cover.
- **Packed lunches:** the chef makes one for each day from the dinner the evening before and what you have at
  home. The amount follows who it is for, and the items go on the shopping list.
- **The shopping list without a connection:** if you lose the connection in the store, you can still
  tick items off and add new ones. They are sent when you are online again. The page or app must
  already be open, because Home Assistant can't be opened with no connection at all.
- **Share a recipe:** tap *Share* on a recipe and send it as text, a link or a QR code. The link works
  for 7 days, only shows that recipe and can be stopped again. If you get a recipe in a message,
  paste the text under *From a message*.
- **Simple view:** tap *Simple view* at the bottom of the card, and only dinner, the shopping list and
  the pantry are left. It is chosen on each screen or with `view: simple`.
- ♻️ **Use it up:** one tap makes a whole menu from what you have at home, including the freezer. The chef
  makes more suggestions than needed, and the dishes that use up the most and need the fewest purchases are
  picked. Afterwards you see how much of the pantry the menu uses and how few things you need to buy.
- 👥 **Guest cards:** make a card for grandma or the Holms with what they can't have and what they don't
  like. Tap the card when they are coming. The chef then avoids it and makes something other than what they
  had the last three times. MenuMate notes on the card what was served. The names are not sent to the AI.
- **Evening with guests:** enter the date, how many are coming and what they can't have. The chef makes a main
  course, and a starter and dessert if you like. With [BarMate](https://github.com/Sipper2901/BarMate) (0.7.0 or
  later) it picks drinks, and everything goes on the same shopping list. With
  [RoomMate](https://github.com/Sipper2901/RoomMate) (0.8.0 or later) the cosy lights turn on when the guests
  arrive. A new menu leaves the evening alone.
- **Cook mode:** press *Cooking mode* on a dish and see one large step at a time on the whole screen.
  If it says "boil for 12 min", one tap starts the timer. The screen stays on when Home Assistant is
  opened with https. The timers run in Home Assistant, so they ring on the phone even if the card is
  closed.
- **Kitchen lights:** pick some lamps, and they flash when the timer rings.
- **The family votes:** everyone can give 👍 or 👎 to the dish of the day and the other suggestions.
  You can send them a message with a link. The menu only changes when someone uses the winner.
- **Wine with dinner:** if you also have [BarMate](https://github.com/Sipper2901/BarMate) (0.3.0 or
  newer), every dish gets a *What goes with it?* button. It shows bottles from your own bar. Choose a
  glass, two or the whole bottle, and it is taken out of stock in BarMate. You can undo it. Without
  BarMate the button is not shown.
- **Scan the barcode:** add items to the pantry with the camera or by typing the digits. An item you
  have renamed is remembered for next time.
- **Price watch** (turn it on): a message when something you often buy is at least 30 % below the
  normal price.
- **Wall screen:** `view: wall` shows tonight's dish in large type and counts down to when to start.
- **Do you still have it?** MenuMate asks whether an item is still in the pantry: after 3 days for fresh
  meat, 5 for bread, 7 for vegetables, 10 for milk, 21 for potatoes, onions, eggs and cheese and 90 for
  dry goods and frozen food. Answer on the phone or the card. The times can be changed, and each item
  can have its own date (tap it under *Pantry*). They do not say how long the food keeps.
- **Ready in a minute:** one page with names and a tap. The rest has good defaults, and then the card shows what is missing before the
  first menu.
- **Deleted by mistake?** When MenuMate is set up again, it can bring back the old settings, pantry and
  economy. Passwords and keys are not kept. An update never changes your settings.
- **The week in numbers:** what you spent, saved on offers and rescued from the bin. It is under
  *Economy* and can be sent on Sundays at 19:00.
- **Price checks:** the code compares the week's leaflet with the store's own prices. Each item gets
  a mark: *confirmed in two places*, *the store's own price*, *only from eTilbudsavis* or
  *estimate*. If the leaflet and REMA disagree about the same product, REMA's price is used and both
  are shown. You are also told if the offer is not the cheapest per kilo, and if the item is at
  least 5 kr. cheaper in another store.
- **Review with AI:** the button in *Shopping* works on both the menu's items and your own, also
  without a weekly menu. The AI looks for wrong products, duplicates,
  better search names and cheaper choices. It sees no prices and may not write any; the code looks
  them up and drops suggestions that are not cheaper, are not the same kind of item, or do not fit
  your diet and *Avoid* list. You see both the first thought and the suggestion, and nothing changes
  until you press *Use*. A swap can be undone on the list. It can also run after the automatic menu
  (*AI and staples*, off by default). *Recalculate* works as before without AI.
- **The same item only once:** *fløde* and *piskefløde* are the same item and become *piskefløde*;
  the same goes for e.g. *kyllingebryst* and *kyllingebrystfilet*. *Madlavningsfløde* is always its
  own item.
- **Dish from fridge or freezer:** press *Dish from fridge or freezer* on the *Menu* tab, and choose
  where the food comes from: *both*, *fridge and cupboard*, *freezer* (items marked with ❄️) or
  *only what I write*. Feel free to add things not in the pantry, and get one dish for today. If
  something must thaw first, the dish says so. The chef makes two suggestions and
  picks the one with the least to buy. *Add to the list* puts what is missing on the shopping list,
  and *Cooked* takes what was used from the pantry. The weekly menu is not changed.
- **Fridge before freezer:** the menu is first built from the fridge and cupboard. The freezer may be
  used but is not urgent. To empty it, turn on *Use what is in the freezer first too* under
  *Pantry*. A dish you had recently may come back when it uses up fresh items (can be turned off);
  dishes someone dislikes are still blocked.
- **Change the dish:** open a dish, write e.g. *without red cabbage* and press *Change dish*. Only that
  is changed; the code checks it, the card shows what came and went, and you can undo it.
- **Receipts with items:** take one or more photos under *Economy* (they collect on the card until
  you press read, as one long receipt or separately), or choose pictures. The AI reads the store, date,
  total and lines, and then works out what each line is. Food goes to the pantry (same setting as for
  ticked items), items on the list are ticked, and the card shows how far it is, even if the app has
  been closed. If the date cannot be read it says *Date missing*, and you can enter it. The same receipt
  does not count twice. Prices paid are remembered for later estimates when the receipt shows the weight or
  the item is otherwise unknown; offers and odd prices are skipped. A receipt only replaces the estimate for what was bought in the same store on
  those days; the rest still counts. If you delete the receipt, its items leave the pantry again.
- **See where the money goes:** *Spent and bought* under *Economy* splits what you bought into meat, fish, fruit,
  vegetables, dairy, sweets and 23 other kinds, with the amount for a week, a month or a year. Tap one to see
  the items. It is based on your receipts, and otherwise on an estimate from what you have checked off.
  For each kind you also see the last six months, and you can set a monthly limit. You are told when 80% is
  spent and when the limit is reached.
- **Thrown out:** if something in the *Pantry* goes in the bin, tap 🗑. It leaves the pantry, and *Spent and bought*
  shows roughly what the food waste has cost. It is also in the weekly report.
- **Correct a receipt:** tap the receipt to see its lines, and tap a line to correct name, amount,
  price or category, or to delete it. You can also add an item that is missing. The pantry follows, and the correction is remembered. At REMA 1000 items are found in the
  chain's own range from price and text, so name and weight are right; if in doubt, the AI's suggestion
  is used, and unknown lines get a question mark instead of a guess.
- **Remove a dish:** open the dish and tap *Remove the dish*. Only the part of the shopping it needed
  goes; what other dishes use stays with their amount, and what you have bought stays in the pantry.
  It can be undone for an hour. *Skipped* and *We're eating out* correct the list the same way.
- **Check that it adds up:** the button under *Economy* compares receipts, ticked items, the pantry and
  the shopping list, and you choose what to do. One item can also be put back in the pantry from its line
  on the receipt.
- **Bought items:** under *Economy*, step through weeks, months and years to see what you spent and bought, and
  which stores you shopped in and when.
- **Ticked items stay:** they are struck out until you press *Delete the ticked* or *Delete the whole
  list*. If MenuMate may write on your ordinary list, the items are deleted there too.
- **Write what you need, and MenuMate finds the stores:** write the items in the box at the top of the
  shopping list. They wait until you press *That is all – find stores*. Each item then goes where it is
  cheapest among the stores you shop in anyway (this week's and your favourites). Another store within
  your radius is only used when more than 3 items are cheaper there (and *Max stores* still applies).
  Items without a price go to the main store. Items from your ordinary shopping list are included;
  write e.g. *smør (REMA)* to choose yourself.
- **Amounts on own items:** write e.g. *5 appelsiner*, *500 g løg*, *mælk 2 l*, *2 x 1,5 l cola* or
  *2 smør*, and it becomes whole packages, e.g. *2 × 200 g smør (REMA 1000)*. If you write *øko*, only
  organic products count, and fruit and vegetables never turn into juice. If an item is not found at
  all, the AI fixes spelling mistakes, and the card shows what you wrote. Chains without regular
  prices (e.g. Coop) can only be compared on their offers.
- **Prices of own items:** what you write on the list yourselves gets a price by itself: an offer, the
  store's own price or an estimate (shown with ~). No AI is used.
- **Own items in the economy:** when you tick off an item you added yourselves, it counts too, also when
  it happens on your regular shopping list. If the item has no price, you can enter what it cost.
- **Tell about changes:** choose one or more phones on the card and press *Send message*. Changes are
  also shown under *Notifications* in Home Assistant, without push (can be turned off).
- **Message in the store (off by default):** at the bottom of the shopping list, choose one or
  more phones for each person. When the person has been at a grocery store for 3 minutes, only those
  phones get what is missing. Positions stay
  in Home Assistant. iPhones report their position rarely; a zone around the stores you use most helps.
- **Tell the chef why:** tap e.g. *Took too long* or *The kids liked it* on a dish, or write a comment.
  The chef hears the latest each time a menu is made.
- **How far is the chef?** The bar shows roughly how much is done and how long is left. The pace is
  measured afresh every time the chef starts, so the time follows along when you get a faster model or
  better hardware. Until the first answer arrives it is a guess from last time. The first time, and
  after a change of AI or model, there is no time until the first answer.
- **The chef's conversation (a card of its own, off by default):** add `custom:menumate-log-card` and turn
  it on to see what is sent to the AI, its answers and why a dish was left out. Kept only in memory.
- **Something missing?** If the method uses an item the ingredients do not list, the card asks whether
  you have it. *Must buy* puts it on the shopping list with a price.
- **Kitchen machines:** write what you have, just the type (*pizza oven*, *air fryer*) or the model
  (*Ooni Koda 16*). Dishes that need a machine you do not have are rejected.
- **Fixed days (off by default):** write freely what a weekday must be, e.g. *friday = pizza*.
- **Every week:** e.g. *meat 3, chicken 2, fish 1*: at least that many on each menu.
- **Theme for the next menu:** choose one on the card, or write your own. It applies to one menu.
- **Why this dish?** The code, not the AI, tells why each dish was chosen.
- **Shopping list in the REMA 1000 app (optional):** add one or more REMA accounts under *Configure*
  and choose on the card who gets the list. Unofficial. E-mail and password are stored unencrypted in
  your own Home Assistant and its backups, and are only sent to REMA's own login. The calls were
  mapped by [ha-rema1000](https://github.com/Dinnsen/ha-rema1000) (MIT).
- **Thaw reminder:** press ❄️ next to pantry items that are in the freezer (or write
  *1 kg hakket oksekød (frost)*). MenuMate shows about how long it takes to thaw in the fridge and
  the earliest day it can be used: a day for minced meat, fillets and fish, and a day for every 1.8
  kg or part of it for large whole pieces such as a roast or turkey. A new menu puts the dish on a
  day that works, and you are told at 18:00 on the last evening to take it out. Change the time or
  turn it off under *Pantry*.
- **Who cooks (off by default):** turn it on in the card or under *The menu*, and choose a person
  per day or every week. If a phone is chosen for that person, the messages about starting and
  thawing go there.
- **Real prices in Netto, føtex and Bilka (optional):** with your own free key from Salling Group,
  the price in your own store is used. No key is included; yours is only stored in your Home
  Assistant. Guide: [`docs/salling.md`](docs/salling.md#english).
- **Food waste offers (same key):** if an item with a short date matches something on the shopping
  list, it is shown under the item with price and stock, and the whole list is at the bottom of
  *Shopping*. If the menu starts today or tomorrow, the AI is told about them, and the dishes using
  them come first. You choose whether to get one message a day.
- **REMA 1000's real prices:** MenuMate fetches REMA's range once a day, so items without an offer
  get the store's own price instead of an estimate. *REMA price* and the name of the product are
  shown under the item. Used when REMA is nearby, but not if you have only chosen other favourite
  stores. Can be turned off under *Offers and stores*. If the prices cannot be fetched, the latest
  ones are used (at most 30 days old), otherwise an estimate, and the menu says so. Try it with
  the action `menumate.check_rema_prices`.
- **Lean minced meat for low-fat food:** with the low-fat diet chosen, the store's leanest minced
  meat is picked (e.g. 4-7 % at REMA). If something else is on offer and cheaper, that is picked.
  Otherwise it is the cheapest for the amount you need.
- **Choose the days when you make a new menu:** press *New menu* and choose *From today to
  Sunday* or *From next Monday*. The buttons show the dates. The other week's dishes stay, and what
  you still need to buy for them stays on the list. The *Make this week's menu* button makes the
  rest of the week, and at weekends next week.
- **Eating out:** open a day and press *We're eating out* to take the dish off the menu and
  recalculate the shopping list without the AI. *Out every Friday* also turns the weekday off
  from now on. The day shows *Eating out* with *Undo*, and a new menu skips it
  (`menumate.eat_out`).
- **Cold food, but not too often:** choose under *Menu* how many cold dishes (open sandwiches,
  cold salad) a menu may have at most. The default is 1, and 0 means only hot dinners. Cold
  dishes show ❄️.
- **Days without dinner:** if you make your own food on Christmas Eve or other dates, add them
  under *Menu* (e.g. *24.12, 31.12, 5.1.2027*). Otherwise every day you have chosen gets a
  dinner.
- **Plain item names:** if the AI copies a name like *COMBINO Pasta i bronzeform* or
  *KYLLINGEBRYSTFILET* from the offers, it becomes *pasta* and *kyllingebrystfilet*.
- **Something missing from the recipe?** If the method mentions an item that is not in the
  ingredients (e.g. broccoli), the dish shows a warning.
- **Tray sizes can be changed** under *Offers and stores* (default 450, 700, 800 g). Meat left
  over gets 3 days' shelf life in the pantry, so it comes first in the next menu.
- **Meat in whole trays:** meat is bought in 450, 700 or 800 g trays, so if the menu needs 500 g
  minced beef, the list says *700 g* with a note that 200 g goes to the pantry. The list always
  shows what goes in the basket (e.g. *2 × 400 g hakket oksekød* or *5 stk broccoli*), with how
  much the menu uses underneath. Milk, cream,
  pasta and other items in fixed packs work the same way. When you tick the item, the whole
  tray goes to the pantry, and once the dish is cooked the rest is left for another dish. The
  price estimate is for what you actually pay.
- **Other suggestions without waiting:** in saving mode the chef makes more dishes than needed.
  The ones that were not picked are now shown under *Other suggestions* on each day (with time
  and price), and *Use it* swaps right away, without the AI. The old dish becomes a suggestion.
- **Approve from your phone:** the weekly menu notification has *Approve* and *Swap priciest
  dish* buttons. Turn on *Wait to write the items to your list until the menu is approved*
  under *Lists*, and the menu's items only go on your usual list once you approve it (in the
  notification, on the card or with `menumate.approve_menu`).
- **Busy days from the calendar:** pick one or more calendars under *Menu*. If you have an event
  around dinner time, that day gets a dish that takes at most the *Easy evening* time, and the
  day shows 📅 and the event. All-day events do not count.
- **Learns from your ratings:** if something was in two or more dishes someone did not like (and
  in no hit), it shows under 🧠 *Learned* on the card. The AI is asked to avoid it if it can
  (without names), and + puts it on *Avoid*.
- **Receipt from a picture:** press *Read from picture* under *Receipts* and take a picture of
  the receipt. The AI task reads the total and the lines (needs a model that can see images,
  e.g. `llava` or `gemma3` in Ollama). The total becomes a receipt, and lines that surely match
  an item on the list become that item's paid price. The picture is deleted afterwards.
- **Today's dish on its own:** `view: today` shows only today's dish with the recipe, e.g. for a
  kitchen screen.
- **Budget warning:** if the rest of the shopping list will not fit in the month's budget, the
  menu and the weekly notification say so.
- **Voice control:** say several things at once to Home Assistant's Assist, e.g. *Put milk and coffee on
  the list, and we are eating out on Friday*. Nothing needs to be set up. Everything you can say is in
  [`docs/assist.md`](docs/assist.md#english).

- **Recipes:** the *Recipes* tab holds your own: cakes, desserts, bread, sides, drinks and meals. Fetch one
  from a link, take pictures of a cookbook (needs an AI model that can see pictures), or write it yourself.
  You always look it through before it is saved, and what could not be read is marked. Search, and filter by
  kind, tags and favourites. A deleted recipe stays in the bin for 30 days and can be restored.
  The recipes can be saved to a file and loaded again, and there is a warning if a recipe contains something from
  your *Avoid* list. *Combine with another* puts e.g. the base of one cake and the cream of another
  into a new recipe.
  A recipe can have several kinds at once, e.g. both dinner and dessert, and you can give it your own picture
  (optional), also when it was fetched from a link. Calories, protein, fat and carbs are calculated as on the
  menu, and it says which ingredients are not included.
- **Move the tabs:** tap 🎨 and move *Menu*, *Shopping*, *Pantry* etc. with the arrows. The first tab opens when the
  card is shown. It applies to the screen you are using. For all screens, write e.g. `tabs: [shopping, menu]` on the card.
- **Shopping list for a recipe:** choose a day and write how many it is for. The amounts only change if you
  write another number than the recipe's. It is shown on the day next to dinner (or instead of it), and the
  items go on the shopping list. MenuMate asks about the things it assumes you have (staples and pantry):
  *We have it* or *Missing*, and what is missing goes on the list.
- **Own recipes:** save your own dishes (name, time, ingredients and method) in the card, or
  save a dish from the menu you liked. Choose how many of them at most go on a new menu
  (default 2); the AI makes the rest. Hits come first, and recently eaten, diets and the avoid
  list also apply to your own dishes.
- **Dinner time and a message to start cooking:** write when you eat (e.g. 18:00). You then get
  a message with tonight's dish and when to start, and the day shows *Start at …*.
- **Price paid:** tap the price next to an item you bought and write what it cost. The economy
  uses the amount, and the price is remembered so the regular-price estimate fits better.
- **The name must match the ingredients:** a dish called “… with pasta” with no pasta in the
  ingredients is rejected. If such a dish is already on the menu, a warning with *Swap* shows.
- **Messages to several phones:** choose the receivers from a dropdown in the settings.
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
  offers that fit). If that falls short, a note on the menu says so. A store that is not a
  favourite is only used if at least 3 items are bought there; otherwise those items are bought
  in the favourite stores, so you don't make a trip to, say, Lidl for one thing.
- **Diet and taste:** kid-friendly, low fat, high protein, low carb, vegetarian, vegan, gluten
  free, lactose free, no pork, one pot and extra vegetables. How spicy the food may be: not
  spicy, mild, medium, hot or very hot. *Vegetarian*, *vegan*, *gluten free*, *lactose
  free* and *no pork* are also checked by MenuMate itself, so a dish with meat, ordinary flour or
  milk is rejected even if the AI forgets. Write the full product in your own recipes, e.g.
  *gluten-free pasta*. Always read the label.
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
- **Two amounts of the same item:** if you have both `200 g` and `1 bag` of peas, the pantry keeps both, and the dishes
  use the one that fits the recipe. Change one of them by writing the number with that unit.
- **A pantry that is used first:** write what you have at home, e.g. `2 kg potatoes, 6 eggs,
  milk` (in the card, on a to-do list or with an action). The AI gets the pantry **at the top
  of the request**, before the offers, with amounts and expiry dates, and the dishes are built
  around it. Pantry items that did not make it into the menu are shown as a note, and what you
  have is kept off the shopping list. If you rewrite the pantry after the menu was made,
  *Recalculate the shopping list* redoes it without the AI.
- **Guests and absences on one day:** guests coming, or fewer people than usual? Open the dish
  in the card → *Who is eating?* → extra adults/children and/or mark someone as away. Amounts,
  price and the shopping list are recalculated for that day, without the AI making new dishes.
- **Organic and detailed recipes:** choose *Prefer organic* or *Only organic* (MenuMate looks
  for organic offers and says so if there are none), and *Detailed recipes* with oven
  temperature, programme, times and amounts in every step.
- **Danish or English:** pick the language under *Configure* and everything is in that
  language: notes, errors, shopping list, the card and the recipes from the AI. In English the
  Danish item name is shown in brackets on the shopping list so you can find it in the store.
- **One shopping list per store, in walking order:** every store gets its own to-do list
  (e.g. *Shopping REMA 1000*) with items from the start of the store (fruit and vegetables,
  bread) to the checkout (meat, dairy, frozen). The order can be changed under *Configure*.
  Items without an offer go to the store that has most of the week's items anyway (or your
  favourite store).
- **Your regular shopping list:** pick an existing to-do list (e.g. `todo.shopping_list`)
  under *Lists*. Its items are added to MenuMate's lists, sorted in the store's order, and when
  you tick something in MenuMate it is ticked on your own list too.
- **The menu's items on your own list (optional):** turn on *Also write the menu's items to your
  list* under *Lists* to have the menu's items on your regular list too, for example so they
  work in the app and with notifications you have built on that list. Each item shows its store
  in brackets, e.g. *500 g minced beef (REMA 1000)*. Ticks and deletions go both ways: tick an
  item in the app and it is ticked in MenuMate, delete it there and it leaves MenuMate's lists
  too. When a new menu is made, MenuMate removes its old items and writes the new ones. Your own
  items are left alone. If you turn it off or pick another list, MenuMate takes its items off
  the old list again.
- **Offers you can see:** under every dish each item is marked *on offer* (green, with the
  store name), *regular price* or *in the pantry*.
- **The chef is cooking – and can be stopped:** while the menu is made, the card says what the
  chef is doing, e.g. *The chef is tasting the sauce · asking the AI for 4 more dishes – has 3
  of 7* or *finding prices for 24 items for 7 dishes*, and how long it has taken. Give the chef
  a name under *The menu* (e.g. *Bob*). **Stop** on the card (or `menumate.stop_generation`)
  stops it, and the old menu stays.
- **Pick the days:** weekdays only, all 7 days, or the days you choose (on the card or under
  *The menu*). There is one dish per chosen day.
- **Big dish with leftovers (off by default):** turn it on, and one dish a week is made as a
  double portion and the leftovers are eaten the next day. Pick the day, or let it be random.
- **Requests for the next menu:** write e.g. *something with salmon and a soup* on the card (or
  in the text entity). It is used once and cleared when the menu is made. Standing requests
  have their own field.
- **The pantry keeps itself up to date:** tap **−**, **+** or the amount, and write
  the number it should be (0 removes it), or a change (`+0.25 l`, `-100 g`). An amount is optional: `rye bread` means you have
  some, so it stays off the list, and × means it is used up. Milk,
  cream, oil and the like are kept in litres or ml (`2 milk` = 2 l), flour,
  sugar and rice in kilos. Press **Cooked** on a dish, and what it used is subtracted from the pantry (also
  when the recipe counts pieces and the pantry grams). If you forget, MenuMate does it just after
  midnight. **Skipped** means the dish was not made: nothing is subtracted, and it does not count
  as eaten. Ticking a menu item on the shopping list puts it in the pantry (and unticking takes
  it out again). Both can be turned off under *Pantry*.
- **Staples you can see:** things you always have (salt, oil, milk …) are on the card's
  *Pantry* tab. Tap one when it runs out, and it goes on the shopping list in your favourite
  store. Add new ones on the card or with ☆ next to a pantry item.
- **Things you do not want:** write e.g. *mushrooms, coriander* under *Avoid* on the card (or under
  *Food and taste*). The AI is told, and MenuMate itself rejects dishes with them and makes new
  ones. Some words cover several items: *mushrooms* also covers champignons and chanterelles,
  *fish* also salmon and cod, *pork* also bacon and ham, and *nuts* also almonds and cashews. Danish
  words work too. *Løg* (onions) is only ordinary onions – not garlic, spring onions, red onions,
  shallots or chives. Write those on their own if you want to avoid them.
- **Things you would like:** write e.g. *chicken, lemon* under *Use often* on the card, and it
  shows up often in the week's dishes. With ⭐ *Always* it goes in every dish where it fits (e.g.
  garlic). Tap an item on the list to switch between often and always.
- **In season:** the chef is told which fruit and vegetables are in season in Denmark now and likes to
  use them. What you have at home and the offers come first, and what you don't want or can't have is never
  suggested. The list is on the card, and you can turn it off under *Diet and taste*.
- **Chilli and seasoning separately:** *Chilli* is how hot the food may be. *Seasoning* is how
  much flavour and spices it should have (mild, normal, well seasoned, richly spiced).
- **Time per day:** under *Time* you choose how long the food may take at most. It applies to
  every day, but tap *Per day* to give e.g. Saturday and Sunday 90 minutes. Quick dishes are
  then put on the busy days, and a dish that takes longer than the day's time is noted.
- **Move dishes around:** drag ⠿ to the left of a dish and drop it on another day. Or tap ⠿ (or
  *Move day* in the dish) and then tap the day to swap with. You are asked before they are
  swapped. Guests and leftovers stay on the day, and the shopping list is recalculated if the
  amounts change. Leftovers days and cooked dishes cannot be moved.
- **Follow the recipe:** tap a step under *How to make it* when you have done it, and it is
  ticked off. It is remembered on the screen you cook from.
- **Hits give more of the same kind:** the chef is told which dishes were *A hit* and makes a
  couple in the same style – but not the same dishes. *Pretty good* changes nothing. With *Not
  for me* you tap the names of those who did not like it, or *Everyone*.
- **The milk you use:** pick whole, semi-skimmed, 1% or skimmed milk in a dropdown (on the
  card's *Pantry* tab or under *Food and taste*). When a recipe just says *milk*, yours is used.
  If it says another fresh milk, e.g. *whole milk*, you are told on the dish and choose: use
  yours or keep the recipe's. Coconut milk, buttermilk, oat milk etc. are not touched.
- **Preferred items:** e.g. *milk = skimmed milk*. Recipes, offers and the shopping list then
  use skimmed milk, and the AI is told. *Coconut milk* is still coconut milk.
- **Your own items under each store:** add an item under a store on the card's *Shopping* tab.
  It stays when a new menu is made, until it is ticked off.
- **History:** tap **History** on the card's *Menu* tab and page back week by week. Each day has
  the dish with recipe and amounts, whether it was cooked or skipped, your rating and what it
  cost. **Make again** adds the dish to the requests for the next menu. Choose how long meal
  plans are kept: 3 months, ½ year, 1 year (default) or 2 years, on the card or under
  *Configure*. The calendar shows the earlier weeks too.
- **Regular prices for items not on offer:** an item without an offer gets an estimate by
  amount: 2 kg beef is estimated at about 190 kr., not the same as 300 g. MenuMate first looks
  the item up again with the cheapest prices first, so the stores' regular prices (e.g. REMA 1000
  and føtex) are found. Otherwise it uses the price it last saw for the item, and otherwise a
  table of common regular prices. On the card, estimated prices have a *~* in front.
- **Price memory:** the prices MenuMate sees are remembered for half a year, so next week's
  estimates get better. A leaflet price gets 30 % added, because the regular price is higher.
- **What did the food cost?** The card's **Economy** tab shows what you spent this month and
  this week, week by week. When you tick an item on the shopping list, its price counts. Enter
  **receipts** (what the trip actually cost, with the store picked from a drop-down) and the
  week counts with the receipts instead of the estimate – including things that are not on the
  menu. Receipts are also shown per store.
- **Food budget:** enter your budget per month and the card shows what is left, what you can
  spend per day for the rest of the month, and whether the rest of the shopping list fits.
  You are told when 80% is spent, and when the budget is used up.
- **What the dish cost:** tap **Cooked** on a dish and MenuMate remembers what it cost to make
  (including what came from the pantry), and per portion. It is shown on the dish and in
  *Economy*.
- **Easy evening:** the button on a dish swaps it for something quick (20 minutes by default),
  preferably using what is in the pantry. The rest of the week is not touched.
- **Reminder about expiring pantry items:** items with a best-before date are shown at the top
  of the *Pantry* tab when they expire soon, and you get one message a day (by default 2 days
  before, at 15:00).
- **When the offer ends:** on the shopping list every leaflet item shows how long the offer
  lasts (e.g. *offer until Wed 23.12* or *offer ends tomorrow*), also on your own list if the
  menu's items are written there.
- **Delete the whole list:** the button in *Shopping* empties the list. The menu, pantry and economy stay,
  and *Recalculate* makes the menu's items again.
- **Reset memory:** in *Economy* you can make MenuMate forget which dishes you have had (and
  your ratings), the prices it has seen, or the economy. This week's menu stays.
- **Two-tone colours:** the top of the card is split in two colours, and the name *MenuMate*
  is in two colours too. Tap 🎨 to choose between *Forest and fire*, *Sea*, *Berry*, *Nordic*,
  *Citrus* and *Classic green*, or pick **your own colours** for main, accent, text, *Menu* and
  *Mate*. *Auto* picks white or dark text so it can be read on the colour. The choice is
  remembered on that screen.
- **Shopping list** as a normal Home Assistant to-do list with store, estimated price and how
  long the offer lasts. Items can be checked off, and you can add your own.
- **Its own dashboard card** with the week's dishes, prices, offers, recipes, ratings, guests,
  shopping lists per store and the pantry. See [The MenuMate card](#the-menumate-card).
- **Every Sunday** a new menu is made automatically (day and time can be changed or turned off). When it is
  ready – or if it failed – you get a message: as a notification in Home Assistant, or on your
  phone if you enter e.g. `notify.mobile_app_your_phone` under *Automatic menu*.
  If it fails, e.g. because a local AI crashed, MenuMate tries again by itself after 15 and 30
  minutes and then every hour until the menu is made, also after a restart. Under *Send messages
  about failures to* you can choose the phone that should know. *Stop* ends the attempts.
  Sunday's own dish stays until it is eaten, even though the new menu starts on Monday.
- **Leftovers:** press *Make enough for tomorrow* on a dish, and twice as much is made; the next
  day says *Leftovers*. Shopping covers both days, and the dish planned for that day is dropped.
  The AI is not used. Change your mind, and the day gets a new dish.
- **Calendar:** the menu is also a calendar (`calendar.menumate_menu`) with one all-day event per
  dish, including ingredients and steps – e.g. for a wall calendar card.
- Everything runs in Home Assistant. The AI part uses Home Assistant's **AI Task**, so it can be
  a local model such as Ollama.

Select **20 min or less** in the recipe book alongside favorites, tags and search terms. Recipes without a known duration are hidden while the filter is active.

## ✨ All Mate apps in one

Open **✨ → Customize home** to choose favorites, large text, simple view, today’s schedule and monthly savings. These settings apply across updated Mate apps for your account in this browser. Simple view puts remaining shortcuts under **All tools**. Use **Reset layout** to return to defaults.

Tap ✨ at the top. The menu is the same in all seven apps and only shows what your apps can use.

- ☀️ **Today.** The most important things from every app in one place. In the evening it also shows what is open or on before you go to bed.
- 📷 **Scan anything.** Take a photo of a receipt, a bottle, a filament spool, a parcel message or a rating plate, and the right app opens with the fields filled in. It needs an AI that can read photos. The photo is only sent to the one you have chosen in Home Assistant.
- 🎉 **Guests** and 🧳 **We're going away.** One tap gets every app ready for your guests, or puts the home on pause until you are back.
- 💰 **Saved.** What the apps have saved you this month and this year. Estimates are marked.
- 🔔 **Notifications.** Quiet at night, wait until I'm home, and several messages gathered into one. Smoke, water, timers and other urgent things always get through.
- 🔎 **Search everything.** Type *drill*, for example, and it looks through all your Mate apps at once.
- 📅 **The week ahead.** Bins, appointments, tasks, dinners, birthdays and warranties for the next seven days. Choose a phone to get it as one weekly message too.
- ↩️ **Undo.** When you delete something, a button right afterwards puts it back.
- 🚀 **Get started.** See what the app has found in your Home Assistant and set it up with one tap.
- 🌙 **Good night.** The last things before bed: what is open or switched on, what happens tomorrow, and what needs to come out of the freezer.
- 🩺 **Health check.** One tap shows whether all your apps are well and what you can do if something isn't. If an app can't save or fetch data for a day, you're told on the phone you choose.
- 💾 **Backup of all apps.** One tap gives you one file with everything from all your Mate apps, including photos, receipts and 3D models. When you import it again, you first see what is in it and choose which apps to use it for. Passwords and keys are not included. Keep the file where only you can get to it.
- 🗓️ **Automatic backup.** Switch it on, and a backup is saved every week in the folder `mates_backup` next to your configuration. The four newest are kept. Tap *Try* to see whether one works without changing anything. Download a copy to your computer now and then, because the folder is on the same disk.

### Ask Mate and privacy

Open ✨ → Ask Mate. Try *What is happening tomorrow?* or *What is urgent?* You can also pick one of six buttons. Answers use the summary already loaded. Your question stays in the browser. Overlaps mean identical start times in the weekly summary. The assistant does not change settings.

Check the selected image provider under ✨ → Privacy before scanning. Images may leave your home. Mate keeps up to four temporary scans in memory. Each scan is available only to its user for up to five minutes. Receipts forwarded to an app follow that app’s retention rules.

On a shared screen you can hide details in the card. This is a display preference. Use an account with appropriate permissions on shared devices.

```yaml
type: custom:mates-card
private: true
```

Update all installed Mate apps together, restart Home Assistant and reload the browser. Restoring requires confirmation. Select the file again if another preview has replaced it or an hour has passed. Keep backups private. Use only fictional information in bug reports.

### Plan across apps

Open **✨ → Shared plans**, choose Guests, Before a trip or Maintenance, and pick a date in the next seven days. The checklist adapts to connected apps and shows that day's weekly entries. Arrows open apps with dedicated panels.

Checking a step only updates the list. Checks are local to your account in this browser by default. Without local storage, local checks last only while the window is open.

**For multiple devices**, choose **Sync on this device → Enable sync** in Shared plans on each device using the same Home Assistant account. Local checks are added to existing account checks. Home Assistant stores checked steps by date and list for your account, without appointment text. The window covers today and the next six days.

With sync enabled, open lists on the same account automatically show checks added or removed on other devices. Select **Show remaining steps only** to hide completed items. Turn the filter off to change a check.

You can also select **Refresh checks**. After a connection failure, refresh and verify your change. **Use this browser only** starts a blank local list and keeps account checks. If the option is missing, update all installed Mate apps and restart Home Assistant.

In **✨ → The week**, filter by app or show simultaneous starts. The marker requires the same date and time in at least two apps. It does not compare durations.

### Shared menu access

As a Home Assistant administrator, open ✨ → Privacy → Shared menu access. Select an account and save one of these options.

- **Standard access** is the default for existing and new accounts.
- **Count only** shows the number of important items today. The server omits details and blocks shared menu actions, searches and scans.
- **Count only for 1, 8 or 24 hours** blocks access automatically when time runs out.
- **No access** also hides the count.

These controls apply to ✨ and mates-card across updated apps. Administrators retain access. They do not restrict individual apps, notifications or other Home Assistant features. Close existing views after changing access because previously loaded data may remain visible until the next refresh. Update all installed Mate apps together before use.

Open ✨ → Try examples to find overlapping events in a fictional calendar without changing anything in your home.

In **Health check**, copy a report containing fixed categories and counts. It excludes names, entity IDs and log text. Review it before sharing.

## Together with the other Mate apps

- 🎂 **[PostMate](https://github.com/Sipper2901/PostMate):** When there is a birthday within three days, MenuMate suggests a cake or their favourite dinner.
- 📋 **Paste a whole message** into the shopping list. MenuMate splits it into one item per line and removes greetings, bullets and smileys. Write *Netto:* above some items and they go to Netto. This works without the other apps.
- 🛒 **One shared list.** Filters from [FixMate](https://github.com/Sipper2901/FixMate), filament from [PrintMate](https://github.com/Sipper2901/PrintMate) and bottles from [BarMate](https://github.com/Sipper2901/BarMate) go on MenuMate's list.
- 🎉 **Guests tonight.** One tap plans a dish for you and your guests. With [BarMate](https://github.com/Sipper2901/BarMate) and [RoomMate](https://github.com/Sipper2901/RoomMate) you also get drinks and party lights.
- 👩‍🍳 **[PostMate](https://github.com/Sipper2901/PostMate):** See on the notice board who is cooking, and let whoever has dinner choose another dish. It is optional and turned on in PostMate.
- 🧾 **[FixMate](https://github.com/Sipper2901/FixMate):** Save an item from the receipt with price, date, shop and picture, so the warranty is in place.
- 🎨 **Your own look.** Tap the palette at the top of the card and choose colour, style and light or dark.
- ⚡ **[WattMate](https://github.com/Sipper2901/WattMate):** See when it is cheapest to use the oven for a slow dish.

You don't need the other apps. If one isn't installed, anything that belongs to it isn't shown at all.

## How it works

1. MenuMate fetches this week's cheap items from the chains nearby and gives the AI a selection
   as inspiration.
2. Home Assistant's AI Task suggests dishes and writes the recipes (in Danish).
3. The calculations are done by ordinary code, not the AI: portions, time limit, diet checks,
   repeat rules, matching ingredients with offers, price per dish, choosing the cheapest
   dishes, pantry and shopping list.
4. Offers come from eTilbudsavis' official open MCP service (`https://etilbudsavis.dk/mcp`,
   no login). MenuMate computes the price per kilo or litre itself and checks it against the
   source's own figure. REMA 1000's regular prices come from the product API that REMA's own
   website uses (no login).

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
5. You need an **AI Task** in Home Assistant, for example with Ollama, Gemini, OpenAI or
   Claude ([how to](docs/guide.en.md#1-choose-an-ai-free-or-paid)). If there is only one,
   MenuMate uses it by itself. Otherwise choose it under *Configure → AI and staples*.
   **A recommendation, not a requirement:** if your AI runs on your own computer, also choose a
   *Backup AI* there. It takes over when the usual one does not answer. Without it you get a
   message, and the automatic menu tries again later.
6. Add the card to a dashboard: *Add card → MenuMate*, and press *Make menu*. The card comes
   with the integration, so there is no resource to add.

**Button does not work?** Open *Settings → Marketplace → Add from link*, enter
`https://github.com/Sipper2901/MenuMate`, choose the type *Integration* and press *Add*. The
rest is as above. On a Home Assistant older than 2026.11 the button opens
[HACS](https://hacs.xyz/) instead (if you have it), which can do the same.

**Phone, tablet and computer:** the card follows its own width: one column on a phone, two on a
tablet and three on a wide screen. If it is narrow on your tablet, give the section more width, or
use the *Panel (single card)* view.

**Error report:** if something misbehaves, open *Settings → Devices & services → MenuMate → ⋮ →
Download diagnostics*. The file has versions, choices and the latest error, but no names, passwords
or keys. Attach it when you write on GitHub.

**Updating:** the Marketplace checks for new versions of MenuMate by itself (for a repository
added from a link about every 48 hours, and only with the GitHub connection). An update then
shows up under *Settings → Updates*. Press *Install* and restart Home Assistant. Your people,
pantry, ratings and settings stay where they are.

During setup you enter the first person (adult, child or *by age*, the default: under 18 counts as a child), a town or postcode and the
radius. **Everything else is on one page** under *Configure* on the integration, and it is
saved when you press *Submit*, in sections: people, diet and spice, organic, number of dinners,
time limit, detailed recipes, language, saving mode, maximum number of stores, favourite
stores, radius, the route through the store, your regular shopping list, repeats, AI and the
weekly schedule. The pantry is written in the card, on the pantry list or with the actions
below. If you leave the town empty, Home Assistant's home location is used.

If you change the language it applies from the next menu. The names of entities and actions
follow Home Assistant's own language.

## Usage

| Entity | What |
| --- | --- |
| `sensor` This week's menu | Number of dishes. Attributes hold all dishes, recipes, stores and portions |
| `sensor` Today's dinner | Today's dish with amounts for your household and the method |
| `sensor` Estimated shopping cost | The whole shop: prices found plus an estimate for items without a price (the same as the days add up to). `known_total` is the prices found only |
| `sensor` Pantry | What you have. `expiring` holds what expires soon |
| `sensor` Spent on food this month | Receipts, otherwise the prices of ticked items. Attributes hold the budget, what is left, weeks, receipts and what the cooked dishes cost |
| `todo` Shopping list | All items, store, estimated price and offer period |
| `todo` Shopping *store* | One list per store, in the store's walking order. Created the first time the store is on a menu |
| `todo` Pantry list | Shows everything in the pantry (with best-before dates), and you can write e.g. `2 kg potatoes` to add something. Ticking or deleting = used up |
| `button` Make this week's menu | Makes a new menu right away |
| `button` Recalculate the shopping list | Recalculates the list and prices for the current menu (also in the card's Shopping tab) |
| `button` Easy evening | Swaps the first dish from today that isn't cooked for something quick (also at the top of the card's menu) |
| `text` Requests for the next menu | Used once in the next menu, then cleared |
| `text` Standing requests | Requests for every menu, e.g. *no mushrooms* |

### The MenuMate card

The card comes with the integration. Pick it on a dashboard under *Add card → MenuMate*, or
write it in YAML. It needs no setup:

```yaml
type: custom:menumate-card
```

The card has five tabs: **Menu**, **Shopping**, **Pantry**, **Economy** and **Recipes** (the number is
the item count). *Menu* shows the week's dishes as day cards with cooking time, estimated price and
offers. Tap a dish for the recipe (every item is marked *on offer*, *regular price* or *in the
pantry*), **nutrition** per 100 g and per portion (kcal, protein, fat, carbs – estimated from
the ingredients), **core temperature** for meat, poultry and fish, **Who is eating?** (guests
and absences), a rating (*A hit*, *Pretty good*, *Not for me* – and who disliked it) and
**Swap dish**. *Pick several* swaps more dishes at once. *Shopping* shows the total price split
by store and the shopping lists per store with the price per piece (tap to tick off). *Pantry*
shows everything you have with best-before dates (what expires first at the top), and you add
new things there too. The *Pantry* tile at the top jumps straight to the tab. *Make menu* makes
a new menu with a status line and a clock while the chef is cooking. Optional: `title`,
`entity` (the weekly menu sensor), `show_shopping: false`, `show_pantry: false`,
`show_economy: false`, `show_recipes: false`, `tabs` (the order of the tabs, e.g. `[shopping, menu, pantry]`), `show_steps: false`, `show_palette: false` (hide 🎨), `theme`
(`forest`, `sea`, `berry`, `nordic`, `citrus` or `classic`), `color` and `accent` (your own
colours, e.g. `"#0284c7"`), `text_color`, `title_color` and `title_color_2` (text, *Menu* and
*Mate*) and `view` (`menu`, `today`, `shopping`, `pantry`, `economy`, `recipes` or `wall`), which shows a single tab
without the tab bar – for example a pantry-only card (`wall` is the wall screen with tonight's dish):

```yaml
type: custom:menumate-card
view: pantry
```

A ready-made two-tab dashboard (meal plan and test) is in
[`docs/dashboard.yaml`](docs/dashboard.yaml) (Danish labels). Setup, entity IDs and a test
walkthrough are in [`docs/dashboard.md`](docs/dashboard.md) (Danish).

### Actions

| Action | Purpose |
| --- | --- |
| `menumate.start_timer` / `stop_timer` | Start a kitchen timer: `minutes` and optionally `name`. Stop it with `id` (from the `timers` attribute of the weekly menu). When it rings, the event `menumate_timer_finished` is fired |
| `menumate.vote` / `ask_for_votes` | Vote on a dish: `date`, `dish`, `person` and `vote` (`up`, `down`, `none`). Or send a message to `phones` asking them to vote |
| `menumate.use_bottle` / `undo_bottle` | Choose a bottle from BarMate for a dish: `date`, `bottle` and optionally `cl` (empty = the rest of the open one). Or put it back with `date` |
| `menumate.find_offers` | Returns this week's leaflet offers nearby for a list of items (`items`). BarMate uses it to show offers on what the bar is missing |
| `menumate.find_barcode` / `add_scanned_item` | Look up a barcode (`code`), and add the item to the pantry (`code`, `name`, `amount`) |
| `menumate.check_stock` / `answer_stock_check` / `set_check_date` | Ask about the pantry now. Answer with `answer` (`yes`, `gone`, `later`) and optionally `names`. Set a date for one item with `name` and `date` (empty = automatic) |
| `menumate.check_weeks` | See now whether the items for the saved weeks are on offer |
| `menumate.check_bargains` | See now whether something you often buy is unusually cheap |
| `menumate.generate_plan` | Make a new menu. Optional, for this time only: `dinners`, `max_minutes`, `wishes`, `start_date` or `period` (`rest_of_week`, `next_week`), `diets` (list), `spice`, `saving` (saving mode on/off), `max_stores` (0 = no limit), `favorite_stores` (at most two names), `use_up` (make the menu from what you have at home) |
| `menumate.replace_dish` | Swap dishes on the menu. `dishes` (names) and/or `dates`, optional `wishes` for the new dishes |
| `menumate.set_cooking_time` | How long the food may take: `minutes`. Without `days` it is the standard time; with `days` (e.g. `[sat, sun]`) only those days, and `minutes: 0` puts them back to the standard |
| `menumate.add_favorite_item` / `remove_favorite_item` | Things you would like in the food (`name`, several with commas). `always: true` = in every dish where it fits |
| `menumate.set_seasoning` | How seasoned (flavour, not chilli): `light`, `normal`, `rich` or `bold` |
| `menumate.swap_dishes` | Swap the dishes on two days (`date` and `other_date`). Guests and leftovers stay on the day. On the card you can also drag the dishes around |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` or `dislike`. Optional `dish` (default: today's dish) and `disliked_by` (names; empty = everyone) |
| `menumate.set_day_guests` | Guests and absences on one day: `date`, and optionally `extra_adults`, `extra_children`, `absent` (names). Only the fields you give are changed. No AI is used |
| `menumate.add_pantry_item` | Add to the pantry. `name` can be a whole text such as `2 kg potatoes, 6 eggs, milk`. Or `name` with `amount` and `unit`, and optionally `use_first`, `expires` |
| `menumate.remove_pantry_item` | Remove from the pantry |
| `menumate.throw_out` | Thrown out: take an item out of the pantry and note roughly what it cost |
| `menumate.set_category_limit` | Limit per month for a kind of item (`category`, `amount` in DKK; 0 = no limit) |
| `menumate.set_leftovers` | Cook enough on `date` for leftovers the next day. `leftovers: false` turns it off again, and the next day gets a new dish |
| `menumate.recalculate_shopping_list` | Recalculate the shopping list and prices for the current menu (e.g. after the pantry changed). No AI is used |
| `menumate.update_pantry_item` | Change a pantry item: `name` and `amount` (new amount, 0 removes), `change` (e.g. `-1`), `unit`, `use_first`, `expires` |
| `menumate.mark_cooked` | The dish was cooked: subtract it from the pantry. Optional `date` (default: today's dish); `cooked: false` puts it back |
| `menumate.skip_dish` | The dish was not made: nothing is subtracted and it does not count as eaten. `skipped: false` undoes it |
| `menumate.add_staple` / `remove_staple` | Add or remove a staple (`name`) |
| `menumate.staple_missing` | A staple ran out: it goes on the shopping list. `missing: false` takes it off |
| `menumate.set_preferred_product` / `remove_preferred_product` | `item: mælk`, `preferred: skummælk` |
| `menumate.add_shopping_item` | Put an item on the list: `item`, optional `store` |
| `menumate.set_menu_days` | `days` (e.g. `[mon, tue, wed, thu, fri]`) and/or `leftovers` (`off`, `random` or a weekday) |
| `menumate.set_wishes` | `next_menu` (next menu only) and/or `always` (standing requests) |
| `menumate.stop_generation` | Stop the chef. The old menu stays |
| `menumate.set_allergies` | What a person can't have: `person` and `items` (several with commas). Empty = remove everything |
| `menumate.set_freezer_meals` / `set_freezer_day` | Make extra meals for the freezer: `date` and `meals` (0-4). Or every week: `day` (`mon`-`sun` or `off`) and `meals` |
| `menumate.eat_from_freezer` / `remove_freezer_meal` | Put a ready-made meal on a day: `meal` (id from the `freezer_meals` attribute on *This week's menu*) and `date`. Or remove one meal |
| `menumate.save_week` / `use_week` / `remove_week` | Save the dishes on the menu: optionally `name` and `dates`. Use them again: `id` (from the `saved_weeks` attribute on *This week's menu*) and `period` (`rest_of_week` or `next_week`). Or delete a saved week with `id` |
| `menumate.make_lunches` | Packed lunches for `dates` (up to 7), optionally `people` and `wishes` |
| `menumate.save_guest` / `remove_guest` | Make a guest card: `name`, and optionally `adults`, `children`, `allergies`, `avoid` and `note`. Change or delete it with `id` (from the `guest_cards` attribute on *This week's menu*) |
| `menumate.plan_party` / `cancel_party` | Evening with guests: `date`, `guests` (names on guest cards), `adults`, `children`, `time`, `wishes`, `allergies`, `starter`, `dessert`, `drinks_per_guest`, `lights` and `keep_dish`. Cancel with `date` |
| `menumate.guests_tonight` | Guests tonight in one tap: dish, drinks and lights based on your last evening with guests. Optional `adults` and `children` |
| `menumate.save_to_fixmate` | Save line number `line` from the receipt `id` as a thing in FixMate |
| `menumate.cheap_oven` | Cheapest time for that day's slow dish (`date`). Needs WattMate |
| `menumate.add_avoid_item` / `remove_avoid_item` | Things that must not be in the food (`name`, several with commas) |
| `menumate.set_chef_name` | The chef's name (`name`; empty = The chef). Also a text entity and a field on the card |
| `menumate.set_budget` | Food budget per month (`amount` in DKK; 0 = no budget) |
| `menumate.add_receipt` / `remove_receipt` | What a trip actually cost: `amount`, optional `date`, `store`, `note`. Delete with `id` (shown in the sensor) |
| `menumate.easy_evening` | Swap today's dish (or `date`) for something quick and easy, preferably from the pantry |
| `menumate.set_paid_price` | Write what a menu item (`key`) cost (`price`); without `price` it is forgotten |
| `menumate.add_recipe` | Save a recipe: `name`, `minutes`, `ingredients` (one per line, `Cream:` is a heading), `steps`, `servings`, `makes` (e.g. `pieces`), `kind`, `tags`, `favorite`, `source`, `picture`. `replaces` edits an existing one |
| `menumate.get_recipes` | Returns all recipes |
| `menumate.share_recipe` / `stop_sharing_recipe` | Share a recipe (`name`). Answers with the text and a link that works for 7 days. `stop_sharing_recipe` stops the link |
| `menumate.import_recipe` | Fetch a recipe from `url`, `text` or `image` (up to 6 pictures). It is not saved until you have looked it through |
| `menumate.restore_recipe` / `menumate.delete_binned_recipe` | Bring a deleted recipe back, or delete it for good (`id` from `bin` in `get_recipes`) |
| `menumate.load_recipes` | Load recipes from a file saved from the card (`text` = the content of the file) |
| `menumate.clear_recipe_draft` | Discard the fetched recipe |
| `menumate.mark_recipe` | Change `favorite`, `kind` (one or several) or `tags` of a recipe (`name`) |
| `menumate.plan_recipe` | Put a recipe on a day: `name`, `date`, `people` and optionally `replace_dinner` and `kind` (what it is that day, if it has several kinds) |
| `menumate.unplan_recipe` | Remove it from the day (`id`) |
| `menumate.planned_recipe_done` | It is made (`id`): subtract it from the pantry. `done: false` undoes it |
| `menumate.planned_recipe_have` | Say whether you have the items at home: `id`, `have` and optionally `item` |
| `menumate.remove_recipe` | Delete an own recipe (`name`) |
| `menumate.save_as_recipe` | Save the dish on `date` as an own recipe |
| `menumate.set_own_recipe_count` | At most this many own recipes per menu (`count`, 0-7) |
| `menumate.set_dinner_time` | Dinner time (`time`, e.g. 18:00; empty = off) and `lead`: the message this many minutes before |
| `menumate.clear_shopping_list` | Clear MenuMate's shopping lists. The menu and pantry stay |
| `menumate.reset_memory` | Forget `what`: `dishes` (dishes, history and ratings), `prices` (price memory) and/or `economy` |
| `menumate.check_expiring` | Send the reminder about pantry items that expire soon now |
| `menumate.get_history` | The dishes in a period (`start_date`, `end_date`; at most a year). Responds with the days |
| `menumate.adjust_dish` | Change the dish: `date` and `change`, e.g. *without red cabbage* |
| `menumate.undo_adjustment` | Undo the change: `date` |
| `menumate.set_theme` | Theme for the next menu: `theme` |
| `menumate.set_fixed_days` | Fixed days: `enabled`, or `days` and `text` |
| `menumate.set_weekly_dish` | Every week: `name` and `times` (0 = remove) |
| `menumate.add_kitchen_item` / `remove_kitchen_item` | Kitchen machines: `name` |
| `menumate.send_to_rema_app` | Send the list to the REMA app: `account`, `everything` |
| `menumate.set_history_days` | How long meal plans are kept: `days` 90, 182, 365 or 730 |
| `menumate.set_milk` | Your milk: `none`, `soedmaelk`, `letmaelk`, `minimaelk` or `skummaelk` |
| `menumate.use_alternative` | Put one of the other suggestions on a day: `date` and `dish`. The AI is not used |
| `menumate.eat_out` | You eat out on `date`: the dish comes off the menu. `every_week: true` also turns the weekday off; `eating_out: false` undoes it |
| `menumate.approve_menu` | Approve this week's menu (`approved: false` undoes it) |
| `menumate.fridge_dish` | One dish for today: `items` (what you have), `source` (`both`, `fridge`, `freezer`, `typed`), `max_minutes` and `wishes` |
| `menumate.fridge_dish_to_list` / `menumate.fridge_dish_save` / `menumate.fridge_dish_done` | Add what is missing to the list, save the recipe, or mark the dish as cooked |
| `menumate.set_cook` | Who cooks: `date`, `person` and optionally `every_week` |
| `menumate.set_cook_options` | Turn "Who cooks" on/off (`enabled`), or choose a person's phone (`person`, `phone`) |
| `menumate.check_thaw` | Send the thaw reminder at once |
| `menumate.review_shopping_list` | Review the list with AI. Suggestions are in the card and the `review` attribute |
| `menumate.answer_suggestion` | Use or dismiss a suggestion: `id` and `accept` |
| `menumate.undo_swap` | Undo a swap: `item` |
| `menumate.check_salling_prices` | See if the Salling key works, and what up to three items cost |
| `menumate.check_rema_prices` | Fetch REMA 1000's prices now and see which products `items` (comma separated, in Danish) give. Does not change the menu |
| `menumate.read_receipt` | Read a receipt from a picture: `image` (media-source id or the media field), optional `store` and `remove_image`. Responds with what was read |
| `menumate.milk_choice` | Answer a milk notice: `date`, `item` (e.g. `sødmælk`) and `use_usual` (`false` = keep the recipe's) |

`menumate.generate_plan` also takes `days` and `leftovers`, for that one time.

Diets are `kid_friendly`, `low_fat`, `high_protein`, `low_carb`, `vegetarian`, `vegan`,
`gluten_free`, `lactose_free`, `no_pork`, `one_pot` and `extra_veg`. Spice is `none`, `mild`,
`medium`, `hot` or `very_hot`.

When a menu is made, the event `menumate_plan_ready` is fired (with the dishes and the estimated
price); if it fails, `menumate_plan_failed`. Both carry `automatic`, so you can build your own
automations on them, e.g. an announcement on a speaker.

Example – four guests for dinner on Friday, and Emil is at a friend's:

```yaml
action: menumate.set_day_guests
data:
  date: "2026-12-25"
  extra_adults: 2
  extra_children: 2
  absent: [Emil]
```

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
- **Allergies:** the AI is told what the food must not contain, but **never** who it is for.
- **To the AI, when you ask for it:** pictures of receipts and cookbooks, and the text of a recipe page that does not
  have the recipe as data. With an AI in the cloud they leave your home.
- **Pictures you add to recipes** stay in Home Assistant (the folder `menumate/pictures`) and are part of the
  backup. The address is random and cannot be guessed, but anyone who gets it can see the picture without logging in.
- **Shared recipes:** anyone with the link can see the recipe without logging in for 7 days. The link is long and random.
- **To recipe sites:** imports fetch the link you paste or select. See web search below.
- **To eTilbudsavis:** your town or postcode (or Home Assistant's coordinates), the radius and
  the names of the ingredients being searched.
- **To REMA 1000:** nothing about you. The whole range is fetched and searched locally.
- **To Salling Group (only with a key):** your key, the coordinates of the nearest Netto, føtex or
  Bilka, and the product numbers of the items being priced.
- **To Open Food Facts:** only the barcode of an item you scan and have not scanned before. It can be
  turned off in the settings.
- The menu, pantry, ratings, votes and check-offs are stored locally in Home Assistant.

## Limitations

- **Allergies are checked from the text of the recipe.** MenuMate can miss an unusual name and can't see what
  is in a ready-made product. The allergies apply to every dish, even when the person isn't eating. Drinks are
  only checked in *Evening with guests*.
- **The portion table is an approximation** – a simplified table of energy needs by age and
  sex, not the official Nordic recommendations (NNR 2023). Treat it as a guide.
- **Matching products is educated guesswork.** MenuMate prefers no item over a wrong one, but
  read the list before you shop. Multi-variant offers, "free choice" deals and unclear
  amounts are skipped or flagged.
- **Tray sizes are fixed:** meat is counted in 450, 700 and 800 g trays. If your shop uses other
  sizes, the note about the rest will be a little off; an offer with a known pack size always
  uses the offer's own pack.
- **Receipts are read by the AI**, so check the numbers. Only lines that surely match one item
  get a price; the rest are in the response from `menumate.read_receipt`. The picture is put in
  Home Assistant's media folder for a moment, which needs an administrator user.
- **Barcodes:** the camera needs Home Assistant's own app or a browser that can read barcodes (e.g.
  Chrome on Android). Otherwise you type the digits. Not every Danish product is in the database.
- **"Saved" and "rescued" are estimates** based on the normal price, and only items with a known
  normal price count.
- Aldi is not in the source. Only grocery chains with offers in eTilbudsavis are covered.
- Stores are chosen from this week's cheap staples (meat, vegetables, pasta, rice, eggs) before
  the menu is made. That is a good rule of thumb, not an optimisation of the whole basket.
  Items without an offer get the store that has most items on the list anyway (or your
  favourite store), but can be bought in any of the chosen stores.
- **The route through the store is a guess.** Each item is put in a department based on its
  name, and the departments run from fruit and vegetables to frozen. Stores are laid out
  differently, so change the order under *Lists* if it does not match your store.
- **Guests count as average:** an extra adult as a 30-year-old and an extra child as an
  8-year-old. Add small guests as extra children yourself.
- **Organic** is read from the words in the offer (e.g. *økologisk*, *øko*, the Ø label). The
  source has no field for it, so an organic offer without those words is not found.
- **Saving mode takes longer**, because the AI makes more dishes. On a local model without a
  graphics card a menu can take a few minutes. Set *Save money on offers* to *Off* under
  *Configure* if that is too slow.
- **The message in the store is only as good as the phone's position.** An iPhone often doesn't report it
  until after about 500 metres. MenuMate asks the phone for a new position near a store, but that can
  fail. Create a zone in Home Assistant around the stores you use most, and the phone reports when you
  arrive.
- **Sending to the REMA app is unofficial** and may stop working. The email and password are stored
  unencrypted in your own Home Assistant (like other integrations) and are part of its backups. They
  are only sent to REMA's own login. REMA has no known call for receipts, so Scan & Go receipts are
  read from screenshots.
- **REMA's API is unofficial.** REMA 1000 has not documented it and may change it without notice;
  MenuMate then goes back to estimates. The price is REMA's own, but the product is chosen by
  name, so check the list. MenuMate is not affiliated with REMA 1000.
- **Regular prices outside REMA 1000 (and Netto, føtex and Bilka with a key) are estimates.** The table of regular prices holds average Danish prices,
  and an item MenuMate does not know is estimated by department (e.g. meat about 100 kr./kg).
  The economy is therefore an estimate until you enter receipts.
- **Thaw times are approximate**, based on USDA advice. The fridge's temperature and the thickness
  of the pack matter a lot, so check that the meat is fully thawed.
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

**New version:** bump `version` in `manifest.json` (and `CARD_VERSION` in the card and `pyproject.toml` – a test checks they match) and merge
to `main`. GitHub then makes the release (e.g. v0.7.4) by itself, and the Home Assistant
Marketplace shows the version number instead of a commit id.

License: [MIT](LICENSE).

## Get started with ✨

Select **Get started** to try a fictional day and choose beginner or expert view in the shared menu. Use **Personalize** to adjust it later.

**Together** combines today's agenda, urgent updates and your due PostMate tasks. Link your account to a person to see your tasks. See drinks for planned meals or choose a guest menu. Enter runtime, kWh and a deadline for a WattMate price estimate for cooking or printing. Nothing starts automatically. Check spare part and model name matches manually. FixMate tasks appear in RoomMate rooms linked to the relevant area. Update connected apps for all suggestions.

**My data** can copy your layout, portion samples, models, work list, stock and projects between devices. Compare copies, save a selected list to your account and download it on another device in the same installation. Reopen the list. Transfers are manual and replace the entire selected copy.

## Safer changes

Enable automatic sync separately on each device and for each of the five lists. This shares the entire list through your account while open. Checks run on changes, reconnection and every 30 seconds in a visible tab. Conflicts preserve both copies. Choose one in **✨ → My data** and reopen the list. Layout transfers remain manual.

**Undo** restores the last local copy. Repair keeps the damaged copy locally and restores the previous list or an empty list. Repair disables sync.

Before a shared restore, a separate verified copy of current app data is saved in the installation. It is replaced at the next restore and does not rotate weekly copies. Local browser lists are outside the app backup.

## Suggestions for you

Kitchen pilot uses ratings, planned leftovers, estimated prices and text matches for near-expiry items. Verify dates and allergens.

Choose **Show first** or **Hide category** in the planner. Preferences are stored locally per user and can be reset. Suggestions use no external AI and send no notifications.

## Customize the planner

Open **Get started → Try demo** to practice with fictional data. Close the demo to return. **Beginner** collapses most sections and **Expert** opens all of them. Use ☆ next to a section to add a shortcut. Large text, high contrast and shortcuts are remembered for your account in this browser.

## Cookbook and web search

Choose **Customize cookbook** for themes, card size, featured image and favorites. In the five photo themes, adjust servings and save notes and ratings in this browser by account and recipe name. These do not follow renames or exports. Choose items and confirm transfer to a writable to-do list such as Bring. Matching open lines are skipped. Different quantities count as different items.

**Search Danish recipe sites** sends your term only on search to the selected sites among Gourministeriet, Mummum, Madmusen, Madens Verden and Madbanditten. Sites can see your server IP. Results may include articles. Import a draft from structured data without AI. Check the source, quantities and allergens and fill in missing fields before saving.

### Transfer your view

Under **Get started → Transfer or reset view**, download shortcuts, mode, text size and contrast as JSON. Load the file in the same app on another device. No lists or user IDs are included. Undo a transfer or reset while the planner is open.

## Birth date and week plan

Select an existing person under the household changes in Configure. Enter a birth date or copy a known date once from PostMate. This overrides age. February 29 counts as February 28 in non-leap years. Clearing the date keeps the current age. Explicit child or adult portion choices still apply.

Under **Recipes → Week from my recipes**, plan saved dinners over the next seven days without AI. Favorites come first. Adjust dishes and servings, skip dates with — and confirm. MenuMate checks the selection before adding meals and recalculates the shopping list once.

## Planner and personal data

Optionally sync your view and family profiles across devices on your account. Nicknames, interests and tastes are shared across Mate apps for the same user. List drafts stay in the browser. Under **Local backup**, export or restore an individual list. The file contains private text. Restoring turns off sync for that list.

Select sites and **Suggest week from web** in Recipes. MenuMate reads up to seven results without AI, skips known repeats from the last 21 days and prioritizes pantry and current shopping list deal matches. Budget uses per-dish estimates. Check ingredients, allergens and sources before confirming. Proposals expire after 15 minutes. In Notes, save or load notes and ratings via your account. Ocean and Berry are new themes.
