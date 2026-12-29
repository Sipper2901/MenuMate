# Getting started with MenuMate

*[Dansk version](guide.md) · [Back to the front page](../README.en.md)*

From nothing to your first menu. Allow 15-30 minutes, mostly for setting up an AI. The pictures show the card with
sample data.

<p>
<img src="img/menu-en.png" width="230" alt="The week's dishes with price and offers">
<img src="img/indkoeb-en.png" width="230" alt="The shopping list per store">
<img src="img/opskrifter-en.png" width="230" alt="The recipe collection">
</p>

## What you need

- **Home Assistant 2026.11** or newer (from 2026.2 you can use HACS instead of Marketplace).
- **An AI Task in Home Assistant** (step 1). It thinks up the dishes. MenuMate does all the calculations itself.
- A Danish address: the offers come from stores in Denmark.

## 1. Choose an AI: free or paid

MenuMate uses Home Assistant's own *AI Task* and is not tied to one AI. It only has to answer with text. To read
**receipts and cookbooks**, the model must also be able to see pictures.

| AI | Price | Good to know |
| --- | --- | --- |
| [**Ollama**](https://www.home-assistant.io/integrations/ollama/) | Free | Runs on your own computer, and nothing leaves your home. Needs a fairly powerful machine, preferably with a graphics card. Choose a model that can see pictures, e.g. `gemma3`, and keep *Context window size* at 8192 or more |
| [**Google Gemini**](https://www.home-assistant.io/integrations/google_generative_ai_conversation/) | Free plan or paid | The free plan limits the number of requests, and Google uses what you send to improve its products |
| [**OpenRouter**](https://www.home-assistant.io/integrations/open_router/) | Free models or paid | Models ending in `:free` cost nothing but have a [daily limit](https://openrouter.ai/docs/faq) |
| [**OpenAI (ChatGPT)**](https://www.home-assistant.io/integrations/openai_conversation/) | Pay per use | **A ChatGPT subscription is not enough.** The API is [billed separately](https://help.openai.com/en/articles/8156019) at platform.openai.com |
| [**Anthropic (Claude)**](https://www.home-assistant.io/integrations/anthropic/) | Pay per use | **A Claude subscription (Pro) does not cover the API.** It is [billed separately](https://support.claude.com/en/articles/9876003) in the Claude Console |

The providers change prices and free limits, so check with them. Always set a spending limit if you use a paid AI.
A menu is typically a few requests, more in saving mode.

MenuMate has been used in practice with Ollama. The others go through the same door in Home Assistant, and their ways
of answering are covered by tests, but they have not been tried with real accounts.

**How to set it up**

1. *Settings → Devices & services → Add integration*, and choose e.g. *Ollama*, *Google Gemini*, *OpenAI* or *Anthropic*.
2. Write the address of your Ollama server, or paste your API key.
3. Open the integration and see if there is an **AI Task**. If not, press *Add AI task*.
4. **OpenAI and Claude:** turn off *recommended settings* on the AI task, and set *Maximum tokens to return in response*
   to at least **8000**. OpenAI's default is 3000, and the answer may then be cut off in the middle of a dish.

## 2. Install MenuMate

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Sipper2901&repository=MenuMate&category=integration"><img src="add-to-home-assistant.en.svg" alt="Add MenuMate to Home Assistant" width="300"></a></p>

1. Press the button and confirm in Marketplace. The first time, you connect a free GitHub account.
2. Press **Download**, and **restart Home Assistant**.
3. *Settings → Devices & services → Add integration → MenuMate*.
4. Enter who is eating and press *Submit*. The rest is already chosen and can be changed later. Tick
   *Show more choices* to pick stores, budget, diet, days and lists right away.

If the button does not work, see [Installation](../README.en.md#installation).

## 3. Change something later

Everything from the guide and more is under *Settings → Devices & services → MenuMate → Configure*:

- **People:** everyone who eats. Age and sex are used for the portions.
- **Diet, *Avoid* and staples:** what you always have at home, e.g. salt, flour and oil.
- **AI and staples:** choose the AI Task if you have more than one.

> **Allergies:** MenuMate sorts by names and is not a safeguard. Always read the recipe and the items yourself.

## 4. Put the card on your dashboard

Open a dashboard → the pencil → *Add card* → **MenuMate**. If you cannot find it, close the app completely and open it again.

## 5. Make the first menu

<img src="img/top-en.png" width="260" align="right" alt="The top of the card">

1. Write what you have at home under **Pantry**, e.g. `2 kg potatoes, 6 eggs, milk`. It is used first.
2. Choose days and time under **Menu**.
3. Press **New menu**, and choose from today until Sunday or from next Monday.
4. Wait. An AI in the cloud is usually quick; a local one can take several minutes. You can close the app meanwhile.

If there is a dish you do not want, open it and swap it.

<br clear="right">

## 6. Shop and cook

<p>
<img src="img/indkoeb-en.png" width="230" alt="The shopping list">
<img src="img/ret-en.png" width="230" alt="A dish with ingredients and steps">
<img src="img/lager-en.png" width="230" alt="The pantry">
</p>

- **Shopping:** tick off in the store. What you bought goes to the pantry by itself. Read the list through first; the
  items are found by name.
- **Menu:** tap a dish for your amounts and the method. Mark it as cooked, and what it used leaves the pantry.
- **Pantry:** press − or +, and write the number it should be.

## 7. Cakes, desserts and your own recipes

<p>
<img src="img/hent-en.png" width="230" alt="Fetch a recipe">
<img src="img/opskrift-en.png" width="230" alt="A recipe">
<img src="img/hjemme-en.png" width="230" alt="Do you have it at home?">
</p>

1. **Recipes → New recipe.** Paste a link, take pictures of a cookbook, or write it yourself. Look it through, and save.
2. **Make shopping list.** Choose a day, and write how many it is for.
3. **Do you have it at home?** Press *We have it* or *Missing*. What is missing goes on the list.
4. **Combine with another** puts e.g. the base of one cake and the cream of another together.

Under *Edit*, a recipe can get several kinds and your own picture (optional). You move the tabs under 🎨.

A deleted recipe stays in the bin at the bottom of the tab for 30 days. There you can also save all recipes to a file and
load them again, e.g. in a new Home Assistant.

## 8. Economy (optional)

<img src="img/oekonomi-en.png" width="230" align="right" alt="Economy">

Set a budget, and write the amount from the receipt or take a picture of it. Then you can see what the food costs.
Prices marked as estimates are guesses until there is a receipt.

<br clear="right">

## If something goes wrong

| Problem | Do this |
| --- | --- |
| *There is no AI task to use* | Do step 1, and choose it under *Configure → AI and staples* |
| *The AI task failed* | Read the rest of the message. It is often the key, missing payment, a daily limit, or an Ollama server that is off |
| *No readable JSON* or too few dishes | Raise the number of tokens (step 1), or use a larger model |
| Pictures cannot be read | The model must be able to see pictures, and your user must be an administrator |
| A link cannot be fetched | Some sites block it. Take a screenshot, and use *From pictures* |
| The card looks like the old version | Tap the yellow reload badge, or close the app completely |

See what is sent to the AI with the card `custom:menumate-log-card`. Found a bug? Report it under
[Issues](https://github.com/Sipper2901/MenuMate/issues).

**Remember backups:** the menu, pantry, recipes and receipts are only in your own Home Assistant. Turn on automatic
backups under *Settings → System → Backups*.
