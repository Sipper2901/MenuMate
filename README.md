<p align="center"><img src="docs/logo-wide.svg" alt="MenuMate – madplan med tilbud" width="420"></p>

*[English version](README.en.md)*

### 👉 [Kom i gang: guide fra start til slut med billeder](docs/guide.md)

[![Version](https://img.shields.io/github/v/release/Sipper2901/MenuMate?label=version)](https://github.com/Sipper2901/MenuMate/releases/latest)

MenuMate laver ugens aftensmad til jeres husstand i Home Assistant, regner portionerne ud
for hver enkelt i familien og sætter varerne på en indkøbsliste – gerne dem, der er på
tilbud i butikkerne i nærheden.

<p align="center">
<img src="docs/img/menu.png" width="210" alt="Ugens retter">
<img src="docs/img/indkoeb.png" width="210" alt="Indkøbslisten">
<img src="docs/img/opskrifter.png" width="210" alt="Opskrifter">
<img src="docs/img/moerk.png" width="210" alt="Mørkt tema">
</p>

**Virker med** Ollama (gratis, på din egen computer), Google Gemini, OpenAI, Claude, OpenRouter og andre, der giver en
*AI-opgave* i Home Assistant. Noget er gratis, andet koster pr. brug: se
[hvad de forskellige koster](docs/guide.md#1-vælg-en-ai--gratis-eller-betalt).

> **Status: tidlig version.** Den bruges i hverdagen, men kun i ganske få hjem indtil nu.
> Se [Begrænsninger](#begrænsninger).

## Hvad den kan

- **Allergier pr. person:** skriv, hvad hver person ikke tåler, under *Allergier* på kortet: de 14
  allergener fra EU, laktose eller jeres eget, fx *kiwi*. Retter med det bliver altid afvist, uanset om
  de kommer fra AI'en, jeres egne opskrifter, et bytte eller *Ret retten*. Koden læser navn,
  ingredienser og trin og afviser hellere en ret for meget. Står der allerede noget farligt på
  menuen, kommer der en advarsel. **Læs altid varedeklarationen:** MenuMate kan ikke se spor af
  allergener eller indholdet i færdigvarer.
- **Lav én gang, spis tre:** vælg *Ekstra til fryseren* på en ret, og lav 1-4 ekstra måltider til jer alle.
  De kommer med på indkøbslisten. Når retten er lavet, ligger måltiderne under *Lager* og kan lægges
  på en anden dag. Så skal der hverken købes ind eller laves mad. Med *Fast dag til fryseren* sker det
  fx hver søndag, og kokken vælger en ret, der er god at fryse.
- **Gem en god uge:** *Gemte uger* på kortet gemmer retterne på menuen. Et tryk lægger dem på resten af
  ugen eller på næste uge, på de samme ugedage. Tilbud, priser og indkøbsliste er dagens, og AI'en bruges
  ikke. Gæster, dage ude og mad fra fryseren bliver stående, og en ret, nogen ikke tåler, bliver sprunget over.
  Er mange af varerne til en gemt uge på tilbud, får I et forslag om at bruge den, højst én gang om ugen.
- **Ugens næring:** kalorier, protein, fedt og kulhydrat pr. aftensmad i gennemsnit, hvor mange aftener der
  er fisk, og hvor meget grønt der er. Kortet siger, hvor mange af aftenerne tallene bygger på.
- **Madpakker:** kokken laver én til hver dag ud fra aftensmaden dagen før og det, I har hjemme.
  Mængden følger, hvem der skal have den, og varerne kommer på indkøbslisten.
- **Indkøbslisten uden forbindelse:** ryger nettet i butikken, kan I stadig krydse af og skrive varer
  på. Det bliver sendt, når I er på nettet igen. Siden eller appen skal være åben, når forbindelsen
  ryger, for Home Assistant kan ikke åbnes helt uden net.
- **Del en opskrift:** tryk *Del* på en opskrift, og send den som tekst, link eller QR-kode. Linket
  virker i 7 dage, viser kun den ene opskrift og kan stoppes igen. Får du en opskrift i en besked, så
  sæt teksten ind under *Fra en besked*.
- **Enkel visning:** tryk *Enkel visning* nederst på kortet, så er der kun aftensmaden, indkøbslisten
  og lageret. Den vælges på hver skærm eller med `view: simple`.
- ♻️ **Brug det op:** ét tryk laver en hel menu af det, I har hjemme, også fra fryseren. Kokken laver
  flere forslag, end der er brug for, og de retter, der bruger mest op og kræver færrest indkøb, bliver
  valgt. Bagefter står der, hvor meget af lageret menuen bruger, og hvor få ting I skal købe.
- 👥 **Gæstekort:** lav et kort til mormor eller familien Holm med det, de ikke tåler, og det, de ikke kan
  lide. Tryk på kortet, når de kommer. Så holder kokken sig fra det og laver noget andet, end de fik de
  tre seneste gange. MenuMate skriver selv på kortet, hvad der kom på bordet. Navnene bliver ikke sendt til AI'en.
- **Aften med gæster:** skriv dato, hvor mange der kommer, og hvad de ikke tåler. Kokken laver hovedret og
  gerne forret og dessert. Har I [BarMate](https://github.com/Sipper2901/BarMate) (0.7.0 eller nyere),
  vælger den drinks, og alt kommer på den samme indkøbsliste. Har I
  [RoomMate](https://github.com/Sipper2901/RoomMate) (0.8.0 eller nyere), tændes hyggelyset, når
  gæsterne kommer. En ny menu rører ikke aftenen.
- **Kogetilstand:** tryk *Kogetilstand* på en ret, og se ét stort trin ad gangen på hele skærmen.
  Står der "kog i 12 min", starter ét tryk uret. Skærmen holdes tændt, når Home Assistant åbnes med
  https. Urene kører i Home Assistant, så de ringer på telefonen, selvom kortet er lukket.
- **Lys i køkkenet:** vælg nogle lamper, så blinker de, når uret ringer.
- **Familien stemmer:** alle kan give 👍 eller 👎 til dagens ret og de andre forslag. *Bed dem
  stemme* sender en besked med link. Menuen skifter først, når nogen trykker *Brug vinderen*.
- **Vin til maden:** har I også [BarMate](https://github.com/Sipper2901/BarMate) (0.3.0 eller nyere),
  får hver ret knappen *Hvad passer til?*. Den viser flasker fra jeres egen bar. Vælg et glas, to
  eller hele flasken, så trækkes det fra i BarMate, og det kan fortrydes. Uden BarMate vises
  knappen ikke.
- **Scan stregkoden:** læg varer på lageret med kameraet eller ved at skrive tallene. En vare, I har
  rettet navnet på, huskes til næste gang.
- **Prisvagt** (slå til): besked, når noget, I tit køber, er mindst 30 % under normalprisen.
- **Vægskærm:** `view: wall` viser aftenens ret i stort format og tæller ned til, I skal i gang.
- **Har I stadig det?** MenuMate spørger, om en vare stadig er på lageret: efter 3 dage for fersk kød,
  5 for brød, 7 for grønt, 10 for mælk, 21 for kartofler, løg, æg og ost og 90 for tørvarer og frost.
  Svar på telefonen eller kortet. Tiderne kan ændres, og hver vare kan få sin egen dato (tryk på den
  under *Lager*). De siger ikke, hvor længe maden kan holde sig.
- **Klar på ét minut:** én side med navne og et tryk. Resten har gode standardvalg, og bagefter viser kortet, hvad der mangler til den
  første menu.
- **Slettet ved en fejl?** Sættes MenuMate op igen, kan den hente de gamle indstillinger, lager og
  økonomi. Adgangskoder og nøgler gemmes ikke. En opdatering ændrer aldrig jeres indstillinger.
- **Ugens opgørelse:** hvad I brugte, sparede på tilbud og reddede fra skraldespanden. Står under
  *Økonomi* og kan sendes søndag kl. 19.
- **Priskontrol:** koden sammenligner ugens avis med butikkens egne priser. Hver vare får et
  mærke: *bekræftet to steder*, *butikkens egen pris*, *kun fra eTilbudsavis* eller *skøn*. Siger
  avisen og REMA noget forskelligt om samme vare, bruges REMA's pris, og begge står på varen. Der
  står også, hvis tilbuddet ikke er billigst pr. kg, og hvis varen er mindst 5 kr. billigere i en
  anden butik.
- **Gennemgå med AI:** knappen i *Indkøb* virker på både menuens og jeres egne varer, også uden en
  ugemenu. AI'en leder efter forkerte varer, dubletter, bedre
  søgeord og billigere valg. Den får ingen priser at se og må ikke skrive nogen; koden slår dem op
  og fjerner forslag, der ikke er billigere, ikke er samme slags vare eller ikke passer til kosten
  og *Undgå*. Du ser både det, kokken først tænkte på, og forslaget, og intet ændres, før du
  trykker *Brug*. Et bytte kan fortrydes på listen. Kan også køre efter den automatiske menu (*AI
  og basisvarer*, fra som standard). *Regn indkøbslisten om* virker som før uden AI.
- **Samme vare står kun ét sted:** *fløde* og *piskefløde* er samme vare og bliver til
  *piskefløde*; det samme gælder fx *kyllingebryst* og *kyllingebrystfilet*. *Madlavningsfløde* er
  altid sin egen vare.
- **Ret fra køl eller frys:** tryk *Ret fra køl eller frys* på *Menu*-fanen, og vælg, hvor maden
  skal komme fra: *begge dele*, *køleskab og skab*, *fryser* (det, der er markeret med ❄️) eller
  *kun det, jeg skriver*. Skriv gerne det, der ikke står på lageret, og få én ret til i dag. Skal
  noget tø op først, står det på retten. Kokken laver to forslag og vælger det, hvor
  der mangler mindst. *Skriv på listen* sætter det manglende på indkøbslisten, og *Lavet* trækker
  det brugte fra lageret. Ugens menu ændres ikke.
- **Køleskab før fryser:** menuen bygges først over det i køleskab og skab. Det i fryseren må gerne
  bruges, men haster ikke. Vil I hellere tømme fryseren, så slå *Brug også det i fryseren først*
  til under *Lager*. En ret, I har fået for nylig, må komme igen, når den bruger friske varer op
  (kan slås fra); retter, nogen ikke kan lide, er stadig spærret.
- **Ret retten:** åbn en ret, skriv fx *uden rødkål*, og tryk *Ret retten*. Retten bliver, og kun det
  ændres. Koden kontrollerer, at det er væk, og at det stadig er samme ret; ellers bliver menuen, som
  den var. Kortet viser, hvad der kom til og fra, og det kan fortrydes. *Byt ret* giver en helt ny.
- **Kvitteringer med varer:** tag et eller flere fotos under *Økonomi* (de samles på kortet, til I
  trykker læs, som én lang kvittering eller hver for sig), eller vælg billeder. AI'en læser butik, dato, total og
  linjer og finder bagefter ud af, hvad hver linje er. Maden lægges på lageret (samme indstilling som
  for det afkrydsede), varer på listen krydses af, og kortet viser, hvor langt den er, også hvis appen
  har været lukket. Kan datoen ikke læses, står der *Mangler dato*, og I kan skrive den. Den samme
  kvittering tæller ikke to gange. Betalte priser huskes til kommende skøn, når vægten står på
  kvitteringen, eller varen ellers er ukendt; tilbud og skæve priser springes over. En kvittering afløser kun skønnet for det, der er købt i samme butik
  de dage; resten tæller stadig med. Slettes kvitteringen, tages varerne af lageret igen.
- **Se, hvad pengene går til:** *Brugt og købt* under *Økonomi* deler det købte op i kød, fisk, frugt, grøntsager,
  mejeri, slik og 23 andre slags, med beløb for en uge, en måned eller et år. Tryk på en af dem for at se
  varerne. Det bygger på jeres kvitteringer, og ellers på et skøn ud fra det, I har krydset af.
  For hver slags ser I også de sidste seks måneder og kan sætte en grænse om måneden. I får besked, når
  80 % er brugt, og når grænsen er nået.
- **Smidt ud:** skal en vare på *Lager* i skraldespanden, så tryk 🗑. Varen ryger af lageret, og *Brugt og købt*
  viser, hvad madspildet cirka har kostet. Det står også i ugens rapport.
- **Ret en kvittering:** tryk på kvitteringen for at se linjerne, og tryk på en linje for at rette navn,
  mængde, pris eller kategori eller slette den. Mangler der en vare, kan den tilføjes. Lageret følger med, og rettelsen huskes til næste gang. Hos REMA 1000 findes
  varerne i kædens eget sortiment ud fra pris og tekst, så navn og vægt bliver rigtige; er der tvivl,
  bruges AI'ens bud, og ukendte linjer får et spørgsmålstegn i stedet for et gæt.
- **Fjern en ret helt:** åbn retten, og tryk *Fjern retten*. Kun den del af indkøbet, retten skulle
  bruge, forsvinder; det, andre retter også bruger, bliver stående med deres mængde, og det, I har købt,
  bliver på lageret. Det kan fortrydes i en time. *Sprunget over* og *Vi spiser ude* retter listen på samme måde.
- **Tjek, at det passer:** knappen under *Økonomi* sammenligner kvitteringer, afkrydsede varer, lager og
  indkøbsliste. Den finder skøn uden kvittering, dobbelte kvitteringer, linjer, der ikke passer med beløbet,
  og købt mad, der er væk fra lageret, og du vælger, hvad der skal ske. En enkelt vare kan også lægges på
  lageret igen fra linjen på kvitteringen.
- **Købte varer:** under *Økonomi* kan I bladre mellem uger, måneder og år og se, hvad I har brugt og købt, og
  hvilke butikker I har handlet i og hvornår.
- **Afkrydsede varer bliver stående:** de streges over, til I trykker *Slet de afkrydsede* eller *Slet
  hele listen*. Må MenuMate skrive på jeres almindelige liste, slettes varerne også dér.
- **Skriv det, I mangler, og MenuMate finder butikkerne:** skriv varerne i feltet øverst på
  indkøbslisten. De venter, til I trykker *Det er alt – find butikker*. Så lægges hver vare, hvor den er
  billigst af de butikker, I handler i alligevel (ugens og de faste). En anden butik inden for jeres
  radius kommer kun med, når mere end 3 varer er billigere dér (og *Højst antal butikker* gælder stadig).
  Varer uden pris lægges i hovedbutikken. Varer fra jeres almindelige indkøbsliste er med; skriv fx
  *smør (REMA)* for selv at vælge.
- **Mængder på egne varer:** skriv fx *5 appelsiner*, *500 g løg*, *mælk 2 l*, *2 x 1,5 l cola* eller
  *2 smør*, så regnes det om til hele pakker, fx *2 × 200 g smør (REMA 1000)*. Skriver I *øko*, bliver det
  kun økologiske varer, og frugt og grønt bliver aldrig til juice. Findes en vare slet ikke, retter
  AI'en stavefejl, og kortet viser, hvad I selv skrev. Kæder uden faste priser (fx Coop) kan kun
  sammenlignes på det, de har på tilbud.
- **Priser på egne varer:** det, I selv skriver på listen (også på jeres almindelige indkøbsliste), får
  selv en pris lidt efter: ugens tilbud, butikkens egen pris eller et skøn (vist med ~). Det sker
  uden AI, medmindre varen ikke findes (se *Skriv en vare*). Kendes den ikke, står der ingen pris. *Opdatér priser* slår dem op igen.
- **Egne varer i økonomien:** krydser I en vare af, I selv har skrevet på, tæller den med, også når det
  sker på jeres almindelige indkøbsliste. Har varen ingen pris, kan I skrive, hvad den kostede.
- **Besked om ændringer:** vælg en eller flere mobiler på kortet, og tryk *Send besked*. Valget huskes
  ikke, så der sendes kun, når I beder om det. Ændringer står også under *Notifikationer* i Home
  Assistant, uden push (kan slås fra under *Automatisk menu*).
- **Besked i butikken (fra som standard):** fold den ud nederst på indkøbslisten, slå den til, og vælg en
  eller flere mobiler til hver person. Den er til, indtil I slår den fra. Står personen ved en
  dagligvarebutik i 3 minutter, får kun de mobiler det, der mangler, med det til
  netop den butik først. Hjemme giver ingen besked, og andre steder, fx arbejde, kan vælges fra. Den
  samme butik giver højst én besked på 3 timer. Butikkerne hentes fra eTilbudsavis for området om
  hjemmet; jeres positioner bliver i Home Assistant.
- **Fortæl kokken hvorfor:** tryk fx *Tog for lang tid*, *Manglede smag* eller *Børnene kunne lide den*
  på en ret, eller skriv en kommentar. Kokken får det nyeste at vide, hver gang der laves en menu, i et
  halvt år. Under *Faste dage, hver uge og maskiner* står, hvad han har hørt, og det kan glemmes igen.
- **Hvor langt er kokken?** Bjælken viser ca. hvor mange procent der er lavet, og hvor længe der er
  tilbage. Tempoet måles forfra, hver gang kokken går i gang, så tiden følger med, når I får en hurtigere
  model eller bedre hardware. Indtil det første svar er kommet, gættes der ud fra sidste gang. Første
  gang, og når I har skiftet AI eller model, mangler tiden, til det første svar er kommet.
- **Kokkens samtale (et kort for sig selv, fra som standard):** tilføj kortet *MenuMate: Kokkens
  samtale* (`type: custom:menumate-log-card`), og slå det til på kortet. Så kan man se det, der sendes
  til AI'en, dens svar, og hvorfor en ret blev sorteret fra. De seneste 20 svar gemmes i hukommelsen,
  ikke i databasen, og slettes ved genstart, eller når det slås fra.
- **Mangler der noget?** Bruger trinene en vare, der ikke står i ingredienserne, spørger kortet, om I
  har den. *Skal købes* sætter den på listen med pris; er mængden ikke nævnt, er den et gæt. Står
  varen på lageret eller blandt basisvarerne, spørges der ikke.
- **Køkkenmaskiner:** skriv, hvad I har, enten bare typen (*pizzaovn*, *airfryer*) eller modellen
  (*Ooni Koda 16*). Kokken får det at vide og må bygge en ret eller to op om dem. Retter, der kræver
  en maskine, I ikke har, bliver afvist. Ovn og komfur er med fra start og kan slettes.
- **Faste dage (fra som standard):** skriv frit, hvad en ugedag skal være, fx *fredag = pizza* eller
  *tirsdag = noget med fisk*. Tomme dage vælger kokken selv.
- **Hver uge:** fx *kød 3, kylling 2, fisk 1, suppe 1*. Kokken laver mindst så mange på hver menu.
- **Tema for næste menu:** vælg fx *Italiensk* på kortet, eller skriv selv. Uden et valg bestemmer
  kokken, og temaet gælder kun én menu.
- **Hvorfor denne ret?** Under hver ret står, hvorfor den kom med: en fast dag, noget fra lageret,
  et tilbud. Det skrives af koden, ikke af AI'en.
- **Indkøbslisten i REMA 1000-appen (valgfrit):** tilføj en eller flere REMA-konti under
  *Konfigurér*, og vælg på kortet, hvem listen skal over til. Der slettes aldrig noget på REMA's
  liste, og sendes den igen, bliver intet dobbelt. Kortlægningen af REMA's kald er lavet af
  [ha-rema1000](https://github.com/Dinnsen/ha-rema1000) (MIT).
- **Besked om at tø op:** tryk ❄️ ud for det på lageret, der ligger i fryseren (eller skriv
  *1 kg hakket oksekød (frost)*). MenuMate skriver, hvor længe det ca. skal tø op i køleskabet, og
  hvilken dag det tidligst kan bruges: et døgn for hakket kød, filet og fisk, og et døgn pr.
  påbegyndt 1,8 kg for store hele stykker som en steg eller kalkun. En ny menu lægger retten på en
  dag, hvor det kan nås, og I får besked kl. 18 den sidste aften, det skal op. Tiden kan ændres
  eller slås fra under *Lager*.
- **Hvem laver mad (fra som standard):** slå det til i kortet eller under *Menuen*, og vælg en
  person pr. dag eller fast hver uge. Har personen fået valgt en telefon, går beskederne om at gå
  i gang og tø op dertil.
- **Rigtige priser i Netto, føtex og Bilka (valgfrit):** med jeres egen gratis nøgle fra Salling
  Group bruges prisen i jeres egen butik. Der følger ingen nøgle med; den gemmes kun i jeres Home
  Assistant. Guide: [`docs/salling.md`](docs/salling.md).
- **Madspild (samme nøgle):** passer en vare med kort dato til noget på indkøbslisten, står den
  under varen med pris og antal, og hele listen kan ses nederst i *Indkøb*. Starter menuen i dag
  eller i morgen, får AI'en besked om dem, og retterne med dem kommer først. Vælg selv, om I vil
  have én besked om dagen.
- **REMA 1000's rigtige priser:** MenuMate henter REMA's sortiment én gang om dagen, så varer uden
  tilbud får butikkens egen pris i stedet for et skøn. Under varen står *REMA-pris* og navnet på
  den vare, prisen gælder. Bruges, når REMA er i nærheden, men ikke hvis I kun har valgt andre
  faste butikker. Kan slås fra under *Tilbud og butikker*. Kan priserne ikke hentes, bruges de
  seneste (højst 30 dage gamle), ellers et skøn, og det står på menuen. Prøv det med handlingen
  `menumate.check_rema_prices`.
- **Magert hakket kød, når maden er fedtfattig:** har I valgt *Fedtfattig*, vælges butikkens
  magreste hakkede kød (fx 4-7 % hos REMA). Er noget andet på tilbud og billigere, vælges det.
  Uden *Fedtfattig* vælges det billigste til den mængde, I skal bruge.
- **Vælg dagene, når du laver en ny menu:** tryk *Ny menu*, og vælg *Fra i dag til søndag* eller
  *Fra næste mandag*. Datoerne står på knapperne. Den anden uges retter bliver stående, og det, I
  mangler at købe til dem, er stadig på listen. Knappen *Lav ugens menu* laver resten af ugen, og
  i weekenden næste uge.
- **Vi spiser ude:** åbn en dag og tryk *Vi spiser ude*, så tages retten af menuen, og
  indkøbslisten regnes om uden AI'en. *Ude hver fredag* slår også ugedagen fra fremover. Dagen
  står som *Vi spiser ude* med *Fortryd*, og en ny menu springer den over
  (`menumate.eat_out`).
- **Kold mad, men ikke for tit:** vælg under *Menuen*, hvor mange kolde retter (smørrebrød,
  rugbrød med pålæg, kold salat) en menu højst må have. Standard er 1, og 0 betyder kun varm
  aftensmad. Kolde retter vises med ❄️.
- **Dage uden aftensmad:** laver I selv maden juleaften eller på andre bestemte datoer, så skriv
  dem under *Menuen* (fx *24.12, 31.12, 5.1.2027*). Ellers laves der mad på alle de dage, I har
  valgt.
- **Rene varenavne:** skriver AI'en et navn fra avisen som *COMBINO Pasta i bronzeform* eller
  *KYLLINGEBRYSTFILET*, bliver det til *pasta* og *kyllingebrystfilet*, så varen kan findes.
- **Mangler noget i opskriften?** Nævner fremgangsmåden en vare, der ikke står i
  ingredienserne (fx broccoli), står der en advarsel på retten.
- **Bakkestørrelser kan rettes** under *Tilbud og butikker* (standard 450, 700, 800 g). Kød, der
  bliver tilovers, får en holdbarhed på 3 dage på lageret, så det kommer først i næste menu.
- **Kød i hele bakker:** kød købes i bakker på 450, 700 eller 800 g, så skal menuen bruge 500 g
  hakket oksekød, står der *700 g* på listen med en note om, at 200 g kommer på lageret. Listen
  viser altid det, der skal i kurven (fx *2 × 400 g hakket oksekød* eller *5 stk broccoli*), og
  under varen står, hvor meget menuen bruger. Det
  samme gælder mælk, fløde, pasta og andre varer i faste pakker. Krydser du varen af, kommer
  hele bakken på lageret, og når retten er lavet, står resten tilbage til en anden ret. Skønnet
  over prisen er for det, du faktisk betaler.
- **Andre forslag uden at vente:** i sparemodus laver kokken flere retter, end der skal bruges.
  De, der ikke kom med, står nu under *Andre forslag* på hver dag (med tid og pris), og *Brug
  den* bytter med det samme, uden AI'en. Den gamle ret bliver et forslag i stedet.
- **Godkend fra telefonen:** beskeden om ugens menu har knapperne *Godkend* og *Byt dyreste
  ret*. Slå *Vent med at skrive varerne på din liste, til menuen er godkendt* til under
  *Lister*, så kommer menuens varer først på din almindelige liste, når du har godkendt den (i
  beskeden, i kortet eller med `menumate.approve_menu`).
- **Travle dage fra kalenderen:** vælg en eller flere kalendere under *Menuen*. Har I en aftale
  omkring spisetid, får dagen en ret, der højst tager *Nem aften*-tiden, og dagen viser 📅 og
  aftalen. Heldagsaftaler tæller ikke.
- **Lærer af jeres bedømmelser:** har en ting været i to eller flere retter, nogen ikke kunne
  lide (og ikke i et hit), står den under 🧠 *Lært* i kortet. AI'en bliver bedt om helst ikke
  at bruge den (uden navne), og + sætter den på *Undgå*.
- **Kvittering fra et billede:** tryk *Læs fra billede* under *Kvitteringer*, og tag et billede
  af bonen. AI-opgaven læser totalen og linjerne (kræver en model, der kan se billeder, fx
  `llava` eller `gemma3` i Ollama). Totalen bliver en kvittering, og linjer, der sikkert passer
  til en vare på listen, bliver varens betalte pris. Billedet slettes bagefter.
- **Dagens ret alene:** `view: today` viser kun dagens ret med opskrift, til fx en skærm i
  køkkenet.
- **Advarsel om budgettet:** kan resten af indkøbslisten ikke nå at være i månedens budget, står
  det på menuen og i beskeden om ugens menu.
- **Stemmestyring:** sig flere ting på én gang til Home Assistants Assist, fx *Sæt mælk og kaffe på
  listen, vi har brugt smør, og vi spiser ude på fredag*. Der skal ikke sættes noget op. Alt det, I kan
  sige, står i [`docs/assist.md`](docs/assist.md).

- **Opskrifter:** fanen *Opskrifter* samler jeres egne: kager, desserter, brød, tilbehør, drikke og mad.
  Hent en opskrift fra et link, tag billeder af en kogebog (kræver en AI-model, der kan se billeder), eller
  skriv den selv. Man ser den altid igennem, før den gemmes, og det, der ikke kunne læses, er markeret.
  Søg, og sortér efter type, mærker og favoritter. En slettet opskrift ligger i skraldespanden i 30 dage og kan gendannes.
  Opskrifterne kan gemmes i en fil og hentes ind igen, og der står en advarsel, hvis en opskrift indeholder noget,
  I har skrevet under *Undgå*. *Bland med en anden* samler fx bunden fra én kage og
  cremen fra en anden til en ny opskrift.
  En opskrift kan have flere typer på én gang, fx både aftensmad og dessert, og I kan give den jeres eget billede
  (valgfrit), også hvis den er hentet fra et link. Kalorier, protein, fedt og kulhydrat regnes ud som på
  madplanen, og der står, hvilke varer der ikke er regnet med.
- **Flyt fanerne:** tryk på 🎨, og flyt *Menu*, *Indkøb*, *Lager* osv. med pilene. Den første fane åbner, når kortet
  vises. Det gælder den skærm, du står ved. Skal det gælde alle, så skriv fx `tabs: [shopping, menu]` på kortet.
- **Lav indkøbsliste til en opskrift:** vælg dag, og skriv, hvor mange den er til. Mængderne bliver kun regnet
  om, hvis du skriver et andet tal end opskriftens. Den står på dagen sammen med aftensmaden (eller i stedet
  for den), og varerne kommer på indkøbslisten. Det, MenuMate regner med, at I har (faste varer og lager),
  spørger den til: *Har vi* eller *Mangler*, og det, der mangler, kommer på listen.
- **Egne opskrifter:** gem jeres egne retter (navn, tid, ingredienser og fremgangsmåde) i
  kortet, eller gem en ret fra menuen, I kunne lide. Vælg, hvor mange af dem der højst kommer på
  en ny menu (standard 2); AI'en laver resten. Hits kommer først, og spist-for-nylig, kost og
  undgå-listen gælder også for jeres egne retter.
- **Spisetid og besked om at gå i gang:** skriv, hvornår I spiser (fx 18:00). Så får I besked
  med aftenens ret og hvornår I skal starte, og dagen viser *Start kl. …*.
- **Betalt pris:** tryk på prisen ved en vare, I har købt, og skriv, hvad den kostede. Økonomien
  bruger beløbet, og prisen huskes, så skønnet over normalprisen passer bedre næste gang.
- **Navnet skal passe med ingredienserne:** en ret, der hedder «… med pasta», men ikke har pasta
  i ingredienserne, afvises. Står sådan en ret allerede på menuen, vises en advarsel med *Byt ret*.
- **Beskeder til flere telefoner:** vælg modtagerne i en rulleliste i indstillingerne.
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
  En butik, der ikke er fast, kommer kun med, hvis der skal købes mindst 3 varer dér; ellers
  købes varerne i de faste butikker, så man ikke skal en tur i fx Lidl efter én ting.
- **Kost og smag:** børnevenlig, fedtfattig, højt proteinindhold, kulhydratfattig, vegetarisk,
  vegansk, glutenfri, laktosefri, uden svinekød, én gryde og ekstra grønt. Hvor krydret maden må
  være: ikke krydret, mild, middel, stærk eller meget stærk. *Vegetarisk*, *vegansk*,
  *glutenfri*, *laktosefri* og *uden svinekød* kontrolleres også af MenuMate selv, så en ret med
  kød, almindeligt mel eller mælk bliver afvist, selv om AI'en glemmer det. Skriv den fulde vare i
  jeres egne opskrifter, fx *glutenfri pasta*. Læs altid på pakken.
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
- **Lager, der bruges først:** skriv, hvad I har hjemme, fx `2 kg kartofler, 6 æg, mælk`
  (i kortet, på en todoliste eller med en handling). AI'en får lageret **øverst i opgaven**,
  før tilbuddene, med mængder og udløbsdato, og retterne bygges ud fra det. Det, der ikke kom
  med i menuen, står som en note, og det, der er på lager, står ikke på indkøbslisten. Skrives
  lageret om efter menuen er lavet, regner *Regn indkøbslisten om* den om uden AI.
- **Gæster og fravær på en dag:** kommer der gæster, eller er I færre end normalt? Åbn retten i
  kortet → *Hvem spiser med?* → ekstra voksne/børn og/eller meld en person fra. Mængder, pris og
  indkøbsliste regnes om for den dag, uden at AI'en laver nye retter.
- **Økologi og opskrifter i detaljer:** vælg *Helst økologisk* eller *Kun økologisk* (MenuMate
  leder efter økologiske tilbud og siger det, hvis der ingen er), og *Detaljerede opskrifter*
  med ovntemperatur, program, tider og mængder i hvert trin.
- **Dansk eller engelsk:** vælg sproget i indstillingerne, så er alt på det sprog: noter,
  fejl, indkøbsliste, kortet og opskrifterne fra AI'en. På engelsk står det danske varenavn i
  parentes på indkøbslisten, så varen kan findes i butikken.
- **Én indkøbsliste pr. butik, i den rækkefølge man går:** hver butik får sin egen
  todoliste (fx *Indkøb REMA 1000*), og varerne står fra butikkens start (frugt og grønt, brød)
  til kassen (kød, mejeri, frost). Rækkefølgen kan ændres i indstillingerne. Varer uden tilbud
  hører til den butik, der alligevel har flest af ugens varer (eller din faste butik).
- **Din almindelige indkøbsliste:** vælg en eksisterende todoliste (fx `todo.shopping_list`)
  under *Lister*. Varerne derfra kommer med på MenuMates lister, sorteret i butikkens
  rækkefølge, og sætter du flueben i MenuMate, sættes det også på din egen liste.
- **Menuens varer på din egen liste (valgfrit):** slå *Skriv også menuens varer på din liste*
  til under *Lister*, så står menuens varer også på din almindelige liste, fx så de virker i
  appen og med de notifikationer, du har bygget på listen. Hver vare står med butikken i
  parentes, fx *500 g hakket oksekød (REMA 1000)*. Flueben og sletninger går begge veje: krydser
  du af i appen, er det krydset af i MenuMate, og sletter du en vare dér, fjernes den også fra
  MenuMates lister. Når der laves en ny menu, fjerner MenuMate sine gamle varer og skriver de
  nye. Dine egne varer slettes aldrig, men får navn, mængde og butik, når de er fundet. Slår du det fra eller vælger en anden liste, tager
  MenuMate sine varer af den gamle liste igen.
- **Tilbud, der kan ses:** under hver ret står det pr. vare, om den er *på tilbud* (grøn,
  med butikkens navn), *normalpris* eller *på lager*.
- **Kokken kokkerer – og kan stoppes:** mens menuen laves, står der, hvad kokken laver, fx
  *Kokken smager på saucen · beder AI'en om 4 retter mere – har 3 af 7* eller *finder priser på
  24 varer til 7 retter*. Giv kokken et navn under *Menuen* (fx *Bent*), så står der det i
  stedet. **Stop** i kortet (eller `menumate.stop_generation`) stopper den, og den gamle menu
  bliver stående.
- **Vælg dagene:** kun hverdage, alle 7 dage eller de dage, du vælger (i kortet eller under
  *Menuen*). Der laves én ret pr. valgt dag.
- **Stor ret med rester (fra som standard):** slå det til, så laves én ret om ugen i dobbelt
  portion, og resterne spises dagen efter. Vælg dagen, eller lad det være en tilfældig dag. AI'en
  bliver bedt om mindst én ret, der er god som rester, og der købes ind til begge dage.
- **Ønsker til næste menu:** skriv fx *noget med laks og en suppe* i kortet (eller i
  tekstfeltet *Ønsker til næste menu*). Det bruges én gang og ryddes, når menuen er lavet. Faste
  ønsker, der gælder alle menuer, har sit eget felt.
- **To mængder af samme vare:** har I både `200 g` og `1 pose` ærter, står begge på lageret, og retterne bruger den, der
  passer til opskriften. Ret én af dem ved at skrive tallet med den enhed.
- **Lageret holder sig selv opdateret:** tryk på **−**, **+** eller mængden, og skriv
  det tal, der skal stå (10 æg → 9, 0 fjerner den), eller en ændring (`+0,25 l`, `-100 g`). Antal er valgfrit: `rugbrød` betyder,
  at I har noget, så det ikke kommer på listen, og × betyder brugt op.
  Mælk, fløde, olie og den slags står i liter eller ml (`2 mælk` = 2 l),
  mel, sukker og ris i kilo. Tryk **Lavet** på en ret, så trækkes det, den brugte, fra lageret (fx 4 æg
  og 520 g kartofler, også når opskriften tæller stk og lageret gram). Glemmer du det, gør
  MenuMate det selv lige efter midnat. **Sprunget over** betyder, at retten ikke blev lavet: så
  trækkes intet, og retten tæller ikke som spist. Krydser du en vare fra menuen af på
  indkøbslisten, lægges den på lageret (og tages af igen, hvis krydset fjernes). Begge dele kan
  slås fra under *Lager*.
- **Basisvarer, du kan se:** ting, I altid har hjemme (salt, olie, mælk …), står på kortets
  *Lager*-fane. Tryk på en, når den slipper op, så kommer den på indkøbslisten i din faste
  butik. Tilføj nye med et felt i kortet eller med ☆ ud for en ting på lageret.
- **Det vil vi ikke have:** skriv fx *svampe, koriander* under *Undgå* i kortet (eller under
  *Kost og smag*). AI'en får det at vide, og MenuMate afviser selv retter med det og laver nye.
  Nogle ord dækker flere varer: *svampe* er også champignon og kantareller, *fisk* er også laks
  og torsk, og *nødder* er også mandler og cashew. *Løg* er kun almindelige løg – ikke hvidløg,
  forårsløg, rødløg, skalotteløg eller purløg. Dem skriver du for sig, hvis de skal undgås.
- **Det vil vi gerne have:** skriv fx *kylling, citron* under *Bruges gerne* i kortet, så kommer
  det tit i ugens retter. Med ⭐ *Altid* kommer det i alle retter, hvor det passer (fx hvidløg).
  Tryk på en ting på listen for at skifte mellem tit og altid.
- **Chili og krydring hver for sig:** *Chili* er, hvor stærk maden må være. *Krydring* er, hvor
  meget smag og krydderier den skal have (mild, normal, godt krydret, meget krydret).
- **I sæson:** kokken får at vide, hvilke frugter og grøntsager der er i sæson i Danmark nu, og bruger
  dem gerne. Det, I har hjemme, og tilbuddene går forud, og det, I ikke vil have eller ikke tåler, bliver
  aldrig foreslået. Listen står på kortet, og det kan slås fra under *Kost og smag*.
- **Tid pr. dag:** under *Tid* vælger du, hvor lang tid maden højst må tage. Det gælder alle dage,
  men tryk *Pr. dag* for at give fx lørdag og søndag 90 minutter. Hurtige retter lægges så på de
  travle dage, og tager en ret længere end dagens tid, står det i noterne.
- **Byt rundt på retterne:** træk i ⠿ til venstre for en ret, og slip den på en anden dag. Eller
  tryk på ⠿ (eller *Byt dag* i retten), og tryk så på dagen, den skal byttes med. Du bliver
  spurgt, før de byttes. Gæster og rester bliver på dagen, og indkøbslisten regnes om, hvis
  mængderne ændrer sig. Restedage og retter, der er lavet, kan ikke flyttes.
- **Følg opskriften:** tryk på et trin under *Sådan gør du*, når du har gjort det, så bliver det
  krydset af. Det huskes på den skærm, du laver mad efter.
- **Hits giver mere af samme slags:** retter, I har givet *Et hit*, får kokken at vide, så han
  laver et par retter i samme stil – men ikke de samme retter. *Ganske fin* er fint og ændrer
  ingenting. Ved *Ikke for mig* trykker du på navnene på dem, der ikke kunne lide den, eller
  *Alle*.
- **Mælk, I bruger:** vælg sødmælk, letmælk, minimælk eller skummælk i en rullemenu (på kortets
  *Lager*-fane eller under *Kost og smag*). Står der bare *mælk* i en opskrift, bruges jeres mælk.
  Står der en anden frisk mælk, fx *sødmælk*, får du besked på retten og vælger selv: *Brug
  letmælk* eller *Behold sødmælk*. Kokosmælk, kærnemælk, havremælk osv. røres ikke.
- **Foretrukne varer:** fx *mælk = skummælk*. Opskrifter, tilbud og indkøbsliste bruger så
  skummælk, og AI'en får det at vide. *Kokosmælk* er stadig kokosmælk.
- **Egne varer under hver butik:** skriv en vare under en butik i kortets *Indkøb*-fane. Den
  bliver stående, når der laves en ny menu, indtil den er krydset af.
- **Historik:** tryk **Historik** på kortets *Menu*-fane, og bladr uge for uge tilbage. Hver dag
  har retten med opskrift og mængder, om den blev lavet eller sprunget over, jeres bedømmelse og
  hvad den kostede. **Lav igen** sætter retten på ønskerne til næste menu. Vælg selv, hvor længe
  madplanerne gemmes: 3 måneder, ½ år, 1 år (standard) eller 2 år, i kortet eller under
  *Konfigurér*. Kalenderen viser også de tidligere uger.
- **Normalpriser på varer uden tilbud:** en vare, der ikke er på tilbud, får et skøn efter
  mængden: 2 kg oksekød skønnes til ca. 190 kr., ikke det samme som 300 g. MenuMate slår først
  varen op igen med de billigste priser først, så butikkernes faste priser (fx REMA 1000 og føtex)
  findes. Ellers bruges den pris, MenuMate senest har set for varen, og ellers en tabel med
  almindelige normalpriser. På kortet står skønnede priser med *~* foran.
- **Prishukommelse:** de priser, MenuMate ser, huskes i et halvt år, så næste uges skøn bliver
  bedre. En avispris lægges der 30 % til, fordi normalprisen er højere.
- **Hvad har maden kostet?** Kortets **Økonomi**-fane viser, hvad I har brugt i måneden og
  denne uge, uge for uge. Når du krydser en vare af på indkøbslisten, tæller dens pris med. Skriv
  **kvitteringer** ind (det, turen faktisk kostede, og vælg butikken i en rulleliste), så tæller
  ugen med kvitteringernes beløb i stedet for skønnet – også det, der ikke står på menuen.
  Kvitteringerne vises også pr. butik.
- **Madbudget:** skriv jeres budget pr. måned, så viser kortet, hvad der er tilbage, hvad I kan
  bruge pr. dag resten af måneden, og om resten af indkøbslisten kan nå at være der. I får
  besked, når 80 % er brugt, og når budgettet er brugt op.
- **Hvad retten kostede:** tryk **Lavet** på en ret, så husker MenuMate, hvad den kostede at lave
  (også det, der kom fra lageret), og pr. portion. Det står på retten og i *Økonomi*.
- **Nem aften:** knappen på en ret skifter den ud med noget hurtigt (standard 20 minutter), helst
  af det, der er på lageret. Resten af ugen røres ikke.
- **Påmindelse om lager, der udløber:** ting med en udløbsdato står øverst på *Lager*-fanen,
  når de snart er for gamle, og du får én besked om dagen (som standard 2 dage før, kl. 15).
- **Hvornår tilbuddet slutter:** på indkøbslisten står der ved hver avisvare, hvor længe
  tilbuddet gælder (fx *tilbud til og med ons. 23.12* eller *tilbuddet slutter i morgen*), også
  på din egen liste, hvis menuens varer skrives over på den.
- **Slet hele listen:** knappen i *Indkøb* tømmer listen. Menuen, lageret og økonomien bliver, og *Regn
  indkøbslisten om* laver menuens varer igen.
- **Nulstil hukommelse:** i *Økonomi* kan du få MenuMate til at glemme hvilke retter I har haft
  (og jeres bedømmelser), de priser den har set, eller økonomien. Ugens menu bliver.
- **Todelte farver:** toppen af kortet er delt i to farver, og navnet *MenuMate* står også i to
  farver. Tryk på 🎨 for at vælge mellem *Skov og ild*, *Hav*, *Bær*, *Nordisk*, *Citrus* og
  *Klassisk grøn*, eller vælg **egne farver** til hovedfarve, accent, tekst, *Menu* og *Mate*.
  *Auto* vælger hvid eller mørk tekst, så den kan læses på farven. Valget huskes på skærmen.
- **Indkøbsliste** som almindelig Home Assistant-todoliste med kæde, skønnet pris og
  hvor længe tilbuddet gælder. Den kan krydses af og udvides med egne varer.
- **Eget kort** til dashboardet med ugens retter, priser, tilbud, opskrifter, bedømmelser,
  gæster, indkøbslister pr. butik og lager. Se [MenuMate-kortet](#menumate-kortet).
- **Hver søndag** laves en ny menu automatisk (tid og ugedag kan ændres eller slås fra). Når
  den er klar – eller hvis den fejlede – får du besked: som notifikation i Home Assistant, eller
  på telefonen, hvis du skriver fx `notify.mobile_app_din_telefon` under *Automatisk menu*.
  Fejler den, fx fordi en lokal AI er gået ned, prøver MenuMate selv igen efter 15 og 30 minutter
  og derefter hver time, til menuen er lavet, også efter en genstart. Under *Send besked om fejl
  til* kan I vælge den mobil, der skal have det at vide. *Stop* afbryder forsøgene.
  Søndagens egen ret bliver stående, til den er spist, selv om den nye menu begynder mandag.
- **Rester:** tryk *Lav nok til i morgen* på en ret, så laves der dobbelt, og dagen efter står
  der *Rester*. Der købes ind til begge dage, og retten, der stod der før, udgår. AI'en bruges
  ikke. Ombestemmer du dig, får dagen en ny ret.
- **Kalender:** menuen ligger også som kalender (`calendar.menumate_menu`), med én
  heldagsbegivenhed pr. ret med ingredienser og fremgangsmåde – til fx et vægkalender-kort.
- Alt kører i Home Assistant. AI-delen bruger Home Assistants **AI-opgave**, så den kan
  være en lokal model (fx Ollama) – ingen sky nødvendig.

I opskriftsbogen kan du vælge **Højst 20 min.** sammen med favoritter, søgeord og mærker. Opskrifter uden kendt tilberedningstid er skjult, mens filteret er aktivt.

## ✨ Alle Mate-apps under ét

Åbn **✨ → Tilpas forsiden**. Vælg favoritter, stor tekst, enkel visning, dagens plan og månedens besparelse. Valgene gælder alle opdaterede Mate-apps for din bruger i denne browser. Enkel visning gemmer de øvrige genveje under **Alle funktioner**. Brug **Nulstil visning** for at vende tilbage.

Tryk på ✨ øverst. Menuen er den samme i alle syv apps og viser kun det, dine apps kan bruge.

- ☀️ **I dag.** Det vigtigste fra alle apps ét sted. Om aftenen viser den også, hvad der er åbent eller tændt, før I går i seng.
- 📷 **Scan hvad som helst.** Tag et billede af en kvittering, en flaske, en rulle filament, en pakkebesked eller et typeskilt, så åbner den rigtige app med felterne udfyldt. Det kræver en AI, der kan se billeder. Billedet sendes kun til den, du har valgt i Home Assistant.
- 🎉 **Gæster** og 🧳 **Vi rejser.** Ét tryk gør alle apps klar til gæsterne eller sætter hjemmet på pause, til I er hjemme igen.
- 💰 **Sparet.** Hvad apps'ene har sparet dig for denne måned og i år. Skøn er markeret.
- 🔔 **Beskeder.** Ro om natten, vent til jeg er hjemme, og flere beskeder samlet til én. Røg, vand, ure og andet, der haster, kommer altid igennem.
- 🔎 **Søg i det hele.** Skriv fx *boremaskine*, så leder den i alle dine Mate-apps på én gang.
- 📅 **Ugens overblik.** Affald, aftaler, opgaver, aftensmad, fødselsdage og garanti de næste syv dage. Vælg en telefon, så kommer det også som én besked om ugen.
- ↩️ **Fortryd.** Når du sletter noget, er der en knap til at lægge det tilbage lige bagefter.
- 🚀 **Kom i gang.** Se, hvad appen selv har fundet i dit Home Assistant, og sæt det op med ét tryk.
- 🌙 **Godnat.** Det sidste, før I går i seng: hvad der er åbent eller tændt, hvad der sker i morgen, og hvad der skal op af fryseren.
- 🩺 **Sundhedstjek.** Ét tryk viser, om alle apps har det godt, og hvad du kan gøre, hvis noget driller. Kan en app ikke gemme eller hente data i et døgn, får du besked på den telefon, du vælger.
- 💾 **Backup af alle apps.** Ét tryk giver én fil med det hele fra alle dine Mate-apps, også fotos, kvitteringer og 3D-modeller. Når du henter den ind igen, ser du først, hvad der er i den, og vælger, hvilke apps den skal bruges til. Adgangskoder og nøgler er ikke med. Gem filen et sted, hvor kun du kan komme til den.
- 🗓️ **Backup af sig selv.** Slå det til, så bliver der gemt en backup hver uge i mappen `mates_backup` ved siden af din opsætning, og de fire nyeste bliver gemt. Tryk *Prøv*, så ser du, om den kan bruges, uden at noget bliver ændret. Tag en kopi ned på din computer en gang imellem, for mappen ligger på den samme disk.

Går noget galt i længere tid, fx fordi en valgt telefon ikke findes mere, eller REMA 1000's priser ikke kan hentes, står det under **Indstillinger → Reparationer** i Home Assistant. Det forsvinder af sig selv, når det er i orden igen.

### Spørg Mate og privatliv

Åbn ✨ → Spørg Mate. Prøv fx *Hvad sker der i morgen?* eller *Hvad haster?* Du kan også vælge en af de seks knapper. Svarene bruger det overblik, som allerede er hentet. Spørgsmålet bliver i browseren. Sammenfald betyder samme starttid i ugeoversigten. Assistenten ændrer ingen indstillinger.

Under ✨ → Privatliv kan du se den valgte billedtjeneste. Tjek den før du scanner. Den kan sende billeder uden for hjemmet. Mate holder op til fire midlertidige scanninger i hukommelsen. Hver scanning kan kun bruges af samme bruger og i højst fem minutter. En bon, der er sendt videre til en app, følger den apps opbevaring.

Til en fælles skærm kan du skjule detaljer i kortet. Det er en visningsindstilling. Brug en konto med passende rettigheder på delte enheder.

```yaml
type: custom:mates-card
private: true
```

Opdatér alle installerede Mate-apps sammen, genstart Home Assistant og genindlæs browseren. Gendannelse kræver, at du bekræfter dit valg. Hvis en anden fil er blevet åbnet, eller der er gået en time, skal du vælge filen igen. Opbevar backupfiler privat. Brug kun opdigtede oplysninger i fejlrapporter.

### Planlæg på tværs af apps

Åbn **✨ → Fælles planer**, vælg Gæster, Inden ferien eller Vedligeholdelse, og vælg en dato inden for de næste syv dage. Listen tilpasser sig de tilsluttede apps og viser dagens punkter fra ugeoversigten. Pilen åbner en app, hvis den har sit eget panel.

Et flueben ændrer kun listen. Som standard gemmes flueben for din bruger i denne browser. Uden lokal lagring gælder de kun i det åbne vindue.

**På flere enheder** kan du vælge **Synkronisering på denne enhed → Slå synkronisering til** i Fælles planer på hver enhed med samme Home Assistant-konto. Lokale flueben føjes til kontoens eksisterende trin. Home Assistant gemmer kun de afkrydsede trin med dato og liste pr. konto, uden aftaletekster. Vinduet viser i dag og de næste seks dage.

Når synkronisering er slået til, vises nye flueben og fjernede markeringer automatisk i åbne lister på samme konto. Vælg **Vis kun det, der mangler** for at skjule de færdige trin. Slå filteret fra for at rette et flueben.

Du kan også vælge **Hent seneste flueben**. Ved forbindelsesfejl skal du hente de seneste flueben og tjekke ændringen. **Brug kun denne browser** starter en tom lokal liste og bevarer kontoens trin. Opdatér alle installerede Mate-apps og genstart Home Assistant, hvis valget mangler.

I **✨ → Ugen** kan du filtrere efter app og se samtidige starttider. Markeringen kræver samme dato og klokkeslæt i mindst to apps. Den tager ikke højde for varighed.

### Adgang til fællesmenuen

Som Home Assistant-administrator kan du åbne ✨ → Privatliv → Adgang til fællesmenuen. Vælg en konto og gem ét af disse valg.

- **Almindelig adgang** er standard for eksisterende og nye konti.
- **Kun antal** viser hvor mange punkter der er vigtige i dag. Serveren udelader detaljer og afviser handlinger, søgning og scanning i fællesmenuen.
- **Kun antal i 1, 8 eller 24 timer** lukker automatisk adgangen bagefter.
- **Ingen adgang** lukker også for antallet.

Valget gælder ✨ og mates-card på tværs af de opdaterede apps. Administratorer har altid adgang. Indstillingerne begrænser ikke adgangen direkte til hver app, til notifikationer eller til resten af Home Assistant. Luk åbne visninger efter en ændring, da allerede hentede oplysninger kan være synlige indtil næste indlæsning. Opdatér alle installerede Mate-apps sammen før brug.

Vælg ✨ → Prøv med eksempler for at finde sammenfald i en fiktiv kalender uden at ændre noget i hjemmet.

I **Sundhedstjek** kan du kopiere en rapport med faste kategorier og antal. Den udelader navne, enheds-id’er og logtekst. Læs den før deling.

## Sammen med de andre Mate-apps

- 🎂 **[PostMate](https://github.com/Sipper2901/PostMate):** Er der fødselsdag inden for tre dage, foreslår MenuMate kage eller livretten.
- 📋 **Indsæt en hel besked** på indkøbslisten. MenuMate deler den i én vare pr. linje og fjerner hilsner, punkttegn og smileys. Skriver du *Netto:* over nogle varer, kommer de i Netto. Det virker uden de andre apps.
- 🛒 **Én fælles liste.** Filtre fra [FixMate](https://github.com/Sipper2901/FixMate), filament fra [PrintMate](https://github.com/Sipper2901/PrintMate) og flasker fra [BarMate](https://github.com/Sipper2901/BarMate) kommer på MenuMates liste.
- 🎉 **Gæster i aften.** Ét tryk laver en ret til jer og gæsterne. Med [BarMate](https://github.com/Sipper2901/BarMate) og [RoomMate](https://github.com/Sipper2901/RoomMate) kommer drinks og festlys med.
- 👩‍🍳 **[PostMate](https://github.com/Sipper2901/PostMate):** Se på opslagstavlen, hvem der laver mad, og lad den, der har aftensmaden, vælge en anden ret. Det er frivilligt og slås til i PostMate.
- 🧾 **[FixMate](https://github.com/Sipper2901/FixMate):** Gem en vare fra kvitteringen med pris, dato, butik og billede, så garantien er på plads.
- 🎨 **Dit eget udseende.** Tryk på paletten øverst i kortet, og vælg farve, stil og lys eller mørk.
- ⚡ **[WattMate](https://github.com/Sipper2901/WattMate):** Se, hvornår det er billigst at bruge ovnen til en langtidsret.

Du behøver ikke de andre apps. Er en af dem ikke installeret, vises det, der hører til den, slet ikke.

## Sådan virker det

1. MenuMate henter ugens billige varer hos kæderne i nærheden og giver AI'en et udvalg som
   inspiration.
2. Home Assistants AI-opgave foreslår retter og skriver opskrifter (på dansk).
3. Selve regnearbejdet laves af almindelig kode, ikke af AI'en: portioner, tidsgrænse,
   kostkontrol, gentagelsesregler, matchning af varer mod tilbud, pris pr. ret, valg af de
   billigste retter, lager og indkøbsliste.
4. Tilbudsdata kommer fra eTilbudsavis' officielle, åbne MCP-tjeneste
   (`https://etilbudsavis.dk/mcp`, ingen login). MenuMate regner selv kilopris eller literpris
   ud for hvert tilbud og kontrollerer den mod kildens egen. REMA 1000's almindelige priser
   kommer fra det produkt-API, som REMA's egen hjemmeside bruger (ingen login).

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
5. Du skal have en **AI-opgave** (*AI Task*) i Home Assistant, fx med Ollama, Gemini,
   OpenAI eller Claude ([sådan gør du](docs/guide.md#1-vælg-en-ai--gratis-eller-betalt)). Findes der kun én,
   bruger MenuMate den selv. Ellers vælger du den under *Konfigurér → AI og basisvarer*.
   **Anbefaling, ikke et krav:** kører din AI på din egen computer, så vælg samme sted også en
   *Reserve-AI*. Den tager over, når den almindelige ikke svarer. Uden den får du en besked, og den
   automatiske menu prøver igen senere.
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

Under opsætningen angiver du den første person (voksen, barn eller *efter alder*, som er standard: under 18 år regnes som barn) samt
by/postnummer og radius. **Alt det øvrige står på én side** under *Konfigurér* på
integrationen, i afsnit, og det gemmes, når du trykker *Send*: personer, kost og krydderi,
økologi, antal retter, tidsgrænse, detaljerede opskrifter, sprog, sparemodus, højst antal
butikker, faste butikker, radius, rækkefølgen i butikken, din almindelige indkøbsliste,
gentagelser, AI og ugentlig tid. Lageret skriver du i kortet, på lager-listen eller med
handlingerne herunder. Skriver du ingen by, bruges Home Assistants hjemmeposition.

**Mobil, iPad og computer:** kortet retter sig selv efter sin bredde: én kolonne på en mobil, to på en
iPad og tre på en bred skærm. Er det smalt på din iPad, så giv sektionen mere bredde, eller brug
visningen *Panel (ét kort)*.

**Fejlrapport:** driller noget, så åbn *Indstillinger → Enheder & tjenester → MenuMate → ⋮ → Download
diagnostik*. Filen har versioner, valg og den seneste fejl, men ingen navne, adgangskoder eller
nøgler. Læg den ved, når du skriver på GitHub.

Ændrer du sproget, gælder det fra næste menu. Navnene på entiteter og handlinger følger
Home Assistants eget sprog.

## Brug

| Entitet | Hvad |
| --- | --- |
| `sensor` Ugens menu | Antal retter. Attributterne har alle retter, opskrifter, kæder og husstandens portioner |
| `sensor` Dagens ret | Dagens ret med mængder til jer og fremgangsmåde |
| `sensor` Skønnet pris | Hele indkøbet: fundne priser plus et skøn for varer uden pris (samme tal, som dagenes priser giver tilsammen). `known_total` er kun de fundne priser |
| `sensor` Lager | Hvad I har. `expiring` har det, der snart udløber |
| `sensor` Brugt på mad i denne måned | Kvitteringer, ellers de afkrydsede varers priser. Attributterne har budget, hvad der er tilbage, uger, kvitteringer og hvad de lavede retter kostede |
| `todo` Indkøbsliste | Alle varer, kæde, skønnet pris og tilbudsperiode |
| `todo` Indkøb *butik* | Én liste pr. butik, i butikkens rækkefølge. Laves, første gang butikken er med på en menu |
| `todo` Lagerliste | Viser alt på lageret (med holdbarhed), og du kan skrive fx `2 kg kartofler` for at lægge noget på. Flueben eller slet = brugt op |
| `button` Lav ugens menu | Laver en ny menu med det samme |
| `button` Regn indkøbslisten om | Regner listen og priserne om for den menu, der er (også i kortets Indkøb-fane) |
| `button` Nem aften | Skifter den første ret fra i dag, der ikke er lavet, til noget hurtigt (også øverst i kortets menu) |
| `text` Ønsker til næste menu | Bruges én gang i næste menu og ryddes bagefter |
| `text` Faste ønsker | Ønsker til alle menuer, fx *ingen svampe* |

### MenuMate-kortet

Kortet følger med integrationen og kan vælges på dashboardet under *Tilføj kort → MenuMate*,
eller skrives i YAML. Der er ingen opsætning:

```yaml
type: custom:menumate-card
```

Kortet har fem faner: **Menu**, **Indkøb**, **Lager**, **Økonomi** og **Opskrifter** (tallet i fanen er antal ting).
*Menu* viser ugens retter som dagskort med tilberedningstid, skønnet pris og tilbud. Tryk på
en ret for opskrift (hver vare er mærket *tilbud*, *normalpris* eller *på lager*),
**næringsindhold** pr. 100 g og pr. portion (kcal, protein, fedt, kulhydrat – skønnet ud fra
råvarerne), **kernetemperatur** for kød, fjerkræ og fisk, **Hvem spiser med?** (gæster og
fravær), bedømmelse (*Et hit*, *Ganske fin*, *Ikke for mig* – og hvem der ikke kunne lide den)
og **Byt ret**. *Vælg flere* skifter flere retter på én gang. *Indkøb* viser den samlede pris
fordelt på butikker og indkøbslisterne pr. butik med stykpris (tryk for at krydse af). *Lager*
viser alt, I har, med holdbarhed (det, der snart er for gammelt, øverst), og her skriver du
også nye ting ind. Feltet *Lager* øverst i kortet hopper direkte til fanen. *Lav menu* laver en
ny menu med en statuslinje og et ur, mens kokken kokkerer. Valgfrit: `title`, `entity` (ugens
menu-sensor), `show_shopping: false`, `show_pantry: false`, `show_economy: false`, `show_recipes: false`, `tabs` (fanernes rækkefølge, fx `[shopping, menu, pantry]`),
`show_steps: false`, `show_palette: false` (skjul 🎨), `theme` (`forest`, `sea`, `berry`,
`nordic`, `citrus` eller `classic`), `color` og `accent` (egne farver, fx `"#0284c7"`),
`text_color`, `title_color` og `title_color_2` (tekst, *Menu* og *Mate*) og `view`
(`menu`, `today`, `shopping`, `pantry`, `economy`, `recipes` eller `wall`), der viser én fane uden faneblade – fx et rent lagerkort (`wall` er vægskærmen med aftenens ret):

```yaml
type: custom:menumate-card
view: pantry
```

Et færdigt dashboard med to faner (madplan og test) ligger i
[`docs/dashboard.yaml`](docs/dashboard.yaml). Se [`docs/dashboard.md`](docs/dashboard.md) for
opsætning, entitets-id'er og en testguide.

### Handlinger

| Handling | Bruges til |
| --- | --- |
| `menumate.start_timer` / `stop_timer` | Start et køkkenur: `minutes` og valgfrit `name`. Stop det med `id` (fra attributten `timers` på *Ugens menu*). Når det ringer, sendes hændelsen `menumate_timer_finished` |
| `menumate.vote` / `ask_for_votes` | Stem på en ret: `date`, `dish`, `person` og `vote` (`up`, `down`, `none`). Eller send en besked til `phones` og bed dem stemme |
| `menumate.use_bottle` / `undo_bottle` | Vælg en flaske fra BarMate til en ret: `date`, `bottle` og evt. `cl` (tom = resten af den åbne). Eller sæt den tilbage med `date` |
| `menumate.find_offers` | Giver ugens avisvarer i nærheden til en liste af varer (`items`). BarMate bruger den til at vise tilbud på det, der mangler i baren |
| `menumate.find_barcode` / `add_scanned_item` | Slå en stregkode op (`code`), og læg varen på lageret (`code`, `name`, `amount`) |
| `menumate.check_stock` / `answer_stock_check` / `set_check_date` | Spørg om lageret nu. Svar med `answer` (`yes`, `gone`, `later`) og evt. `names`. Vælg en dato for én vare med `name` og `date` (tom = automatisk) |
| `menumate.check_weeks` | Se nu, om varerne til de gemte uger er på tilbud |
| `menumate.check_bargains` | Se nu, om noget, I tit køber, er usædvanlig billigt |
| `menumate.generate_plan` | Lav en ny menu. Valgfrit, kun for denne gang: `dinners`, `max_minutes`, `wishes`, `start_date` eller `period` (`rest_of_week`, `next_week`), `diets` (liste), `spice`, `saving` (sparemodus til/fra), `max_stores` (0 = ingen grænse), `favorite_stores` (højst to navne), `use_up` (lav menuen af det, I har hjemme) |
| `menumate.replace_dish` | Skift retter på menuen. `dishes` (navne) og/eller `dates`, valgfrit `wishes` til de nye retter |
| `menumate.set_cooking_time` | Hvor lang tid maden må tage: `minutes`. Uden `days` er det standardtiden; med `days` (fx `[sat, sun]`) kun de dage, og `minutes: 0` sætter dem tilbage til standarden |
| `menumate.add_favorite_item` / `remove_favorite_item` | Ting, I gerne vil have i maden (`name`, gerne flere med komma). `always: true` = i alle retter, hvor det passer |
| `menumate.set_seasoning` | Hvor krydret (smag, ikke chili): `light`, `normal`, `rich` eller `bold` |
| `menumate.swap_dishes` | Byt retterne på to dage (`date` og `other_date`). Gæster og rester bliver på dagen. På kortet kan retterne også trækkes rundt |
| `menumate.rate_dish` | `verdict`: `hit`, `fine` eller `dislike`. Valgfrit `dish` (standard: dagens ret) og `disliked_by` (navne; tom = hele husstanden) |
| `menumate.set_day_guests` | Gæster og fravær på én dag: `date`, og valgfrit `extra_adults`, `extra_children`, `absent` (navne). Kun de felter, du angiver, ændres. AI'en bruges ikke |
| `menumate.add_pantry_item` | Læg noget på lageret. `name` kan være en hel tekst som `2 kg kartofler, 6 æg, mælk`. Eller `name` med `amount` og `unit`, og valgfrit `use_first`, `expires` |
| `menumate.remove_pantry_item` | Fjern fra lageret |
| `menumate.throw_out` | Smidt ud: tag en vare af lageret, og skriv op, hvad den cirka kostede |
| `menumate.set_category_limit` | Grænse om måneden for en slags varer (`category`, `amount` i kr.; 0 = ingen grænse) |
| `menumate.set_leftovers` | Lav nok på `date` til rester dagen efter. `leftovers: false` slår det fra igen, og dagen efter får en ny ret |
| `menumate.recalculate_shopping_list` | Regn indkøbslisten og priserne om for den menu, der er (fx efter lageret er ændret). AI'en bruges ikke |
| `menumate.update_pantry_item` | Ret en ting på lageret: `name` og `amount` (ny mængde, 0 fjerner), `change` (fx `-1`), `unit`, `use_first`, `expires` |
| `menumate.mark_cooked` | Retten er lavet: træk den fra lageret. Valgfrit `date` (standard: dagens ret); `cooked: false` lægger det tilbage |
| `menumate.skip_dish` | Retten blev ikke lavet: intet trækkes fra lageret, og den tæller ikke som spist. `skipped: false` fortryder |
| `menumate.add_staple` / `remove_staple` | Tilføj eller fjern en basisvare (`name`) |
| `menumate.staple_missing` | En basisvare er sluppet op: den kommer på indkøbslisten. `missing: false` tager den af igen |
| `menumate.set_preferred_product` / `remove_preferred_product` | `item: mælk`, `preferred: skummælk` |
| `menumate.add_shopping_item` | Sæt en vare på listen: `item`, valgfrit `store` |
| `menumate.set_menu_days` | `days` (fx `[mon, tue, wed, thu, fri]`) og/eller `leftovers` (`off`, `random` eller en ugedag) |
| `menumate.set_wishes` | `next_menu` (kun næste menu) og/eller `always` (faste ønsker) |
| `menumate.stop_generation` | Stop kokken. Den gamle menu bliver stående |
| `menumate.set_allergies` | Det, en person ikke tåler: `person` og `items` (gerne flere med komma). Tom = fjern det hele |
| `menumate.set_freezer_meals` / `set_freezer_day` | Lav ekstra måltider til fryseren: `date` og `meals` (0-4). Eller hver uge: `day` (`mon`-`sun` eller `off`) og `meals` |
| `menumate.eat_from_freezer` / `remove_freezer_meal` | Læg et færdigt måltid på en dag: `meal` (id fra attributten `freezer_meals` på *Ugens menu*) og `date`. Eller fjern ét måltid |
| `menumate.save_week` / `use_week` / `remove_week` | Gem retterne på menuen: valgfrit `name` og `dates`. Brug dem igen: `id` (fra attributten `saved_weeks` på *Ugens menu*) og `period` (`rest_of_week` eller `next_week`). Eller slet en gemt uge med `id` |
| `menumate.make_lunches` | Madpakker til `dates` (op til 7), evt. `people` og `wishes` |
| `menumate.save_guest` / `remove_guest` | Lav et gæstekort: `name`, og evt. `adults`, `children`, `allergies`, `avoid` og `note`. Ret eller slet det med `id` (fra attributten `guest_cards` på *Ugens menu*) |
| `menumate.plan_party` / `cancel_party` | Aften med gæster: `date`, `guests` (navne på gæstekort), `adults`, `children`, `time`, `wishes`, `allergies`, `starter`, `dessert`, `drinks_per_guest`, `lights` og `keep_dish`. Aflys med `date` |
| `menumate.guests_tonight` | Gæster i aften med ét tryk: ret, drinks og lys ud fra jeres sidste aften med gæster. Valgfrit `adults` og `children` |
| `menumate.save_to_fixmate` | Gem linje nummer `line` fra kvitteringen `id` som en ting i FixMate |
| `menumate.cheap_oven` | Billigste tid til langtidsretten den dag (`date`). Kræver WattMate |
| `menumate.add_avoid_item` / `remove_avoid_item` | Ting, der ikke må være i maden (`name`, gerne flere med komma) |
| `menumate.set_chef_name` | Kokkens navn (`name`; tomt = Kokken). Findes også som tekstfeltet *Kokkens navn* og i kortet |
| `menumate.set_budget` | Madbudget pr. måned (`amount` i kr.; 0 = intet budget) |
| `menumate.add_receipt` / `remove_receipt` | Hvad en tur faktisk kostede: `amount`, valgfrit `date`, `store`, `note`. Slet med `id` (står i sensoren) |
| `menumate.easy_evening` | Skift dagens ret (eller `date`) ud med noget hurtigt og nemt, helst af lageret |
| `menumate.set_paid_price` | Skriv, hvad en vare (`key`) fra menuen kostede (`price`); uden `price` glemmes den |
| `menumate.add_recipe` | Gem en opskrift: `name`, `minutes`, `ingredients` (én pr. linje, `Creme:` er en overskrift), `steps`, `servings`, `makes` (fx `stykker`), `kind`, `tags`, `favorite`, `source`, `picture`. `replaces` retter en, der findes |
| `menumate.get_recipes` | Giver alle opskrifter som svar |
| `menumate.share_recipe` / `stop_sharing_recipe` | Del en opskrift (`name`). Svarer med teksten og et link, der virker i 7 dage. `stop_sharing_recipe` stopper linket |
| `menumate.import_recipe` | Hent en opskrift fra `url`, `text` eller `image` (op til 6 billeder). Den gemmes ikke, før du har set den igennem |
| `menumate.restore_recipe` / `menumate.delete_binned_recipe` | Hent en slettet opskrift tilbage, eller slet den helt (`id` fra `bin` i `get_recipes`) |
| `menumate.load_recipes` | Hent opskrifter fra en fil, der er gemt fra kortet (`text` = filens indhold) |
| `menumate.clear_recipe_draft` | Smid den hentede opskrift væk |
| `menumate.mark_recipe` | Ret `favorite`, `kind` (en eller flere) eller `tags` på en opskrift (`name`) |
| `menumate.plan_recipe` | Læg en opskrift på en dag: `name`, `date`, `people` og valgfrit `replace_dinner` og `kind` (hvad den er den dag, når den har flere typer) |
| `menumate.unplan_recipe` | Fjern den fra dagen (`id`) |
| `menumate.planned_recipe_done` | Den er lavet (`id`): træk den fra lageret. `done: false` fortryder |
| `menumate.planned_recipe_have` | Svar på, om I har varerne hjemme: `id`, `have` og valgfrit `item` |
| `menumate.remove_recipe` | Slet en egen opskrift (`name`) |
| `menumate.save_as_recipe` | Gem retten på `date` som egen opskrift |
| `menumate.set_own_recipe_count` | Højst så mange egne opskrifter pr. menu (`count`, 0-7) |
| `menumate.set_dinner_time` | Spisetid (`time`, fx 18:00; tom = fra) og `lead`: beskeden så mange minutter før |
| `menumate.clear_shopping_list` | Ryd MenuMates indkøbslister. Menuen og lageret bliver |
| `menumate.reset_memory` | Glem `what`: `dishes` (retter, historik og bedømmelser), `prices` (prishukommelse) og/eller `economy` |
| `menumate.check_expiring` | Send påmindelsen om lager, der snart udløber, nu |
| `menumate.get_history` | Retterne i en periode (`start_date`, `end_date`; højst et år). Svarer med dagene |
| `menumate.adjust_dish` | Ret retten: `date` og `change`, fx *uden rødkål* |
| `menumate.undo_adjustment` | Fortryd rettelsen: `date` |
| `menumate.set_theme` | Tema for næste menu: `theme` |
| `menumate.set_fixed_days` | Faste dage: `enabled`, eller `days` og `text` |
| `menumate.set_weekly_dish` | Hver uge: `name` og `times` (0 = fjern) |
| `menumate.add_kitchen_item` / `remove_kitchen_item` | Køkkenmaskiner: `name` |
| `menumate.send_to_rema_app` | Send listen til REMA-appen: `account`, `everything` |
| `menumate.set_history_days` | Hvor længe madplaner gemmes: `days` 90, 182, 365 eller 730 |
| `menumate.set_milk` | Jeres mælk: `none`, `soedmaelk`, `letmaelk`, `minimaelk` eller `skummaelk` |
| `menumate.use_alternative` | Sæt et af de andre forslag på en dag: `date` og `dish`. AI'en bruges ikke |
| `menumate.eat_out` | I spiser ude på `date`: retten tages af menuen. `every_week: true` slår også ugedagen fra; `eating_out: false` fortryder |
| `menumate.approve_menu` | Godkend ugens menu (`approved: false` fortryder) |
| `menumate.fridge_dish` | Én ret til i dag: `items` (det, I har), `source` (`both`, `fridge`, `freezer`, `typed`), `max_minutes` og `wishes` |
| `menumate.fridge_dish_to_list` / `menumate.fridge_dish_save` / `menumate.fridge_dish_done` | Skriv det manglende på listen, gem opskriften, eller marker retten som lavet |
| `menumate.set_cook` | Hvem laver mad: `date`, `person` og evt. `every_week` |
| `menumate.set_cook_options` | Slå «Hvem laver mad» til/fra (`enabled`), eller vælg en persons telefon (`person`, `phone`) |
| `menumate.check_thaw` | Send tø op-beskeden med det samme |
| `menumate.review_shopping_list` | Gennemgå listen med AI. Forslagene står i kortet og i attributten `review` |
| `menumate.answer_suggestion` | Brug eller afvis et forslag: `id` og `accept` |
| `menumate.undo_swap` | Fortryd et bytte: `item` |
| `menumate.check_salling_prices` | Se, om Salling-nøglen virker, og hvad op til tre varer koster |
| `menumate.check_rema_prices` | Hent REMA 1000's priser nu, og se hvilke varer `items` (adskilt med komma) giver. Ændrer ikke menuen |
| `menumate.read_receipt` | Læs en kvittering fra et billede: `image` (media-source-id eller mediefeltet), valgfrit `store` og `remove_image`. Svarer med det, der blev læst |
| `menumate.milk_choice` | Svar på en mælk-besked: `date`, `item` (fx `sødmælk`) og `use_usual` (`false` = behold opskriftens) |

`menumate.generate_plan` tager også `days` og `leftovers` for denne ene gang.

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

Eksempel – fire gæster til middag på fredag, og Emil er hos en ven:

```yaml
action: menumate.set_day_guests
data:
  date: "2026-12-25"
  extra_adults: 2
  extra_children: 2
  absent: [Emil]
```

Når en menu er lavet, sendes hændelsen `menumate_plan_ready` (med retterne og den skønnede pris),
og fejler den, sendes `menumate_plan_failed`. Begge har `automatic`, så du selv kan bygge
automationer på dem, fx en besked på højttaleren.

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
  indkøbslistens varer uden priser (kun ved *Gennemgå med AI*), nogle billige varer fra ugens tilbud og hvilke retter der ikke må foreslås,
  jeres køkkenmaskiner og jeres feedback på retter. **Aldrig** navne eller køn, medmindre I selv skriver
  et navn i en kommentar eller et ønske.
- **Allergier:** AI'en får at vide, hvad maden ikke må indeholde, men **aldrig** hvem det gælder.
- **Til AI'en, når du beder om det:** billeder af kvitteringer og kogebøger, og teksten fra en opskriftsside, der
  ikke har opskriften som data. Med en AI i skyen forlader de dit hjem.
- **Billeder, I selv lægger på opskrifter,** bliver i Home Assistant (mappen `menumate/pictures`) og er med i
  sikkerhedskopien. Adressen er tilfældig og kan ikke gættes, men den, der får den, kan se billedet uden login.
- **Delte opskrifter:** den, der har linket, kan se opskriften uden login i 7 dage. Linket er langt og tilfældigt.
- **Til opskriftssider:** ved import hentes det link, du indsætter eller vælger. Se også websøgning nedenfor.
- **Til eTilbudsavis:** din by/postnummer (eller Home Assistants koordinater), radius og
  navne på de varer, der søges tilbud på.
- **Til REMA 1000:** ingenting om jer. Hele sortimentet hentes, og varerne findes lokalt.
- **Til Salling Group (kun med en nøgle):** jeres nøgle, koordinaterne på den nærmeste Netto, føtex
  eller Bilka, og varenumrene på de varer, der slås priser op på.
- **Til Open Food Facts:** kun stregkoden på en vare, I scanner og ikke har scannet før. Kan slås fra
  under *Køkken og smarte ting*.
- Menu, lager, bedømmelser, stemmer og afkrydsninger gemmes lokalt i Home Assistant.

## Begrænsninger

- **Allergier kontrolleres ud fra teksten i opskriften.** MenuMate kan overse et usædvanligt navn og kan ikke
  se, hvad der er i en færdigvare. Allergierne gælder alle retter, også når personen ikke spiser med. Drinks
  bliver kun kontrolleret i *Aften med gæster*.
- **Portionstabellen er en tilnærmelse** – en forenklet tabel over energibehov efter alder og
  køn, ikke de officielle nordiske anbefalinger (NNR 2023). Brug den som rettesnor.
- **Varematchning er et kvalificeret gæt.** MenuMate undgår hellere en vare end en forkert vare,
  men læs listen igennem inden du handler. Tilbud med flere varianter, "frit valg" og
  uklare mængder bliver sorteret fra eller markeret.
- **Bakkestørrelser er faste:** kød regnes i bakker på 450, 700 og 800 g. Har din butik andre
  størrelser, passer noten om resten ikke helt; et tilbud med en kendt pakkestørrelse bruger
  altid tilbuddets egen pakke.
- **Kvitteringer læses af AI'en**, så læs tallene efter. Kun linjer, der sikkert passer til én
  vare, får en pris; resten står i svaret fra `menumate.read_receipt`. Billedet lægges i Home
  Assistants mediemappe et øjeblik, hvilket kræver en administrator-bruger.
- **Stregkoder:** kameraet kræver Home Assistants egen app eller en browser, der kan læse stregkoder
  (fx Chrome på Android). Ellers skriver du tallene. Ikke alle danske varer findes i opslagsværket.
- **"Sparet" og "reddet" er skøn** ud fra normalprisen, og kun varer med en kendt normalpris tæller.
- Aldi indgår ikke i kilden. Kun dagligvarekæder med tilbud i eTilbudsavis.
- Butikkerne vælges ud fra ugens billige standardvarer (kød, grønt, pasta, ris, æg), før menuen
  laves. Det er en god tommelfingerregel, men ikke en samlet optimering af hele kurven.
  Varer uden tilbud får den butik, der alligevel har flest varer på listen (eller din faste
  butik), men kan købes i hvilken som helst af de valgte butikker.
- **Gangen i butikken er et gæt.** Hver vare sættes i en afdeling ud fra navnet, og afdelingerne
  går fra frugt og grønt til frost. Butikker er indrettet forskelligt, så ret rækkefølgen under
  *Lister*, hvis den ikke passer til din butik.
- **Gæster regnes som gennemsnitlige:** en ekstra voksen som en 30-årig og et ekstra barn som
  et barn på 8 år. Små gæster må du selv lægge til som ekstra børn.
- **Økologi** læses ud fra ordene i tilbuddet (fx *økologisk*, *øko*, *Ø-mærket*). Kilden har
  intet felt for det, så et økologisk tilbud uden de ord bliver ikke fundet.
- **Sparemodus tager længere tid**, fordi AI'en laver flere retter. På en lokal model uden
  grafikkort kan en menu tage nogle minutter. Sæt *Spar penge på tilbud* til *Fra* under
  *Konfigurér*, hvis det er for langsomt.
- **Besked i butikken er kun så god som telefonens position.** iPhone melder den tit først efter ca.
  500 meter. MenuMate beder telefonen om en ny position nær en butik, men det kan slå fejl. Lav en zone
  i Home Assistant om de butikker, I bruger mest: så melder telefonen sig, når I kommer.
- **REMA-appen er uofficiel at sende til** og kan holde op med at virke. E-mail og adgangskode ligger
  ukrypteret i jeres egen Home Assistant (som andre integrationers) og er med i dens
  sikkerhedskopier. De sendes kun til REMA's eget login. REMA har ikke noget kendt kald til
  kvitteringer, så Scan & Go-kvitteringer læses fra skærmbilleder.
- **REMA's API er uofficielt.** REMA 1000 har ikke dokumenteret det og kan ændre det uden varsel;
  så går MenuMate tilbage til skøn. Prisen er REMA's egen, men varen er valgt ud fra navnet, så
  se efter på listen. MenuMate er ikke tilknyttet REMA 1000.
- **Normalpriser uden for REMA 1000 (og Netto, føtex og Bilka med en nøgle) er skøn.** Tabellen over normalpriser er gennemsnitlige danske priser, og en
  vare, MenuMate ikke kender, skønnes efter afdelingen (fx kød ca. 100 kr./kg). Økonomien er
  derfor et skøn, indtil du skriver kvitteringer ind.
- **Tø op-tider er ca.-tal** efter USDA's råd. Køleskabets temperatur og pakkens tykkelse betyder
  meget, så mærk efter, om kødet er tøet helt op.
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

**Ny version:** ret `version` i `manifest.json` (og `CARD_VERSION` i kortet og `pyproject.toml` – en test tjekker, at de er ens) og flet ind på
`main`. Så laver GitHub selv udgivelsen (fx v0.7.4), og Marketplace i Home Assistant viser
versionsnummeret i stedet for et commit-id.

Licens: [MIT](LICENSE).

## Kom i gang med ✨

Vælg **Kom i gang** for at prøve en fiktiv dag og vælge begynder- eller ekspertvisning i fællesmenuen. Brug **Tilpas** for at ændre valget.

**Samspil** samler dagens aftaler, vigtige beskeder og dine forfaldne PostMate-opgaver. Tilknyt din bruger til en person for at få egne opgaver med. Se drikke til madplanen, eller vælg gæstemenuen. Indtast varighed, kWh og frist for at få et prisforslag fra WattMate til madlavning eller print. Intet starter automatisk. Navnematch mellem reservedele og printmodeller skal kontrolleres manuelt. FixMate-opgaver kan ses i RoomMate, når rummet har det tilknyttede område. Opdatér de tilsluttede apps for at få alle forslag.

**Mine data** kan kopiere visning, portionsmålinger, modeller, arbejdsliste, lager og projekter mellem enheder. Sammenlign kopierne, gem den valgte liste på din konto, og hent den på en anden enhed i samme installation. Åbn listen igen. Overførslen er manuel og erstatter hele den valgte kopi.

## Sikrere ændringer

I de fem lister kan du slå automatisk synkronisering til pr. enhed og liste. Det gælder hele listen på din konto, mens den er åben. Der tjekkes ved ændringer, ved genforbindelse og hvert 30. sekund i en synlig fane. Ved konflikt bevares begge kopier. Vælg den rigtige via **✨ → Mine data** og genåbn listen. Visningsvalg overføres manuelt.

**Fortryd** henter den seneste lokale kopi. Reparation af en ulæselig liste beholder den beskadigede kopi lokalt og bruger den forrige liste eller en tom liste. Synkronisering slås fra ved reparation.

Før gendannelse via fællesmenuen gemmes en særskilt, kontrolleret sikkerhedskopi af de aktuelle appdata i installationen. Den erstattes ved næste gendannelse og påvirker ikke de ugentlige kopier. Lokale browserlister er ikke med i appbackuppen.

## Forslag til dig

Køkkenpilot kombinerer vurderinger, planlagte rester, skønnede priser og tekstmatch mellem ingredienser og varer tæt på udløb. Kontrollér holdbarhed og allergener.

Vælg **Vis først** eller **Skjul typen** i planlæggeren. Valg huskes lokalt pr. bruger og kan nulstilles. Forslag beregnes uden ekstern AI og sender ingen notifikationer.

## Tilpas planlæggeren

Åbn **Kom i gang → Prøv demo** for at øve dig med fiktive data. Luk demoen for at vende tilbage. **Begynder** samler de fleste afsnit, og **Ekspert** åbner alle. Tryk på ☆ ved et afsnit for at få en genvej. Stor tekst, høj kontrast og genveje huskes for din bruger i denne browser.

## Opskriftsbog og websøgning

Vælg **Tilpas opskriftsbog** for at skifte tema, kortstørrelse, stort billede og favoritfilter. I de fem billedtemaer kan du ændre portioner og gemme noter og stjerner i browseren pr. bruger og opskriftsnavn. De følger ikke med ved omdøbning eller eksport. Vælg varer og bekræft overførsel til en skrivbar opgaveliste, fx Bring. Ens tekst på åbne varer springes over. Forskellige mængder tæller som forskellige varer.

**Søg på danske madsider** sender først ved søgning dit søgeord til de valgte sider blandt Gourministeriet, Mummum, Madmusen, Madens Verden og Madbanditten. Siderne kan se din servers IP-adresse. Resultater kan også være artikler. Hent et udkast uden AI fra sidens strukturerede data. Kontrollér kilde, mængder og allergener, og udfyld manglende felter før du gemmer.

### Flyt din visning

Under **Kom i gang → Flyt eller nulstil visning** kan du hente genveje, tilstand, tekststørrelse og kontrast til en JSON-fil. Indlæs den i samme app på en anden enhed. Filen indeholder ingen lister eller bruger-id'er. Et skift eller en nulstilling kan fortrydes, mens planlæggeren er åben.

## Fødselsdato og ugeplan

Vælg en person under **Konfigurér → Tilføj eller fjern personer**. Angiv fødselsdatoen, eller kopiér en kendt dato fra PostMate én gang. Datoen går forud for alder. I år uden skuddag tæller 29. februar som 28. februar. Fjerner du datoen, bevares den aktuelle alder. Manuelt valg af voksen- eller børneportion gælder fortsat.

Under **Opskrifter → Ugeplan fra egne opskrifter** kan du fordele gemte aftensmåltider på de næste syv dage uden AI. Favoritter kommer først. Tilpas retter og antal personer, spring dage over med — og bekræft. MenuMate kontrollerer dagene og retterne før tilføjelse og beregner indkøbslisten samlet.

## Planlægger og personlige data

Du kan vælge at synkronisere visning og familieprofiler på tværs af enheder på din egen konto. Listen med kaldenavne, interesser og smag er fælles for Mate-appene for samme bruger. Kladder til listefelter gemmes i browseren. Under **Lokal sikkerhedskopi** kan du eksportere og gendanne en enkelt liste. Filen indeholder privat tekst. Gendannelse slår listesynkronisering fra.

Vælg madsider under **Opskrifter**, og tryk **Foreslå uge fra nettet**. MenuMate læser op til syv søgeresultater uden AI, springer kendte gengangere fra de seneste 21 dage over og prioriterer match med lager og kendte tilbud på indkøbslisten. Budgettet bruger prisoverslag pr. ret. Tjek ingredienser, allergener og kilder før du bekræfter. Forslaget udløber efter 15 minutter. Under Noter kan du gemme eller hente note og bedømmelse via din konto. Hav og Bær er nye temaer.
