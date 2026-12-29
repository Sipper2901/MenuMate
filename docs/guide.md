# Kom i gang med MenuMate

*[English version](guide.en.md) · [Tilbage til forsiden](../README.md)*

Fra ingenting til den første madplan. Regn med 15-30 minutter, mest til at sætte en AI op.
Billederne viser kortet med eksempeldata.

<p>
<img src="img/menu.png" width="230" alt="Ugens retter med pris og tilbud">
<img src="img/indkoeb.png" width="230" alt="Indkøbslisten pr. butik">
<img src="img/opskrifter.png" width="230" alt="Opskriftssamlingen">
</p>

## Det skal du bruge

- **Home Assistant 2026.11** eller nyere (fra 2026.2 kan du bruge HACS i stedet for Marketplace).
- **En AI-opgave i Home Assistant** (trin 1). Den finder på retterne. Alt regnearbejdet laver MenuMate selv.
- En dansk adresse: tilbuddene kommer fra danske butikker.

## 1. Vælg en AI – gratis eller betalt

MenuMate bruger Home Assistants egen *AI-opgave* og er ikke bundet til en bestemt AI. Den skal bare kunne
svare med tekst. Skal den læse **kvitteringer og kogebøger**, skal modellen også kunne se billeder.

| AI | Pris | Godt at vide |
| --- | --- | --- |
| [**Ollama**](https://www.home-assistant.io/integrations/ollama/) | Gratis | Kører på din egen computer, og intet sendes ud af huset. Kræver en nogenlunde kraftig maskine, helst med grafikkort. Vælg en model, der kan se billeder, fx `gemma3`, og hold *Context window size* på mindst 8192 |
| [**Google Gemini**](https://www.home-assistant.io/integrations/google_generative_ai_conversation/) | Gratis plan eller betaling | Den gratis plan har en grænse for antal kald, og Google bruger det, du sender, til at forbedre deres produkter |
| [**OpenRouter**](https://www.home-assistant.io/integrations/open_router/) | Gratis modeller eller betaling | Modeller, der ender på `:free`, koster ikke noget, men har en [grænse pr. dag](https://openrouter.ai/docs/faq) |
| [**OpenAI (ChatGPT)**](https://www.home-assistant.io/integrations/openai_conversation/) | Betaling pr. brug | **Et ChatGPT-abonnement er ikke nok.** API'en [betales for sig](https://help.openai.com/en/articles/8156019) på platform.openai.com |
| [**Anthropic (Claude)**](https://www.home-assistant.io/integrations/anthropic/) | Betaling pr. brug | **Et Claude-abonnement (Pro) dækker ikke API'en.** Den [betales for sig](https://support.claude.com/en/articles/9876003) i Claude Console |

Priser og gratis grænser bliver ændret af udbyderne, så se efter hos dem. Sæt altid et loft over forbruget, hvis
du bruger en betalt AI. En menu er typisk nogle få kald, i sparemodus flere.

MenuMate er prøvet i praksis med Ollama. De andre bruger samme indgang i Home Assistant, og deres måder at
svare på er dækket af tests, men de er ikke prøvet med rigtige konti.

**Sådan sætter du den op**

1. *Indstillinger → Enheder & tjenester → Tilføj integration*, og vælg fx *Ollama*, *Google Gemini*, *OpenAI*
   eller *Anthropic*.
2. Skriv adressen på din Ollama-server, eller indsæt din API-nøgle.
3. Åbn integrationen, og se, om der er en **AI-opgave** (*AI Task*). Er der ikke det, så tryk *Tilføj AI-opgave*.
4. **OpenAI og Claude:** slå *anbefalede indstillinger* fra på AI-opgaven, og sæt *Maksimalt antal tokens i
   svaret* til mindst **8000**. OpenAI's standard er 3000, og så kan svaret blive klippet over midt i en ret.

## 2. Installér MenuMate

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Sipper2901&repository=MenuMate&category=integration"><img src="add-to-home-assistant.svg" alt="Tilføj MenuMate til Home Assistant" width="300"></a></p>

1. Tryk på knappen, og bekræft i Marketplace. Første gang skal du forbinde en gratis GitHub-konto.
2. Tryk **Download**, og **genstart Home Assistant**.
3. *Indstillinger → Enheder & tjenester → Tilføj integration → MenuMate*.
4. Skriv, hvem der spiser med, og tryk *Send*. Resten er allerede valgt og kan ændres senere. Sæt hak
   ved *Vis flere valg*, hvis du vil vælge butikker, budget, kost, dage og lister med det samme.

Virker knappen ikke, så se [Installation](../README.md#installation).

## 3. Ret noget senere

Alt fra guiden og en del mere står under *Indstillinger → Enheder & tjenester → MenuMate → Konfigurér*:

- **Personer:** alle, der spiser med. Alder og køn bruges til portionerne.
- **Kost, *Undgå* og basisvarer:** det, I altid har hjemme, fx salt, mel og olie.
- **AI og basisvarer:** vælg AI-opgaven, hvis du har mere end én.

> **Allergi:** MenuMate sorterer på navne og er ikke en sikkerhed. Læs altid opskrift og varer igennem selv.

## 4. Sæt kortet på dit dashboard

Åbn et dashboard → blyanten → *Tilføj kort* → **MenuMate**. Kan du ikke finde det, så luk appen helt, og åbn den igen.

## 5. Lav den første menu

<img src="img/top.png" width="260" align="right" alt="Toppen af kortet med valg">

1. Skriv det, I har hjemme, under **Lager**, fx `2 kg kartofler, 6 æg, mælk`. Så bruges det først.
2. Vælg dage og tid under **Menu**.
3. Tryk **Ny menu**, og vælg *Fra i dag til søndag* eller *Fra næste mandag*.
4. Vent. En AI i skyen er som regel hurtig; en lokal kan være flere minutter om det. Du kan lukke appen imens.

Er der en ret, I ikke vil have, så åbn den, og tryk **Byt ret**.

<br clear="right">

## 6. Køb ind og lav maden

<p>
<img src="img/indkoeb.png" width="230" alt="Indkøbslisten">
<img src="img/ret.png" width="230" alt="En ret med ingredienser og trin">
<img src="img/lager.png" width="230" alt="Lageret">
</p>

- **Indkøb:** kryds af i butikken. Det købte lægges selv på lageret. Læs listen igennem først; varerne er
  fundet ud fra navnet.
- **Menu:** tryk på en ret for mængder til jer og fremgangsmåde. Tryk **Lavet**, så trækkes det brugte fra lageret.
- **Lager:** tryk − eller +, og skriv det tal, der skal stå.

## 7. Kager, desserter og egne opskrifter

<p>
<img src="img/hent.png" width="230" alt="Hent en opskrift">
<img src="img/opskrift.png" width="230" alt="En opskrift">
<img src="img/hjemme.png" width="230" alt="Har I det hjemme?">
</p>

1. **Opskrifter → Ny opskrift.** Indsæt et link, tag billeder af en kogebog, eller skriv den selv. Se den igennem, og gem.
2. **Lav indkøbsliste.** Vælg dag, og skriv, hvor mange den er til.
3. **Har I det hjemme?** Tryk *Har vi* eller *Mangler*. Det, der mangler, kommer på listen.
4. **Bland med en anden** samler fx bunden fra én kage og cremen fra en anden.

Under *Ret* kan en opskrift få flere typer og jeres eget billede (valgfrit). Fanerne flytter du under 🎨.

En slettet opskrift ligger i skraldespanden nederst på fanen i 30 dage. Dér kan I også gemme alle opskrifter i en fil og
hente dem ind igen, fx i en ny Home Assistant.

## 8. Økonomi (valgfrit)

<img src="img/oekonomi.png" width="230" align="right" alt="Økonomi">

Sæt et budget, og skriv beløbet fra kvitteringen, eller tag et billede af den. Så kan I se, hvad maden koster.
Priser mærket *skøn* er gæt, indtil der er en kvittering.

<br clear="right">

## Hvis noget driller

| Problem | Gør sådan |
| --- | --- |
| *Der er ingen AI-opgave at bruge* | Lav trin 1, og vælg den under *Konfigurér → AI og basisvarer* |
| *AI-opgaven fejlede* | Læs resten af beskeden. Tit er det nøglen, manglende betaling, en daglig grænse, eller en Ollama-server, der er slukket |
| *Ingen læsbar JSON* eller for få retter | Sæt antallet af tokens op (trin 1), eller brug en større model |
| Billeder kan ikke læses | Modellen skal kunne se billeder, og din bruger skal være administrator |
| Et link kan ikke hentes | Nogle sider blokerer for det. Tag et skærmbillede, og brug *Fra billeder* |
| Kortet ligner den gamle version | Tryk på det gule mærke *genindlæs*, eller luk appen helt |

Se, hvad der bliver sendt til AI'en, med kortet `custom:menumate-log-card` og *Hvad bliver sendt hvorhen* i
[README](../README.md#hvad-bliver-sendt-hvorhen). Fandt du en fejl, så skriv den under
[Issues](https://github.com/Sipper2901/MenuMate/issues).

**Husk sikkerhedskopi:** menu, lager, opskrifter og kvitteringer ligger kun i din egen Home Assistant. Slå automatiske
sikkerhedskopier til under *Indstillinger → System → Sikkerhedskopier*.
