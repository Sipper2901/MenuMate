/* MenuMate-kort til Home Assistant. Ingen afhængigheder, og ingen opsætning er nødvendig:
 *   type: custom:menumate-card
 * Valgfrit: entity (ugens menu-sensor), title, show_shopping (true), show_pantry (true), show_steps (true),
 * view ("menu", "today", "shopping", "pantry", "economy", "recipes" eller "wall": vis kun den ene fane, fx et rent lagerkort eller en vægskærm). */

const CARD_VERSION = "0.66.0";
const MAX_BON = 8; // billeder ad gangen
const MAX_PAGES = 6; // billeder af den samme opskrift

const TEXT = {
  da: {
    title: "MenuMate",
    chili: "Chili",
    chiliSaved: "Gemt – gælder fra næste menu",
    chiliLevels: { none: "Ingen", mild: "Mild", medium: "Mellem", hot: "Stærk", very_hot: "Meget stærk" },
    tabMenu: "Menu",
    tabShop: "Indkøb",
    tabPantry: "Lager",
    tabMoney: "Økonomi",
    tabBook: "Opskrifter",
    tabOrder: "Rækkefølge på fanerne",
    tabOrderHint: "Flyt en fane med pilene. Den første åbner, når kortet vises. Gælder på denne skærm.",
    tabLeft: "Flyt {tab} mod venstre",
    tabRight: "Flyt {tab} mod højre",
    tabReset: "Nulstil rækkefølgen",
    bk: {
      title: "Opskrifter", add: "Ny opskrift", none: "Ingen opskrifter endnu. Hent en fra et link, tag et billede af en kogebog, eller skriv den selv.", noHits: "Ingen opskrifter passer til det, du har valgt.",
      search: "Søg på navn eller ingrediens", all: "Alle", quick20: "Højst 20 min.", favs: "Favoritter", back: "Tilbage", perMenu: "På den automatiske madplan",
      fromLink: "Fra et link", linkHint: "Indsæt linket til opskriften", fetch: "Hent", fromPhoto: "Fra billeder", photoHint: "Tag et billede af siden i kogebogen, eller vælg et skærmbillede. Op til {max} billeder af den samme opskrift. Det kræver en AI-model, der kan se billeder.", camera: "Tag billede", pick: "Vælg billeder", read: "Læs opskriften", write: "Skriv den selv",
      sent: "Læser opskriften. Du kan lukke kortet imens.", ready: "En opskrift er klar. Se den igennem, før den gemmes.", look: "Se den igennem", discard: "Smid væk", dismiss: "Luk",
      checkForm: "Se det igennem, og ret det, der ikke passer. Intet er gemt endnu.", missing: "Skal udfyldes", unread: "Kunne ikke læses. Skriv dem selv ind, hvis de skal med:",
      name: "Navn", kind: "Type (vælg gerne flere)", picture: "Billede (valgfrit)", pictureHint: "Billedet gemmes kun i jeres egen Home Assistant.", pictureNew: "Vælg billede", pictureOther: "Vælg et andet", pictureGone: "Fjern billedet", planAs: "Hvad skal den være den dag?", noNutrition: "For få af varerne er kendt til at regne kalorier ud.", notCounted: "Ikke regnet med: {items}", ofMakes: "1 af {n}", minutes: "Minutter i alt (også bagning, hævning og frost)", servings: "Opskriften er til", makes: "personer (eller skriv fx stykker)", ingredients: "Ingredienser, én pr. linje. Skriv fx «Creme:» som overskrift til en del", steps: "Fremgangsmåde, ét trin pr. linje", source: "Link eller bogens navn", tags: "Mærker", ownTag: "Eget mærke",
      save: "Gem opskrift", saved: "Opskriften er gemt", fill: "Skriv navn, minutter, antal og ingredienser", people: "personer", person: "person", min: "min", hour: "t",
      offMenu: "Kun aftensmad, der er skrevet til et antal personer, kan komme på den automatiske madplan.",
      ing: "Ingredienser", how: "Fremgangsmåde", open: "Åbn den rigtige opskrift", edit: "Ret", remove: "Slet", sure: "Tryk igen for at slette", removed: "Slettet. Den ligger i skraldespanden i 30 dage", avoid: "Indeholder noget, I har skrevet under Undgå: {items}", save_file: "Gem alle i en fil", load_file: "Hent fra fil", fileDone: "{added} hentet, {same} var her i forvejen", fileFailed: "{n} kunne ikke læses", bin: "Skraldespand", binHint: "Slettede opskrifter ligger her i 30 dage. Derefter forsvinder de helt.", binEmpty: "Skraldespanden er tom.", restore: "Gendan", restored: "Opskriften er gendannet", binGone: "Slet helt", binSure: "Tryk igen", binDone: "Opskriften er slettet helt", daysLeft: "{n} dage tilbage", dayLeft: "1 dag tilbage", mix: "Bland med en anden", fav: "Favorit",
      plan: "Lav indkøbsliste", planDay: "Hvilken dag?", planPeople: "Hvor mange skal den være til?", planNote: "Opskriften er til {n}. Mængderne bliver kun regnet om, hvis du skriver et andet tal.", planSwap: "Skift «{dish}» ud den dag", planGo: "Læg på dagen og lav indkøbsliste", planned: "Lagt på {day}. Tjek, om I har det hele hjemme.",
      mixTitle: "Bland to opskrifter", mixHint: "Vælg det, der skal med fra hver, fx bunden fra den ene og cremen fra den anden.", mixPick: "Vælg den anden opskrift", mixTimes: "Lav så meget af den: ×", mixAll: "Alt", mixNone: "Intet", mixGo: "Saml til én opskrift", mixScaled: "Ingredienserne er ganget op eller ned. Tal inde i fremgangsmåden er ikke, så ret dem selv.", mixEmpty: "Vælg mindst én ingrediens fra hver opskrift",
      haveTitle: "Har I det hjemme?", haveHint: "Det regner MenuMate med, at I har, så det er ikke på indkøbslisten.", have: "Har vi", lack: "Mangler", haveAll: "Vi har det hele", onList: "på indkøbslisten", staple: "fast vare", stock: "på lager", buy: "skal købes",
      forN: "til {n}", made: "Lavet", unmade: "Ikke lavet alligevel", off: "Fjern fra dagen", offDone: "Fjernet. Indkøbslisten er regnet om.", madeDone: "Trukket fra lageret", extraOnly: "Ekstra",
    },
    spentIn: "Brugt i {month}",
    budget: "Budget",
    left: "Tilbage",
    perDayLeft: "pr. dag resten af måneden",
    afterList: "efter resten af listen",
    overBy: "Over budget med {amount}",
    tight: "Køber I resten af listen ({amount}), går I over budgettet.",
    thisWeek: "Denne uge",
    actualPart: "{amount} fra kvitteringer",
    estPart: "{amount} skønnet ud fra afkrydsede varer",
    weeks: "Uge for uge",
    sourceActual: "kvittering",
    sourceEst: "skøn",
    receipts: "Kvitteringer",
    receiptHint: "Skriv, hvad turen faktisk kostede. Kvitteringen afløser kun skønnet for det, der er købt i samme butik de dage.",
    receiptAmount: "Beløb, fx 412,50",
    receiptStore: "Butik (valgfri)",
    receiptNoStore: "Vælg butik (valgfri)",
    receiptOther: "Anden butik …",
    receiptOtherName: "Butikkens navn",
    byStore: "Kvitteringer pr. butik",
    noStore: "Uden butik",
    receiptAdd: "Gem kvittering",
    receiptSaved: "Kvitteringen er gemt",
    receiptRemove: "Slet kvitteringen",
    cold: "Kold",
    eatOut: "Vi spiser ude",
    eatOutWeek: "Ude hver {day}",
    eatingOut: "Vi spiser ude",
    eatInUndo: "Fortryd",
    eatOutSaved: "Retten er taget af menuen, og indkøbslisten regnes om",
    dropDish: "Fjern retten",
    dropSure: "Tryk igen for at fjerne",
    dropHint: "Kun det, retten skulle bruge, går af indkøbslisten. Det, andre retter også bruger, og det, I har købt, bliver.",
    dropped: "Retten og dens del af indkøbet er fjernet",
    droppedStale: "Retten er fjernet, men priserne kunne ikke hentes. Regn listen om, når der er forbindelse",
    droppedLine: "Fjernet: {dish} ({day})",
    dropUndo: "Fortryd",
    dropBack: "Retten er tilbage på menuen",
    checkTitle: "Tjek, at det passer",
    checkHint: "Sammenlign kvitteringer, afkrydsede varer, lager og indkøbsliste. Intet ændres, før du vælger.",
    checkGo: "Tjek nu",
    checkAgain: "Tjek igen",
    checkOk: "Det hele passer sammen",
    checkFound: "{n} ting at se på",
    checkFoundOne: "1 ting at se på",
    checkSafe: "Ret alt det sikre ({n})",
    checkAllEst: "Fjern alle skøn ({n})",
    checkAllEstSure: "Tryk igen: fjern {n} skøn",
    checkAllUsed: "Alt er brugt ({n})",
    checkAllBack: "Læg alt på lageret ({n})",
    checkDone: "Rettet",
    estSee: "Se skønnene",
    putBack: "Læg på lageret",
    putBackDone: "Lagt på lageret",
    notHere: "ikke på lageret",
    eatOutWeekSaved: "{day} er slået fra fremover, og retten er taget af menuen",
    stepsMissing: "Fremgangsmåden bruger {items}, som ikke står i ingredienserne. Har I det?",
    missHave: "Har vi",
    missBuy: "Skal købes",
    missOk: "Så er den på plads",
    missAdded: "{text} er sat på indkøbslisten",
    missGuessed: "{text} er sat på indkøbslisten. Mængden er et gæt, for den står ikke i opskriften",
    altTitle: "Andre forslag",
    altHint: "Retter fra samme pulje, der passer til dagens tid. AI'en bruges ikke.",
    altUse: "Brug den",
    altUsed: "Retten er byttet, og indkøbslisten regnes om",
    approveWait: "Menuens varer venter på din godkendelse, før de kommer på din almindelige liste.",
    approveBtn: "Godkend menu",
    approved: "Menuen er godkendt",
    approveUndo: "Fortryd",
    learnedTitle: "Lært",
    learnedHint: "Har været i flere retter, {who} ikke kunne lide. Tryk + for at sætte det på Undgå.",
    learnedAll: "I",
    receiptPhoto: "Vælg billeder",
    receiptCamera: "Tag foto",
    receiptMore: "Tag et foto til",
    receiptGo: "Læs kvitteringen",
    receiptGoOne: "Læs som én kvittering",
    receiptGoMany: "Læs som {n} kvitteringer",
    receiptTray: "{n} af {max} billeder klar. De ligger kun her på kortet, til du trykker læs.",
    receiptTrayMany: "Er det én lang kvittering, eller er det flere forskellige?",
    receiptFull: "Der kan højst være {max} billeder ad gangen",
    receiptDrop: "Fjern billedet",
    receiptBadImage: "Billedet kan ikke læses. Tag det igen, eller vælg et andet",
    receiptClear: "Fjern alle",
    receiptPhotoHint: "Tag et eller flere fotos, eller vælg skærmbilleder fra butikkens app, fx Scan & Go. Intet læses, før du trykker læs.",
    receiptNoAdmin: "Kun en administrator kan lægge billeder op i Home Assistant",
    todayNone: "Ingen ret i dag.",
    todayNext: "Næste: {dish} ({day})",
    receiptBad: "Skriv et beløb over 0",
    receiptSent: "Billedet er sendt. Du kan godt lukke appen imens.",
    noDate: "Mangler dato",
    dateSave: "Gem dato",
    dateEdit: "Ret datoen",
    dateSaved: "Datoen er gemt",
    lineHint: "Tryk på en linje for at rette den. Lageret følger med, og rettelsen huskes til næste gang.",
    lineWhat: "Hvad er det?",
    lineFix: "Ret linjen",
    lineName: "Vare, fx kokosmel",
    lineAmount: "Mængde, fx 200 g",
    lineCat: "Kategori",
    lineCancel: "Fortryd",
    lineOpen: "vis varer",
    linePrice: "Pris i alt, fx 14,95",
    lineBadPrice: "Skriv prisen som fx 14,95",
    lineAdd: "Tilføj en vare, der mangler",
    lineRemove: "Slet linjen",
    lineSure: "Tryk igen for at slette",
    lineSays: "På bonen står der",
    lineRecheck: "Slå varerne op hos REMA igen",
    lineChanged: "{n} linjer er rettet",
    lineChangedOne: "1 linje er rettet",
    lineSame: "Der var intet at rette",
    lineSaved: "Rettet, også på lageret",
    lineSavedOnly: "Rettet. Lageret er ikke ændret, for varen ligger der ikke som på kvitteringen",
    receiptItem: "1 vare",
    receiptItems: "{n} varer",
    sourceBoth: "delvist kvittering",
    boughtTitle: "Brugt og købt",
    limitOf: "{spent} af {limit}",
    limitLabel: "Grænse om måneden (kr.)",
    limitSave: "Gem grænse",
    limitSaved: "Grænsen er gemt. I får besked, når I nærmer jer",
    limitGone: "Grænsen er fjernet",
    limitBad: "Skriv et beløb, eller 0 for ingen grænse",
    historyTitle: "De sidste måneder",
    thrownTitle: "Smidt ud",
    thrownGo: "Smidt ud",
    thrownAsk: "Smid ud, og skriv op, hvad det kostede",
    thrownSaved: "Taget af lageret og skrevet op som smidt ud",
    thrownHint: "Et skøn ud fra det, varerne plejer at koste.",
    boughtModes: { week: "Uge", month: "Måned", year: "År" },
    boughtPrev: "Forrige periode",
    boughtNext: "Næste periode",
    boughtActual: "ifølge kvitteringer",
    boughtGuess: "skøn ud fra det, I har krydset af",
    boughtMixed: "{actual} fra kvitteringer · ca. {guess} skønnet",
    verReload: "genindlæs",
    verOld: "Kortet er version {card}, men Home Assistant kører {ha}. Tryk for at genindlæse.",
    boughtNone: "Der er ikke købt noget i perioden endnu.",
    boughtRest: "Rabat, pant og beløb uden varer",
    boughtTimes: "{n} gange",
    boughtStores: "Handlet i {n} butikker",
    boughtTrip: "1 tur",
    boughtTrips: "{n} ture",
    boughtStore: "Handlet i 1 butik",
    meals: "Måltider lavet",
    mealAvg: "gns. pr. portion",
    mealCost: "Kostede ca. {cost} · {pp} pr. portion",
    mealGuess: "delvist skønnet",
    noMoney: "Kryds varer af på indkøbslisten, eller skriv kvitteringer ind, så kan du se, hvad maden koster.",
    budgetLabel: "Madbudget pr. måned",
    budgetPlaceholder: "Kr. pr. måned, fx 3400",
    budgetBad: "Skriv et beløb, eller 0 for intet budget",
    budgetSave: "Gem budget",
    budgetSaved: "Budgettet er gemt",
    budgetOff: "Intet budget sat",
    resetTitle: "Nulstil hukommelse",
    resetHint: "Vælg, hvad MenuMate skal glemme. Ugens menu, lageret og indkøbslisten bliver.",
    resetParts: { dishes: "Retter, I har haft, og jeres bedømmelser", prices: "Priser, MenuMate har set", economy: "Økonomi: køb, kvitteringer og måltider" },
    resetGo: "Nulstil valgte",
    resetConfirm: "Tryk igen for at nulstille",
    resetDone: "Hukommelsen er nulstillet",
    clearList: "Slet hele listen",
    clearConfirm: "Tryk igen: alt på listen slettes",
    clearTicked: "Slet de afkrydsede ({n})",
    clearedTicked: "De afkrydsede varer er slettet",
    cleared: "Indkøbslisten er ryddet. «Regn indkøbslisten om» laver den igen.",
    easy: "Nem aften",
    easyToday: "Nem aften",
    recalcHint: "Hurtig: regner mængder og priser ud uden AI",
    review: "Gennemgå med AI",
    reviewHint: "AI'en leder efter forkerte varer, dubletter og billigere valg. Du bestemmer selv, hvad der ændres.",
    reviewTitle: "Forslag fra AI'en",
    reviewNone: "AI'en fandt ikke noget at rette på listen.",
    reviewUse: "Brug",
    reviewFind: "Find en anden",
    reviewNo: "Nej tak",
    reviewKinds: { same: "Samme vare", cheaper: "Billigere", wrong: "Forkert vare?", search: "Fundet under andet navn" },
    reviewFirst: "Først tænkt",
    reviewInstead: "I stedet",
    reviewWrong: "{product} er måske ikke det, opskriften mener.",
    reviewFor: "Til {dishes}",
    reviewSaves: "sparer ca. {amount}",
    reviewDone: "Listen er rettet",
    firstThought: "Kokken tænkte først på {item}",
    undoSwap: "Fortryd",
    checks: { both: "✓ bekræftet to steder", conflict: "butikkens egen pris", store: "butikkens egen pris", leaflet: "kun fra eTilbudsavis", estimate: "skøn" },
    waste: "Madspild i nærheden",
    wasteHint: "Sat ned på grund af kort dato. Tallene ændrer sig hurtigt, så varen kan være væk.",
    wasteBefore: "før {price}",
    wasteLeft: "{n} stk",
    wasteEnds: "til og med",
    wasteAdd: "Skriv på listen",
    fridge: "Ret fra køl eller frys",
    fridgeHint: "Skriv det, I har og gerne vil bruge i dag, også det, der ikke står på lageret. Ugens menu ændres ikke.",
    fridgePlaceholder: "Fx kyllingebryst, porre, fløde",
    fridgeSource: "Maden skal komme fra",
    fridgeSources: { both: "Begge dele", fridge: "🥛 Køleskab og skab", freezer: "❄️ Fryser", typed: "Kun det, jeg skriver" },
    fridgeThaw: "Skal tø op i køleskabet først: {items}",
    readyOn: "Tages det op nu, kan retten tidligst laves {day}.",
    thawQuick: "Skal det være i dag: læg det i en tæt pose i koldt vand, skift vandet hver halve time, og tilbered det straks efter.",
    thawTime: "ca. {n} timer",
    thawDaysTime: "ca. {n} døgn",
    thawPantry: "tø op {time} · klar {day}",
    thawLate: "Når ikke at tø op i køleskabet til denne dag. Tidligst {day}: byt dag, eller brug koldt vand.",
    dayToday: "i dag",
    dayTomorrow: "i morgen",
    fridgeWish: "Ønske, fx noget med pasta",
    fridgeGo: "Find på en ret",
    fridgeAgain: "Et andet forslag",
    fridgeClose: "Luk",
    fridgeMissing: "Det mangler I",
    fridgeAll: "I har det hele hjemme",
    fridgeShop: "Skriv på listen",
    fridgeShopped: "Skrevet på indkøbslisten",
    fridgeSave: "Gem opskriften",
    fridgeCooked: "Lavet",
    fridgeCookedDone: "Trukket fra lageret",
    fridgeAway: "Fjern forslaget",
    toBuy: "mangler",
    frozen: "i fryseren",
    frozenOn: "Marker som frossen, så I får besked om at tage det op",
    frozenOff: "Ikke i fryseren mere",
    thaw: "Tø op",
    thawText: "Tag op af fryseren senest {day}: {items}",
    cookTitle: "Hvem laver mad",
    cookNone: "Ingen valgt",
    cookWeekly: "Hver {day}",
    cookSaved: "Gemt",
    cookOn: "Slå til",
    cookOff: "Slå fra",
    cookOffHint: "Vælg en person for hver dag, som får beskederne.",
    cookPhone: "Beskeder til {name}",
    cookPhoneUsual: "De almindelige modtagere",
    listStale: "Menuen eller lageret er ændret, siden listen blev lavet. Regn den om, så den passer.",
    easyStarted: "Kokken finder noget nemt …",
    guess: "skøn",
    expiringTitle: "Skal bruges snart",
    colors: "Farver",
    colorsSaved: "Farverne er gemt på denne skærm",
    history: "Historik",
    historyBack: "Ugens menu",
    historyEmpty: "Ingen retter i den uge.",
    historyNamesOnly: "Fra før historikken kom med: kun navnet er gemt.",
    keepLabel: "Gem i",
    keep: { 90: "3 måneder", 182: "½ år", 365: "1 år", 730: "2 år" },
    keepSaved: "Gemt – så langt tilbage kan du se madplaner",
    prevWeek: "Ugen før",
    nextWeek: "Ugen efter",
    thisWeekShort: "denne uge",
    cookedShort: "lavet",
    leftoversShort: "rester",
    loading: "Henter",
    unit: "Enhed",
    again: "Lav igen",
    againWish: "gerne {dish} igen",
    againSaved: "Kommer med som ønske til næste menu",
    againAlready: "Den står allerede i ønskerne til næste menu",
    ownColors: "Egne farver",
    lookMore: "Stil, baggrund og størrelse",
    colorMain: "Hoved",
    colorAccent: "Accent",
    colorText: "Tekst",
    colorTitle: "Titel 1",
    colorTitle2: "Titel 2",
    colorAuto: "Auto",
    colorAutoHint: "Vælger hvid eller mørk tekst og titel af sig selv, så de kan læses på farven",
    colorsLocked: "Kortets opsætning har faste farver (theme, color, accent, text_color, title_color eller title_color_2), og de går forud.",
    nutrition: "Næringsindhold",
    per100: "pr. 100 g",
    perPortion: "pr. portion",
    kcal: "kcal",
    protein: "Protein",
    fat: "Fedt",
    carbs: "Kulhydrat",
    nutritionNote: "Skønnet ud fra råvarerne",
    coreTemp: "Kernetemperatur",
    coreTempHint: "Mål i den tykkeste del med et stegetermometer.",
    useFirst: "bruges først",
    expires: "holdbar til",
    expiresSoon: "snart for gammel",
    week: "Uge",
    dinners: "Retter",
    price: "Ca. pris",
    deals: "På tilbud",
    today: "I dag",
    makeMenu: "Lav menu",
    newMenu: "Ny menu",
    startAsk: "Hvilke dage skal menuen dække?",
    startRest: "Fra i dag til søndag",
    startOnly: "Kun i dag",
    startNext: "Fra næste mandag",
    startKeeps: "Retterne før mandag bliver stående",
    startReplaces: "Laver nye retter til denne uge",
    startLater: "Næste uges retter bliver stående",
    startRedo: "Laver nye retter til næste uge",
    dinnerOne: "ret",
    startNone: "Ingen valgte dage tilbage",
    empty: "Der er ingen menu endnu. Tryk på knappen for at lave den første.",
    making: "Kokken kokkerer",
    took: "tog",
    open: "Vis opskrift",
    minutes: "min",
    ingredients: "Det skal du bruge",
    steps: "Sådan gør du",
    rate: "Hvad synes I?",
    hit: "Et hit",
    fine: "Ganske fin",
    dislike: "Ikke for mig",
    who: "Hvem kunne ikke lide den? Tryk på navnene, eller vælg Alle.",
    everyone: "Alle",
    saveAll: "Gem for alle",
    saveSome: "Gem for {n}",
    save: "Gem",
    saved: "Gemt",
    paidShort: "betalt",
    paidAsk: "skriv pris",
    paidEdit: "Skriv, hvad varen kostede",
    paidPlaceholder: "kr.",
    paidForget: "Glem",
    paidSaved: "Prisen er gemt og huskes til næste gang",
    paidForgotten: "Prisen er glemt",
    paidBad: "Skriv en pris over 0",
    titleMissing: "Navnet nævner {words}, men det er ikke i ingredienserne. Byt retten, så indkøbslisten passer.",
    titleShort: "mangler noget",
    toFixmate: "Gem i FixMate",
    inFixmate: "Gemt i FixMate med dato og pris",
    cheapOven: "Strømmen er billigere, hvis du starter kl. {start}. Så er maden færdig kl. {end}. Hold den varm ved mindst 65 grader.",
    startAt: "Start kl. {time} for at nå spisetiden",
    ownRecipe: "Jeres egen opskrift",
    ownShort: "egen",
    keepRecipe: "Gem som egen opskrift",
    dinnerTime: "Spisetid",
    dinnerOff: "Slå fra",
    dinnerHint: "Så får I besked, når det er tid til at gå i gang.",
    leadMinutes: "besked {n} min før",
    ownRecipes: "Egne opskrifter",
    ownPerMenu: "højst {n} pr. menu",
    recipeSaved: "Opskriften er gemt",
    eating: "Hvem spiser med?",
    eatingHint: "Kommer der gæster, eller er I færre end normalt? Mængderne og indkøbslisten regnes om for den dag.",
    extraAdults: "Ekstra voksne",
    extraChildren: "Ekstra børn",
    notEating: "Spiser ikke med",
    guests: "gæster",
    guest: "gæst",
    without: "uden",
    reset: "Nulstil",
    guestsSaved: "Mængderne er regnet om",
    swapOne: "Byt ret",
    leftovers: "Rester",
    leftoversFrom: "Rester fra",
    cookDouble: "Lav nok til i morgen",
    noLeftovers: "Lav ny ret i stedet",
    leftoversSaved: "Der laves nok til i morgen",
    leftoversOff: "Dagen får en ny ret",
    wishPlaceholder: "Ønske til den nye ret (valgfrit)",
    changePlaceholder: "Fx uden rødkål, eller noget med fisk",
    changeHint: "Ret retten beholder retten og ændrer kun det, du skriver. Byt ret giver en helt ny.",
    ownItems: "egne varer (pris eller skøn)",
    ownUpdate: "Opdatér priser",
    ownUpdated: "Priserne på jeres egne varer er opdateret",
    tellTitle: "Giv besked om ændringer",
    tellPick: "Vælg mobil …",
    tellSend: "Send besked",
    tellSent: "Beskeden er sendt",
    storeTitle: "Besked i butikken",
    storeOffHint: "Står du i en butik, får du det, der mangler på listen.",
    storeHint: "Sendes, når personen har stået lidt i butikken. Butikker i nærheden, der er med: {n}. Den bliver ved, til du slår den fra.",
    storeOn: "Til",
    storeOff: "Fra",
    storePickFirst: "vælg en mobil",
    storeWhen: "Når {name} er i butikken:",
    storeMore: "＋ endnu en mobil",
    storeNoHint: "Butikkerne hentes. Se igen om lidt.",
    storeNoPerson: "Der er ingen personer i Home Assistant endnu.",
    storeTry: "Prøv nu",
    storeTried: "Beskeden er sendt, som om du stod i butikken",
    fbTitle: "Fortæl kokken hvorfor",
    fbPlaceholder: "Fx mere sovs næste gang",
    fbSaved: "Kokken husker det til næste menu",
    fbLearned: "Kokken har hørt",
    fbForget: "Glem det",
    fbTags: {"too_long": "Tog for lang tid", "too_hard": "For besværlig", "bland": "Manglede smag", "too_strong": "For stærk eller krydret", "too_expensive": "For dyr", "kids_liked": "Børnene kunne lide den", "easy": "Nem at lave"},
    pctOf: "ca. {p} % · {done} af {total}",
    pctLeft: "ca. {time} tilbage",
    pctSoon: "snart færdig",
    pctLearn: "Første gang lærer kortet, hvor hurtig AI'en er",
    logTitle: "Kokkens samtale",
    logOff: "Slå til for at se, hvad der sendes til AI'en, hvad den svarer, og hvad kokken gør lige nu. Det gemmes kun i hukommelsen og slettes, når du slår det fra eller genstarter.",
    logEmpty: "Ingen samtale endnu. Den fyldes, næste gang kokken går i gang.",
    logIdle: "Kokken holder pause",
    logPrompt: "MenuMate spørger",
    logAnswer: "AI'en svarer",
    logWaiting: "AI'en skriver … svaret kommer samlet, når det er færdigt",
    logEvents: "Hvad er der sket?",
    logCopy: "Kopiér",
    logCopied: "Kopieret",
    logPictures: "{n} billeder sendt med",
    logPicture: "1 billede sendt med",
    logKinds: { menu: "Retter til menuen", adjust: "Ret retten", review: "Gennemgang af listen", receipt: "Kvittering" },
    adjust: "Ret retten",
    adjustEmpty: "Skriv først, hvad der skal ændres, fx uden rødkål",
    adjustDone: "Retten er rettet, og indkøbslisten er regnet om",
    adjustUndone: "Retten er som før",
    adjusted: "Rettet: {change}",
    undo: "Fortryd",
    swapMany: "Vælg flere",
    cancel: "Annullér",
    swapSelected: "Skift valgte",
    shopping: "Indkøb",
    pantry: "Lager",
    pantryHint: "Ting mærket \"bruges først\" går forud, når menuen laves. Det i fryseren bruges, når det passer (kan ændres under Konfigurér → Lager). Antal er valgfrit: \"rugbrød\" betyder, at I har noget. Tryk på en ting for at skrive en anden mængde. Det samme gør − og +: skriv det tal, der skal stå, og tryk OK. 0 fjerner den.",
    pantryPlaceholder: "Fx 2 kg kartofler, 6 æg, mælk",
    pantryAdd: "Læg på lager",
    pantryEmpty: "Intet på lageret endnu.",
    pantryRemove: "Fjern",
    pantryAdded: "Lagt på lageret",
    pantryStale: "Lageret er ændret, siden indkøbslisten blev lavet.",
    recalc: "Regn indkøbslisten om",
    recalculated: "Indkøbslisten er regnet om",
    openList: "Åbn indkøbslisten",
    walk: "Rækkefølge fra indgangen til kassen",
    itemsLeft: "mangler",
    noPrice: "med skønnet normalpris",
    stores: "Butikker",
    estimated: "Skønnet pris",
    onOffer: "Tilbud",
    tagOffer: "tilbud",
    tagRegular: "normalpris",
    tagPantry: "på lager",
    legendDeal: "Grøn = på tilbud denne uge",
    cost: "ca.",
    adults: "voksne",
    adult: "voksen",
    children: "børn",
    child: "barn",
    saving: "Sparemodus",
    maxStores: "Højst {n} butikker",
    oneStore: "Kun 1 butik",
    favorite: "Fast",
    spice: { none: "Ikke krydret", mild: "Mild", medium: "Middel krydret", hot: "Stærk", very_hot: "Meget stærk" },
    diet: {
      kid_friendly: "Børnevenlig", low_fat: "Fedtfattig", high_protein: "Højt protein",
      low_carb: "Få kulhydrater", vegetarian: "Vegetarisk", vegan: "Vegansk", gluten_free: "Glutenfri",
      lactose_free: "Laktosefri", no_pork: "Uden svinekød", one_pot: "Én gryde", extra_veg: "Ekstra grønt",
    },
    missing: "Kortet kan ikke finde MenuMate. Er integrationen sat op?",
    failed: "Det lykkedes ikke",
    swapped: "Retterne er skiftet",
    moved: "Retterne har byttet dag",
    moveDay: "Byt dag",
    moveHint: "Tryk på den dag, retten skal byttes med",
    moveHere: "Byt hertil",
    moveConfirm: "Byt {a} ({da}) og {b} ({db})?",
    moveYes: "Ja, byt dem",
    dragHint: "Træk i ⠿ for at flytte en ret til en anden dag",
    rated: "Tak, det er noteret",
    started: "Kokken er gået i gang",
    chefDefault: "Kokken",
    inKitchen: "er i køkkenet",
    stop: "Stop",
    confirmStop: "Tryk igen for at stoppe",
    stopped: "Stoppet – den gamle menu er der stadig",
    days: "Dage",
    weekdaysShort: ["Ma", "Ti", "On", "To", "Fr", "Lø", "Sø"],
    workdays: "Hverdage",
    allDays: "Alle 7",
    daysSaved: "Gemt – gælder fra næste menu",
    bigDish: "Stor ret med rester",
    bigOff: "Fra",
    bigRandom: "Tilfældig dag",
    wishesNext: "Ønsker til næste menu",
    wishesPlaceholder: "Fx noget med laks og en suppe",
    wishesSaved: "Ønsket er gemt til næste menu",
    cooked: "Lavet",
    cookedSaved: "Trukket fra lageret",
    cookedUndo: "Lagt tilbage på lageret",
    skipped: "Sprunget over",
    skipSaved: "Sprunget over – lageret er ikke rørt",
    skipUndo: "Ikke sprunget over alligevel",
    less: "Mindre",
    more: "Mere",
    editAmount: "Nyt tal",
    makeStaple: "Gør til basisvare",
    staples: "Basisvarer",
    staplesHint: "Ting, I altid har hjemme. Tryk på en, når den mangler, så kommer den på indkøbslisten.",
    stapleMissing: "mangler",
    stapleAdd: "Tilføj basisvare",
    staplePlaceholder: "Fx mælk",
    stapleAdded: "Basisvaren er tilføjet",
    staplesEmpty: "Ingen basisvarer.",
    preferred: "Foretrukne varer",
    preferredHint: "Den udgave, I altid køber. Opskrifter og indkøbsliste bruger den.",
    preferredItem: "Opskriften skriver (fx mælk)",
    preferredBuy: "I køber (fx skummælk)",
    preferredAdd: "Gem",
    preferredSaved: "Gemt",
    preferredEmpty: "Ingen endnu.",
    addItem: "Tilføj vare",
    addItemPlaceholder: "Tilføj vare til {store}",
    addAutoPlaceholder: "Skriv varer eller indsæt en liste",
    placeAll: "Det er alt – find butikker",
    placeBusy: "Finder butikker …",
    placed: "Varerne er lagt i butikkerne",
    placeHint: "Skriv alt, I mangler. Tryk så på knappen, så finder MenuMate den billigste butik.",
    youWrote: "Du skrev: {name}",
    itemAdded: "Sat på listen",
    milk: "Mælk, vi bruger",
    milkHint: "Bruges, hvor opskriften bare skriver «mælk». Kokosmælk, kærnemælk osv. røres ikke.",
    milkNames: { none: "Ingen bestemt", soedmaelk: "Sødmælk", letmaelk: "Letmælk", minimaelk: "Minimælk", skummaelk: "Skummælk" },
    milkSaved: "Gemt – regn indkøbslisten om for at bruge den nu",
    milkNotice: "Opskriften bruger {recipe}, men I plejer at bruge {usual}.",
    milkUse: "Brug {usual}",
    milkKeep: "Behold {recipe}",
    milkSwapped: "Retten bruger nu jeres mælk",
    milkKept: "Opskriftens mælk beholdes",
    avoid: "Undgå",
    favorites: "Bruges gerne",
    favoritesPlaceholder: "Fx kylling, hvidløg",
    favoriteAlways: "Altid",
    favoriteAdded: "Bruges gerne fra næste menu",
    favoriteToggle: "Tryk for at skifte mellem tit og altid",
    inSeason: "I sæson nu",
    seasoning: "Krydring",
    seasoningLevels: { light: "Mild", normal: "Normal", rich: "Godt krydret", bold: "Meget krydret" },
    time: "Tid",
    timePerDay: "Pr. dag",
    timeSame: "Samme alle dage",
    timeStandard: "Som standard",
    timeSaved: "Gemt – gælder fra næste menu",
    stepsDone: "{n} af {total} trin klaret",
    stepsReset: "Start forfra",
    avoidPlaceholder: "Fx svampe, koriander",
    avoidAdd: "Tilføj",
    avoidAdded: "Retter med det bliver afvist fra næste menu",
    themeTitle: "Tema for næste menu",
    themeNone: "Kokken bestemmer",
    themeOwn: "Skriv selv …",
    themePlaceholder: "Fx fransk bistro",
    themeSaved: "Temaet gælder for næste menu",
    themePresets: ["Dansk hverdag", "Italiensk", "Asiatisk", "Mexicansk", "Indisk", "Græsk", "Burgere og streetfood", "Hygge og langtidsretter", "Let og sundt", "Billig uge"],
    moreTitle: "Faste dage, hver uge og maskiner",
    kitchenTitle: "Køkkenmaskiner",
    kitchenPlaceholder: "Fx pizzaovn eller model",
    kitchenSaved: "Kokken tager hensyn til det fra næste menu",
    kitchenHint: "Skriv bare typen eller modellen, fx Ooni Koda 16.",
    fixedTitle: "Faste dage",
    fixedOffHint: "Vælg selv, hvad en ugedag skal være, fx fredag = pizza.",
    fixedPlaceholder: "Kokken bestemmer",
    fixedSaved: "De faste dage er gemt",
    weeklyTitle: "Hver uge",
    weeklyPlaceholder: "Fx kylling, fisk, suppe",
    weeklyHint: "Mindst så mange på hver ny menu. Kokken vælger resten.",
    weeklySaved: "Gælder fra næste menu",
    whyTitle: "Hvorfor denne ret?",
    usesMachine: "Laves i: {items}",
    remaTitle: "REMA-appen",
    remaSend: "Send til REMA-appen",
    remaWho: "Hvem skal have listen?",
    remaAll: "Hele listen",
    remaOnly: "Kun REMA-varer",
    remaSending: "Sender til REMA-appen …",
    remaSent: "{account}: {n} sendt til «{list}», {same} stod der i forvejen",
    chefName: "Kokkens navn",
    chefSaved: "Kokken har fået nyt navn",
    cookOpen: "Kogetilstand",
    cookNext: "Næste trin",
    cookPrev: "Forrige",
    cookDone: "Færdig. Velbekomme!",
    cookStep: "Trin {n} af {total}",
    cookStart: "Start {n} min",
    cookOwn: "Antal min",
    cookAwake: "Skærmen bliver tændt, mens I laver mad",
    cookSleep: "Skærmen kan slukke her. Det kræver https og en nyere app at holde den tændt",
    cookMark: "Marker som lavet",
    timers: "Ure",
    timerRing: "Ringer nu",
    timerStop: "Stop uret",
    timerStarted: "Uret går",
    voteTitle: "Familien stemmer",
    voteMe: "Jeg er",
    voteFor: "Stem på {dish}",
    voteAgainst: "Stem imod {dish}",
    voteWin: "{dish} fører",
    voteUse: "Brug vinderen",
    voteClosed: "Menuen er godkendt, så stemmerne er låst",
    voteAsk: "Bed dem stemme",
    barAsk: "Hvad passer til?",
    barLooking: "Kigger i baren…",
    barFits: "Fra jeres egen bar:",
    barNone: "Der står ikke en flaske i baren, der passer til retten.",
    barDrinks: "Drinks, I kan lave nu: {drinks}",
    barWhole: "Hele flasken",
    barRest: "Resten ({cl} cl)",
    barGlass: "1 glas ({cl} cl)",
    barGlasses: "2 glas ({cl} cl)",
    barHint: "Trækkes fra lageret i BarMate, når du vælger.",
    barChosen: "{name} ({cl} cl) er valgt til {dish}",
    barUsed: "Valgt og trukket fra i BarMate",
    barBack: "Sat tilbage i baren",
    voteAsked: "Beskeden er sendt",
    stockTitle: "Har I stadig det?",
    stockYes: "Ja",
    stockGone: "Brugt",
    stockLater: "Om en uge",
    stockAll: "Ja til det hele",
    stockMore: "… og {n} mere",
    checkWhen: "Spørg, om den stadig er der, d.",
    checkAuto: "(valgt automatisk)",
    checkOn: "tjekkes",
    checkReset: "Automatisk",
    checkSaved: "Datoen er gemt",
    firstTitle: "Kom godt i gang",
    firstCard: "Kortet er sat på dit dashboard",
    firstAi: "Sæt en AI op",
    firstAiText: "Den finder på retterne. Indstillinger → Enheder & tjenester → Tilføj integration, og vælg fx Ollama eller Google Gemini. Tilføj derefter en AI-opgave på den.",
    firstPantry: "Skriv, hvad I har hjemme",
    firstPantryText: "Så bruges det først, og I køber det ikke igen. Kan springes over.",
    firstPantryGo: "Gå til Lager",
    firstMenu: "Lav den første menu",
    firstMenuText: "Det kan tage nogle minutter. Du kan godt lukke appen imens.",
    votePick: "Vælg navn",
    voteToday: "På menuen",
    sayPlaceholder: "Skriv til kokken, fx: vi spiser ude på fredag",
    sayGo: "Send",
    sayTitle: "Sig det til kokken",
    sayHint: "Skriv eller sig flere ting på én gang, fx: Sæt mælk og kaffe på listen, vi har brugt smør, og vi får to gæster på lørdag.",
    scan: "Scan stregkode",
    scanTitle: "Scan en vare",
    scanHint: "Hold stregkoden foran kameraet",
    scanType: "Skriv tallene selv",
    scanFind: "Find varen",
    scanUnknown: "Varen er ikke kendt. Skriv navnet, så huskes det til næste gang.",
    scanKnown: "Tjek navn og mængde, før den lægges på lager.",
    scanName: "Navn",
    scanAmount: "Mængde, fx 400 g",
    scanSave: "Læg på lager",
    scanSaved: "Lagt på lageret",
    scanAgain: "Scan den næste",
    scanNoCamera: "Kameraet kan ikke bruges her. Åbn Home Assistant-appen, eller skriv tallene.",
    scanFrozen: "I fryseren",
    bargains: "Usædvanligt billigt lige nu",
    bargainOff: "{percent} % under normalprisen",
    bargainTo: "til og med",
    reportTitle: "Ugens opgørelse",
    reportSpent: "Brugt",
    reportSaved: "Sparet på tilbud",
    reportMeals: "Aftener lavet mad",
    reportRescued: "Reddet mad",
    reportItems: "Reddet fra skraldespanden: {items}",
    reportBefore: "Ugen før: {amount}",
    wallTonight: "I aften",
    wallStart: "Gå i gang om",
    wallNow: "Det er tid til at gå i gang",
    wallEat: "Vi spiser kl. {time}",
    wallTomorrow: "I morgen",
    wallNone: "Ingen ret i aften",
    wallDone: "Lavet. Velbekomme!",
  },
  en: {
    title: "MenuMate",
    week: "Week",
    dinners: "Dinners",
    price: "Est. price",
    deals: "On offer",
    today: "Today",
    makeMenu: "Make menu",
    newMenu: "New menu",
    startAsk: "Which days should the menu cover?",
    startRest: "From today to Sunday",
    startOnly: "Only today",
    startNext: "From next Monday",
    startKeeps: "The dishes before Monday stay",
    startReplaces: "Makes new dishes for this week",
    startLater: "Next week's dishes stay",
    startRedo: "Makes new dishes for next week",
    dinnerOne: "dinner",
    startNone: "No chosen days left",
    empty: "There is no menu yet. Press the button to make the first one.",
    making: "The chef is cooking",
    took: "took",
    open: "Show recipe",
    minutes: "min",
    ingredients: "You will need",
    steps: "How to make it",
    rate: "What did you think?",
    hit: "A hit",
    fine: "Pretty good",
    dislike: "Not for me",
    who: "Who did not like it? Tap the names, or pick Everyone.",
    everyone: "Everyone",
    saveAll: "Save for everyone",
    saveSome: "Save for {n}",
    save: "Save",
    saved: "Saved",
    paidShort: "paid",
    paidAsk: "enter price",
    paidEdit: "Write what the item cost",
    paidPlaceholder: "price",
    paidForget: "Forget",
    paidSaved: "The price is saved and remembered for next time",
    paidForgotten: "The price is forgotten",
    paidBad: "Write a price above 0",
    titleMissing: "The name mentions {words}, but it isn't in the ingredients. Swap the dish so the shopping list fits.",
    titleShort: "missing something",
    toFixmate: "Save in FixMate",
    inFixmate: "Saved in FixMate with date and price",
    cheapOven: "Power is cheaper if you start at {start}. The food is then ready at {end}. Keep it hot at 65 degrees or more.",
    startAt: "Start at {time} to eat on time",
    ownRecipe: "Your own recipe",
    ownShort: "own",
    keepRecipe: "Save as own recipe",
    dinnerTime: "Dinner time",
    dinnerOff: "Turn off",
    dinnerHint: "You get a message when it is time to start cooking.",
    leadMinutes: "message {n} min before",
    ownRecipes: "Own recipes",
    ownPerMenu: "at most {n} per menu",
    recipeSaved: "The recipe is saved",
    eating: "Who is eating?",
    eatingHint: "Guests coming, or fewer people than usual? The amounts and shopping list are recalculated for that day.",
    extraAdults: "Extra adults",
    extraChildren: "Extra children",
    notEating: "Not eating",
    guests: "guests",
    guest: "guest",
    without: "without",
    reset: "Reset",
    guestsSaved: "The amounts were recalculated",
    swapOne: "Swap dish",
    leftovers: "Leftovers",
    leftoversFrom: "Leftovers from",
    cookDouble: "Make enough for tomorrow",
    noLeftovers: "Make a new dish instead",
    leftoversSaved: "Enough will be made for tomorrow",
    leftoversOff: "The day gets a new dish",
    wishPlaceholder: "Request for the new dish (optional)",
    changePlaceholder: "E.g. without red cabbage, or something with fish",
    changeHint: "Change dish keeps the dish and changes only what you write. Swap dish gives a completely new one.",
    ownItems: "own items (price or estimate)",
    ownUpdate: "Update prices",
    ownUpdated: "The prices of your own items are updated",
    tellTitle: "Tell about changes",
    tellPick: "Choose phone …",
    tellSend: "Send message",
    tellSent: "The message is sent",
    storeTitle: "Message in the store",
    storeOffHint: "When you are in a store, you get what is missing on the list.",
    storeHint: "Sent when the person has been in the store for a little while. Stores nearby that are included: {n}. It stays on until you turn it off.",
    storeOn: "On",
    storeOff: "Off",
    storePickFirst: "choose a phone",
    storeWhen: "When {name} is in the store:",
    storeMore: "＋ another phone",
    storeNoHint: "The stores are being fetched. Look again in a moment.",
    storeNoPerson: "There are no people in Home Assistant yet.",
    storeTry: "Try now",
    storeTried: "The message is sent as if you were in the store",
    fbTitle: "Tell the chef why",
    fbPlaceholder: "E.g. more sauce next time",
    fbSaved: "The chef remembers it for the next menu",
    fbLearned: "The chef has heard",
    fbForget: "Forget it",
    fbTags: {"too_long": "Took too long", "too_hard": "Too much work", "bland": "Lacked flavour", "too_strong": "Too spicy or strong", "too_expensive": "Too expensive", "kids_liked": "The kids liked it", "easy": "Easy to make"},
    pctOf: "approx. {p}% · {done} of {total}",
    pctLeft: "approx. {time} left",
    pctSoon: "almost done",
    pctLearn: "The first time, the card learns how fast the AI is",
    logTitle: "The chef's conversation",
    logOff: "Turn it on to see what is sent to the AI, what it answers and what the chef is doing right now. It is only kept in memory and deleted when you turn it off or restart.",
    logEmpty: "No conversation yet. It fills up the next time the chef starts.",
    logIdle: "The chef is taking a break",
    logPrompt: "MenuMate asks",
    logAnswer: "The AI answers",
    logWaiting: "The AI is writing … the answer arrives in one piece when it is done",
    logEvents: "What happened?",
    logCopy: "Copy",
    logCopied: "Copied",
    logPictures: "{n} pictures attached",
    logPicture: "1 picture attached",
    logKinds: { menu: "Dishes for the menu", adjust: "Change a dish", review: "Review of the list", receipt: "Receipt" },
    adjust: "Change dish",
    adjustEmpty: "First write what to change, e.g. without red cabbage",
    adjustDone: "The dish is changed, and the shopping list is recalculated",
    adjustUndone: "The dish is as before",
    adjusted: "Changed: {change}",
    undo: "Undo",
    swapMany: "Pick several",
    cancel: "Cancel",
    swapSelected: "Swap selected",
    shopping: "Shopping",
    pantry: "Pantry",
    pantryHint: "Items marked \"use first\" come first when the menu is made. The freezer is used when it fits (change it under Configure → Pantry). An amount is optional: \"rye bread\" means you have some. Tap an item to type another amount. So do − and +: write the number it should be and press OK. 0 removes it.",
    pantryPlaceholder: "E.g. 2 kg potatoes, 6 eggs, milk",
    pantryAdd: "Add to pantry",
    pantryEmpty: "Nothing in the pantry yet.",
    pantryRemove: "Remove",
    pantryAdded: "Added to the pantry",
    pantryStale: "The pantry changed after the shopping list was made.",
    recalc: "Recalculate the shopping list",
    recalculated: "The shopping list was recalculated",
    openList: "Open the shopping list",
    walk: "In walking order, from the entrance to the checkout",
    itemsLeft: "to get",
    chili: "Chilli",
    chiliSaved: "Saved – applies from the next menu",
    chiliLevels: { none: "None", mild: "Mild", medium: "Medium", hot: "Hot", very_hot: "Very hot" },
    tabMenu: "Menu",
    tabShop: "Shopping",
    tabPantry: "Pantry",
    tabMoney: "Economy",
    tabBook: "Recipes",
    tabOrder: "Order of the tabs",
    tabOrderHint: "Move a tab with the arrows. The first one opens when the card is shown. Applies to this screen.",
    tabLeft: "Move {tab} left",
    tabRight: "Move {tab} right",
    tabReset: "Reset the order",
    bk: {
      title: "Recipes", add: "New recipe", none: "No recipes yet. Fetch one from a link, take a picture of a cookbook, or write it yourself.", noHits: "No recipes match what you chose.",
      search: "Search by name or ingredient", all: "All", quick20: "20 min or less", favs: "Favourites", back: "Back", perMenu: "On the automatic menu",
      fromLink: "From a link", linkHint: "Paste the link to the recipe", fetch: "Fetch", fromPhoto: "From pictures", photoHint: "Take a picture of the page in the cookbook, or choose a screenshot. Up to {max} pictures of the same recipe. It needs an AI model that can see pictures.", camera: "Take a picture", pick: "Choose pictures", read: "Read the recipe", write: "Write it yourself",
      sent: "Reading the recipe. You can close the card meanwhile.", ready: "A recipe is ready. Look it through before it is saved.", look: "Look it through", discard: "Discard", dismiss: "Close",
      checkForm: "Look it through and correct what is wrong. Nothing is saved yet.", missing: "Must be filled in", unread: "Could not be read. Write them yourself if they are needed:",
      name: "Name", kind: "Kind (choose several if you like)", picture: "Picture (optional)", pictureHint: "The picture is only kept in your own Home Assistant.", pictureNew: "Choose picture", pictureOther: "Choose another", pictureGone: "Remove the picture", planAs: "What is it that day?", noNutrition: "Too few of the ingredients are known to calculate calories.", notCounted: "Not included: {items}", ofMakes: "1 of {n}", minutes: "Minutes in total (also baking, rising and freezing)", servings: "The recipe is for", makes: "people (or write e.g. pieces)", ingredients: "Ingredients, one per line. Write e.g. “Cream:” as a heading for a part", steps: "Method, one step per line", source: "Link or the name of the book", tags: "Tags", ownTag: "Own tag",
      save: "Save recipe", saved: "The recipe is saved", fill: "Write a name, minutes, number and ingredients", people: "people", person: "person", min: "min", hour: "h",
      offMenu: "Only dinners written for a number of people can be on the automatic menu.",
      ing: "Ingredients", how: "Method", open: "Open the original recipe", edit: "Edit", remove: "Delete", sure: "Tap again to delete", removed: "Deleted. It stays in the bin for 30 days", avoid: "Contains something from your Avoid list: {items}", save_file: "Save all to a file", load_file: "Load from file", fileDone: "{added} loaded, {same} were already here", fileFailed: "{n} could not be read", bin: "Bin", binHint: "Deleted recipes stay here for 30 days. Then they are gone for good.", binEmpty: "The bin is empty.", restore: "Restore", restored: "The recipe is restored", binGone: "Delete for good", binSure: "Tap again", binDone: "The recipe is deleted for good", daysLeft: "{n} days left", dayLeft: "1 day left", mix: "Combine with another", fav: "Favourite",
      plan: "Make shopping list", planDay: "Which day?", planPeople: "How many should it be for?", planNote: "The recipe is for {n}. The amounts only change if you write another number.", planSwap: "Replace “{dish}” that day", planGo: "Put on the day and make the shopping list", planned: "Put on {day}. Check that you have everything at home.",
      mixTitle: "Combine two recipes", mixHint: "Choose what to take from each, e.g. the base from one and the cream from the other.", mixPick: "Choose the other recipe", mixTimes: "Make this much of it: ×", mixAll: "All", mixNone: "None", mixGo: "Combine into one recipe", mixScaled: "The ingredients are multiplied. Numbers inside the method are not, so correct them yourself.", mixEmpty: "Choose at least one ingredient from each recipe",
      haveTitle: "Do you have it at home?", haveHint: "MenuMate assumes you have these, so they are not on the shopping list.", have: "We have it", lack: "Missing", haveAll: "We have it all", onList: "on the shopping list", staple: "staple", stock: "in the pantry", buy: "to buy",
      forN: "for {n}", made: "Made", unmade: "Not made after all", off: "Remove from the day", offDone: "Removed. The shopping list is recalculated.", madeDone: "Subtracted from the pantry", extraOnly: "Extra",
    },
    spentIn: "Spent in {month}",
    budget: "Budget",
    left: "Left",
    perDayLeft: "per day for the rest of the month",
    afterList: "after the rest of the list",
    overBy: "Over budget by {amount}",
    tight: "If you buy the rest of the list ({amount}), you go over budget.",
    thisWeek: "This week",
    actualPart: "{amount} from receipts",
    estPart: "{amount} estimated from ticked items",
    weeks: "Week by week",
    sourceActual: "receipt",
    sourceEst: "estimate",
    receipts: "Receipts",
    receiptHint: "Enter what the trip actually cost. The receipt only replaces the estimate for what was bought in the same store on those days.",
    receiptAmount: "Amount, e.g. 412.50",
    receiptStore: "Store (optional)",
    receiptNoStore: "Choose store (optional)",
    receiptOther: "Other store …",
    receiptOtherName: "Store name",
    byStore: "Receipts by store",
    noStore: "No store",
    receiptAdd: "Save receipt",
    receiptSaved: "The receipt is saved",
    receiptRemove: "Delete the receipt",
    cold: "Cold",
    eatOut: "We're eating out",
    eatOutWeek: "Out every {day}",
    eatingOut: "Eating out",
    eatInUndo: "Undo",
    eatOutSaved: "The dish is off the menu, and the shopping list is recalculated",
    dropDish: "Remove the dish",
    dropSure: "Tap again to remove",
    dropHint: "Only what this dish needed leaves the shopping list. What other dishes use, and what you have bought, stays.",
    dropped: "The dish and its part of the shopping are removed",
    droppedStale: "The dish is removed, but prices could not be fetched. Recalculate the list when you are online",
    droppedLine: "Removed: {dish} ({day})",
    dropUndo: "Undo",
    dropBack: "The dish is back on the menu",
    checkTitle: "Check that it adds up",
    checkHint: "Compare receipts, ticked items, the pantry and the shopping list. Nothing changes until you choose.",
    checkGo: "Check now",
    checkAgain: "Check again",
    checkOk: "Everything matches",
    checkFound: "{n} things to look at",
    checkFoundOne: "1 thing to look at",
    checkSafe: "Fix everything safe ({n})",
    checkAllEst: "Remove all estimates ({n})",
    checkAllEstSure: "Tap again: remove {n} estimates",
    checkAllUsed: "It is all used ({n})",
    checkAllBack: "Put it all in the pantry ({n})",
    checkDone: "Fixed",
    estSee: "See the estimates",
    putBack: "Put in the pantry",
    putBackDone: "Put in the pantry",
    notHere: "not in the pantry",
    eatOutWeekSaved: "{day} is turned off from now on, and the dish is off the menu",
    stepsMissing: "The method uses {items}, which is not in the ingredients. Do you have it?",
    missHave: "We have it",
    missBuy: "Must buy",
    missOk: "All set",
    missAdded: "{text} is on the shopping list",
    missGuessed: "{text} is on the shopping list. The amount is a guess, as the recipe does not say",
    altTitle: "Other suggestions",
    altHint: "Dishes from the same pool that fit the day's time. The AI is not used.",
    altUse: "Use it",
    altUsed: "The dish is swapped, and the shopping list is recalculated",
    approveWait: "The menu's items wait for your approval before they go on your usual list.",
    approveBtn: "Approve menu",
    approved: "The menu is approved",
    approveUndo: "Undo",
    learnedTitle: "Learned",
    learnedHint: "Was in several dishes {who} did not like. Press + to put it on Avoid.",
    learnedAll: "you",
    receiptPhoto: "Choose pictures",
    receiptCamera: "Take photo",
    receiptMore: "Take another photo",
    receiptGo: "Read the receipt",
    receiptGoOne: "Read as one receipt",
    receiptGoMany: "Read as {n} receipts",
    receiptTray: "{n} of {max} pictures ready. They stay on the card until you press read.",
    receiptTrayMany: "Is it one long receipt, or several different ones?",
    receiptFull: "At most {max} pictures at a time",
    receiptDrop: "Remove the picture",
    receiptBadImage: "The picture cannot be read. Take it again or choose another",
    receiptClear: "Remove all",
    receiptPhotoHint: "Take one or more photos, or choose screenshots from the store's app, e.g. Scan & Go. Nothing is read until you press read.",
    receiptNoAdmin: "Only an administrator can upload pictures to Home Assistant",
    todayNone: "No dish today.",
    todayNext: "Next: {dish} ({day})",
    receiptBad: "Enter an amount above 0",
    receiptSent: "The picture is sent. You can close the app meanwhile.",
    noDate: "Date missing",
    dateSave: "Save date",
    dateEdit: "Correct the date",
    dateSaved: "The date is saved",
    lineHint: "Tap a line to correct it. The pantry follows, and the correction is remembered.",
    lineWhat: "What is it?",
    lineFix: "Correct the line",
    lineName: "Item, e.g. coconut flour",
    lineAmount: "Amount, e.g. 200 g",
    lineCat: "Category",
    lineCancel: "Cancel",
    lineOpen: "show items",
    linePrice: "Total price, e.g. 14.95",
    lineBadPrice: "Write the price as e.g. 14.95",
    lineAdd: "Add an item that is missing",
    lineRemove: "Delete the line",
    lineSure: "Tap again to delete",
    lineSays: "The receipt says",
    lineRecheck: "Look the items up at REMA again",
    lineChanged: "{n} lines corrected",
    lineChangedOne: "1 line corrected",
    lineSame: "There was nothing to correct",
    lineSaved: "Corrected, also in the pantry",
    lineSavedOnly: "Corrected. The pantry is unchanged, because the item is not there as on the receipt",
    receiptItem: "1 item",
    receiptItems: "{n} items",
    sourceBoth: "partly receipt",
    boughtTitle: "Spent and bought",
    limitOf: "{spent} of {limit}",
    limitLabel: "Limit per month (DKK)",
    limitSave: "Save limit",
    limitSaved: "The limit is saved. You are told when you get close",
    limitGone: "The limit is removed",
    limitBad: "Enter an amount, or 0 for no limit",
    historyTitle: "The last months",
    thrownTitle: "Thrown out",
    thrownGo: "Thrown out",
    thrownAsk: "Throw out, and note what it cost",
    thrownSaved: "Taken out of the pantry and noted as thrown out",
    thrownHint: "An estimate from what the items usually cost.",
    boughtModes: { week: "Week", month: "Month", year: "Year" },
    boughtPrev: "Previous period",
    boughtNext: "Next period",
    boughtActual: "from receipts",
    boughtGuess: "estimated from what you ticked",
    boughtMixed: "{actual} from receipts · about {guess} estimated",
    verReload: "reload",
    verOld: "The card is version {card}, but Home Assistant runs {ha}. Tap to reload.",
    boughtNone: "Nothing has been bought in this period yet.",
    boughtRest: "Discounts, deposits and amounts without items",
    boughtTimes: "{n} times",
    boughtStores: "Shopped in {n} stores",
    boughtTrip: "1 trip",
    boughtTrips: "{n} trips",
    boughtStore: "Shopped in 1 store",
    meals: "Meals cooked",
    mealAvg: "avg. per portion",
    mealCost: "Cost approx. {cost} · {pp} per portion",
    mealGuess: "partly estimated",
    noMoney: "Tick items on the shopping list or enter receipts to see what the food costs.",
    budgetLabel: "Food budget per month",
    budgetPlaceholder: "DKK per month, e.g. 3400",
    budgetBad: "Enter an amount, or 0 for no budget",
    budgetSave: "Save budget",
    budgetSaved: "The budget is saved",
    budgetOff: "No budget set",
    resetTitle: "Reset memory",
    resetHint: "Choose what MenuMate should forget. This week's menu, the pantry and the shopping list stay.",
    resetParts: { dishes: "Dishes you have had and your ratings", prices: "Prices MenuMate has seen", economy: "Economy: purchases, receipts and meals" },
    resetGo: "Reset selected",
    resetConfirm: "Tap again to reset",
    resetDone: "The memory is reset",
    clearList: "Delete the whole list",
    clearConfirm: "Tap again: everything on the list is deleted",
    clearTicked: "Delete the ticked ({n})",
    clearedTicked: "The ticked items are deleted",
    cleared: "The shopping list is cleared. “Recalculate” makes it again.",
    easy: "Easy evening",
    easyToday: "Easy evening",
    recalcHint: "Fast: works out amounts and prices without AI",
    review: "Review with AI",
    reviewHint: "The AI looks for wrong products, duplicates and cheaper choices. You decide what is changed.",
    reviewTitle: "Suggestions from the AI",
    reviewNone: "The AI found nothing to change on the list.",
    reviewUse: "Use",
    reviewFind: "Find another",
    reviewNo: "No thanks",
    reviewKinds: { same: "Same item", cheaper: "Cheaper", wrong: "Wrong product?", search: "Found under another name" },
    reviewFirst: "First thought",
    reviewInstead: "Instead",
    reviewWrong: "{product} may not be what the recipe means.",
    reviewFor: "For {dishes}",
    reviewSaves: "saves about {amount}",
    reviewDone: "The list is updated",
    firstThought: "The chef first thought of {item}",
    undoSwap: "Undo",
    checks: { both: "✓ confirmed in two places", conflict: "the store's own price", store: "the store's own price", leaflet: "only from eTilbudsavis", estimate: "estimate" },
    waste: "Food waste offers nearby",
    wasteHint: "Reduced because of a short date. The numbers change quickly, so an item may be gone.",
    wasteBefore: "was {price}",
    wasteLeft: "{n} left",
    wasteEnds: "until",
    wasteAdd: "Add to the list",
    fridge: "Dish from fridge or freezer",
    fridgeHint: "Write what you have and want to use today, also things not in the pantry. The weekly menu is not changed.",
    fridgePlaceholder: "E.g. chicken breast, leek, cream",
    fridgeSource: "The food comes from",
    fridgeSources: { both: "Both", fridge: "🥛 Fridge and cupboard", freezer: "❄️ Freezer", typed: "Only what I write" },
    fridgeThaw: "Must thaw in the fridge first: {items}",
    readyOn: "If you take it out now, the dish can be made {day} at the earliest.",
    thawQuick: "Needed today? Put it in a sealed bag in cold water, change the water every half hour, and cook it right away.",
    thawTime: "about {n} hours",
    thawDaysTime: "about {n} days",
    thawPantry: "thaw {time} · ready {day}",
    thawLate: "Will not thaw in the fridge in time for this day. {day} at the earliest: swap days, or use cold water.",
    dayToday: "today",
    dayTomorrow: "tomorrow",
    fridgeWish: "Wish, e.g. something with pasta",
    fridgeGo: "Suggest a dish",
    fridgeAgain: "Another suggestion",
    fridgeClose: "Close",
    fridgeMissing: "You are missing",
    fridgeAll: "You have everything",
    fridgeShop: "Add to the list",
    fridgeShopped: "Added to the shopping list",
    fridgeSave: "Save the recipe",
    fridgeCooked: "Cooked",
    fridgeCookedDone: "Taken from the pantry",
    fridgeAway: "Remove the suggestion",
    toBuy: "missing",
    frozen: "in the freezer",
    frozenOn: "Mark as frozen, so you are reminded to take it out",
    frozenOff: "No longer in the freezer",
    thaw: "Thaw",
    thawText: "Take out of the freezer by {day}: {items}",
    cookTitle: "Who cooks",
    cookNone: "Nobody chosen",
    cookWeekly: "Every {day}",
    cookSaved: "Saved",
    cookOn: "Turn on",
    cookOff: "Turn off",
    cookOffHint: "Choose a person for each day, who gets the messages.",
    cookPhone: "Messages to {name}",
    cookPhoneUsual: "The usual recipients",
    listStale: "The menu or pantry changed after the list was made. Recalculate it so it fits.",
    easyStarted: "The chef is finding something easy …",
    guess: "estimate",
    expiringTitle: "Use soon",
    colors: "Colours",
    colorsSaved: "The colours are saved on this screen",
    history: "History",
    historyBack: "This week's menu",
    historyEmpty: "No dishes that week.",
    historyNamesOnly: "From before the history was added: only the name is kept.",
    keepLabel: "Keep for",
    keep: { 90: "3 months", 182: "½ year", 365: "1 year", 730: "2 years" },
    keepSaved: "Saved – this is how far back you can see meal plans",
    prevWeek: "Previous week",
    nextWeek: "Next week",
    thisWeekShort: "this week",
    cookedShort: "cooked",
    leftoversShort: "leftovers",
    loading: "Loading",
    unit: "Unit",
    again: "Make again",
    againWish: "{dish} again, please",
    againSaved: "Added as a request for the next menu",
    againAlready: "It is already among the requests for the next menu",
    ownColors: "Your colours",
    lookMore: "Style, background and size",
    colorMain: "Main",
    colorAccent: "Accent",
    colorText: "Text",
    colorTitle: "Title 1",
    colorTitle2: "Title 2",
    colorAuto: "Auto",
    colorAutoHint: "Pick white or dark text and title automatically, so they can be read on the colour",
    colorsLocked: "The card's settings have fixed colours (theme, color, accent, text_color, title_color or title_color_2), and they win.",
    nutrition: "Nutrition",
    per100: "per 100 g",
    perPortion: "per portion",
    kcal: "kcal",
    protein: "Protein",
    fat: "Fat",
    carbs: "Carbs",
    nutritionNote: "Estimated from the ingredients",
    coreTemp: "Core temperature",
    coreTempHint: "Measure in the thickest part with a meat thermometer.",
    useFirst: "use first",
    expires: "best before",
    expiresSoon: "use soon",
    noPrice: "with an estimated regular price",
    stores: "Stores",
    estimated: "Estimated price",
    onOffer: "Offers",
    tagOffer: "on offer",
    tagRegular: "regular price",
    tagPantry: "in the pantry",
    legendDeal: "Green = on offer this week",
    cost: "approx.",
    adults: "adults",
    adult: "adult",
    children: "children",
    child: "child",
    saving: "Saving mode",
    maxStores: "At most {n} stores",
    oneStore: "1 store only",
    favorite: "Favourite",
    spice: { none: "Not spicy", mild: "Mild", medium: "Medium", hot: "Hot", very_hot: "Very hot" },
    diet: {
      kid_friendly: "Kid-friendly", low_fat: "Low fat", high_protein: "High protein",
      low_carb: "Low carb", vegetarian: "Vegetarian", vegan: "Vegan", gluten_free: "Gluten free",
      lactose_free: "Lactose free", no_pork: "No pork", one_pot: "One pot", extra_veg: "Extra veg",
    },
    missing: "The card cannot find MenuMate. Is the integration set up?",
    failed: "That did not work",
    swapped: "The dishes were swapped",
    moved: "The dishes swapped days",
    moveDay: "Move day",
    moveHint: "Tap the day to swap this dish with",
    moveHere: "Swap here",
    moveConfirm: "Swap {a} ({da}) and {b} ({db})?",
    moveYes: "Yes, swap them",
    dragHint: "Drag ⠿ to move a dish to another day",
    rated: "Thanks, noted",
    started: "The chef has started",
    chefDefault: "The chef",
    inKitchen: "is in the kitchen",
    stop: "Stop",
    confirmStop: "Tap again to stop",
    stopped: "Stopped – the old menu is still there",
    days: "Days",
    weekdaysShort: ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"],
    workdays: "Weekdays",
    allDays: "All 7",
    daysSaved: "Saved – applies from the next menu",
    bigDish: "Big dish with leftovers",
    bigOff: "Off",
    bigRandom: "Random day",
    wishesNext: "Requests for the next menu",
    wishesPlaceholder: "E.g. something with salmon and a soup",
    wishesSaved: "Saved for the next menu",
    cooked: "Cooked",
    cookedSaved: "Subtracted from the pantry",
    cookedUndo: "Put back in the pantry",
    skipped: "Skipped",
    skipSaved: "Skipped – the pantry is untouched",
    skipUndo: "Not skipped after all",
    less: "Less",
    more: "More",
    editAmount: "New number",
    makeStaple: "Make it a staple",
    staples: "Staples",
    staplesHint: "Things you always have at home. Tap one when it runs out, and it goes on the shopping list.",
    stapleMissing: "missing",
    stapleAdd: "Add staple",
    staplePlaceholder: "E.g. milk",
    stapleAdded: "The staple was added",
    staplesEmpty: "No staples.",
    preferred: "Preferred items",
    preferredHint: "The version you always buy. Recipes and the shopping list use it.",
    preferredItem: "The recipe says (e.g. milk)",
    preferredBuy: "You buy (e.g. skimmed milk)",
    preferredAdd: "Save",
    preferredSaved: "Saved",
    preferredEmpty: "None yet.",
    addItem: "Add item",
    addItemPlaceholder: "Add item to {store}",
    addAutoPlaceholder: "Write items or paste a list",
    placeAll: "That is all – find stores",
    placeBusy: "Finding stores …",
    placed: "The items are in their stores",
    placeHint: "Write everything you need. Then press the button, and MenuMate finds the cheapest store.",
    youWrote: "You wrote: {name}",
    itemAdded: "Added to the list",
    milk: "Milk we use",
    milkHint: "Used where the recipe just says «milk». Coconut milk, buttermilk etc. are not touched.",
    milkNames: { none: "No particular", soedmaelk: "Whole milk", letmaelk: "Semi-skimmed", minimaelk: "1% milk", skummaelk: "Skimmed milk" },
    milkSaved: "Saved – recalculate the shopping list to use it now",
    milkNotice: "The recipe uses {recipe}, but you usually use {usual}.",
    milkUse: "Use {usual}",
    milkKeep: "Keep {recipe}",
    milkSwapped: "The dish now uses your milk",
    milkKept: "The recipe's milk is kept",
    avoid: "Avoid",
    favorites: "Use often",
    favoritesPlaceholder: "E.g. chicken, garlic",
    favoriteAlways: "Always",
    favoriteAdded: "Used often from the next menu",
    favoriteToggle: "Tap to switch between often and always",
    inSeason: "In season now",
    seasoning: "Seasoning",
    seasoningLevels: { light: "Mild", normal: "Normal", rich: "Well seasoned", bold: "Richly spiced" },
    time: "Time",
    timePerDay: "Per day",
    timeSame: "Same every day",
    timeStandard: "Standard",
    timeSaved: "Saved – applies from the next menu",
    stepsDone: "{n} of {total} steps done",
    stepsReset: "Start over",
    avoidPlaceholder: "E.g. mushrooms, coriander",
    avoidAdd: "Add",
    avoidAdded: "Dishes with it are rejected from the next menu",
    themeTitle: "Theme for the next menu",
    themeNone: "The chef decides",
    themeOwn: "Write your own …",
    themePlaceholder: "E.g. French bistro",
    themeSaved: "The theme applies to the next menu",
    themePresets: ["Danish classics", "Italian", "Asian", "Mexican", "Indian", "Greek", "Burgers and street food", "Cosy slow food", "Light and healthy", "Budget week"],
    moreTitle: "Fixed days, every week and machines",
    kitchenTitle: "Kitchen machines",
    kitchenPlaceholder: "E.g. pizza oven or model",
    kitchenSaved: "The chef takes it into account from the next menu",
    kitchenHint: "Just write the type or the model, e.g. Ooni Koda 16.",
    fixedTitle: "Fixed days",
    fixedOffHint: "Decide what a weekday must be, e.g. Friday = pizza.",
    fixedPlaceholder: "The chef decides",
    fixedSaved: "The fixed days are saved",
    weeklyTitle: "Every week",
    weeklyPlaceholder: "E.g. chicken, fish, soup",
    weeklyHint: "At least this many on each new menu. The chef picks the rest.",
    weeklySaved: "Applies from the next menu",
    whyTitle: "Why this dish?",
    usesMachine: "Made in: {items}",
    remaTitle: "The REMA app",
    remaSend: "Send to the REMA app",
    remaWho: "Who gets the list?",
    remaAll: "Whole list",
    remaOnly: "REMA items only",
    remaSending: "Sending to the REMA app …",
    remaSent: "{account}: {n} sent to «{list}», {same} already there",
    chefName: "Chef's name",
    chefSaved: "The chef has a new name",
    cookOpen: "Cooking mode",
    cookNext: "Next step",
    cookPrev: "Previous",
    cookDone: "Done. Enjoy!",
    cookStep: "Step {n} of {total}",
    cookStart: "Start {n} min",
    cookOwn: "Minutes",
    cookAwake: "The screen stays on while you cook",
    cookSleep: "The screen may turn off here. Keeping it on needs https and a recent app",
    cookMark: "Mark as cooked",
    timers: "Timers",
    timerRing: "Ringing now",
    timerStop: "Stop the timer",
    timerStarted: "The timer is running",
    voteTitle: "The family votes",
    voteMe: "I am",
    voteFor: "Vote for {dish}",
    voteAgainst: "Vote against {dish}",
    voteWin: "{dish} is ahead",
    voteUse: "Use the winner",
    voteClosed: "The menu is approved, so the votes are locked",
    voteAsk: "Ask them to vote",
    barAsk: "What goes with it?",
    barLooking: "Checking the bar…",
    barFits: "From your own bar:",
    barNone: "No bottle in the bar goes with this dish.",
    barDrinks: "Drinks you can make now: {drinks}",
    barWhole: "Whole bottle",
    barRest: "The rest ({cl} cl)",
    barGlass: "1 glass ({cl} cl)",
    barGlasses: "2 glasses ({cl} cl)",
    barHint: "Taken out of stock in BarMate when you choose.",
    barChosen: "{name} ({cl} cl) is chosen for {dish}",
    barUsed: "Chosen and taken out of stock in BarMate",
    barBack: "Back in the bar",
    voteAsked: "The message is sent",
    stockTitle: "Do you still have it?",
    stockYes: "Yes",
    stockGone: "Used",
    stockLater: "In a week",
    stockAll: "Yes to all",
    stockMore: "… and {n} more",
    checkWhen: "Ask whether it is still there on",
    checkAuto: "(chosen automatically)",
    checkOn: "check",
    checkReset: "Automatic",
    checkSaved: "The date is saved",
    firstTitle: "Getting started",
    firstCard: "The card is on your dashboard",
    firstAi: "Set up an AI",
    firstAiText: "It comes up with the dishes. Settings → Devices & services → Add integration, and pick for example Ollama or Google Gemini. Then add an AI task to it.",
    firstPantry: "Write what you have at home",
    firstPantryText: "Then it is used first, and you do not buy it again. Can be skipped.",
    firstPantryGo: "Go to Pantry",
    firstMenu: "Make the first menu",
    firstMenuText: "It can take some minutes. You can close the app meanwhile.",
    votePick: "Choose name",
    voteToday: "On the menu",
    sayPlaceholder: "Write to the chef, e.g.: we are eating out on Friday",
    sayGo: "Send",
    sayTitle: "Tell the chef",
    sayHint: "Write or say several things at once, e.g.: Put milk and coffee on the list, we have used the butter, and we are eating out on Friday.",
    scan: "Scan barcode",
    scanTitle: "Scan an item",
    scanHint: "Hold the barcode in front of the camera",
    scanType: "Type the numbers",
    scanFind: "Find the item",
    scanUnknown: "The item is not known. Type the name, and it is remembered for next time.",
    scanKnown: "Check the name and amount before it goes in the pantry.",
    scanName: "Name",
    scanAmount: "Amount, e.g. 400 g",
    scanSave: "Add to pantry",
    scanSaved: "Added to the pantry",
    scanAgain: "Scan the next",
    scanNoCamera: "The camera cannot be used here. Open the Home Assistant app, or type the numbers.",
    scanFrozen: "In the freezer",
    bargains: "Unusually cheap right now",
    bargainOff: "{percent}% below the regular price",
    bargainTo: "until",
    reportTitle: "The week in food",
    reportSpent: "Spent",
    reportSaved: "Saved on offers",
    reportMeals: "Dinners cooked",
    reportRescued: "Rescued food",
    reportItems: "Rescued from the bin: {items}",
    reportBefore: "The week before: {amount}",
    wallTonight: "Tonight",
    wallStart: "Start cooking in",
    wallNow: "It is time to start cooking",
    wallEat: "Dinner at {time}",
    wallTomorrow: "Tomorrow",
    wallNone: "No dish tonight",
    wallDone: "Cooked. Enjoy!",
  },
};

// Todelte farver til toppen af kortet: (hovedfarve, accent). "classic" er den gamle grønne.
const THEMES = {
  forest: { a: "#1fae6a", b: "#ff8a1f", da: "Skov og ild", en: "Forest and fire" },
  sea: { a: "#0284c7", b: "#1e3a8a", da: "Hav", en: "Sea" },
  berry: { a: "#db2777", b: "#7c3aed", da: "Bær", en: "Berry" },
  nordic: { a: "#334155", b: "#b98a2f", da: "Nordisk", en: "Nordic" },
  citrus: { a: "#16a34a", b: "#d97706", da: "Citrus", en: "Citrus" },
  classic: { a: "#1fae6a", b: "#0c6e53", da: "Klassisk grøn", en: "Classic green", mono: true },
};
const THEME_KEY = "menumate-theme";
// Udseendet, der er fælles for alle Mate-apps. Kan filen ikke hentes, virker kortet som før.
let LOOK = null;
const lookReady = import(`/menumate_static/look.js?v=${CARD_VERSION}`).then((m) => (LOOK = m), () => null);
// Kan en af de andre filer ikke hentes, mangler kun det, den bruges til.
let PLANNER = null;
let HUB = null; // ✨-menuen, fælles for alle Mate-apps
// Sletninger, der svarer med en nøgle til at fortryde
const UNDO = new Set(["remove_freezer_meal", "remove_guest", "throw_out", "remove_week", "remove_receipt", "remove_favorite_item", "remove_pantry_item", "remove_kitchen_item", "remove_staple", "remove_avoid_item", "remove_preferred_product", "remove_recipe"]);
let QR = null;
let OFF = null; // indkøbslisten uden forbindelse
let OUT = null;
const part = (file) => import(`/menumate_static/${file}?v=${CARD_VERSION}`).catch(() => null);
const partsReady = Promise.all([part("hub.js"), part("qr.js"), part("offline.js"), part("planner.js")]).then(([hub, qr, off, planner]) => {
  PLANNER = planner;
  HUB = hub;
  QR = qr;
  OFF = off;
  if (off) OUT = new off.Outbox(window.localStorage);
}).catch(() => null);
const LOOK_CSS = `
:host([data-look]) { --mm-radius: 14px; }
:host([data-look=soft]) { --mm-radius: 24px; }
:host([data-look=soft]) ha-card { border-radius: 28px; border-color: transparent; box-shadow: 0 1px 2px #0000000f, 0 14px 34px -18px #00000059; }
:host([data-look=soft]) :is(.btn, .tabs, .tabs button) { border-radius: 999px; }
:host([data-look=soft]) :is(.day, .stat, .palette button.auto) { border-radius: 22px; }
:host([data-look=clean]) .hero { background: none; color: var(--primary-text-color); border-bottom: 3px solid var(--mm-a); }
:host([data-look=clean]) .hero::after { display: none; }
:host([data-look=clean]) .top :is(h2, h2 .t2) { color: inherit; }
:host([data-look=clean]) .hero :is(.stat, .paint, .ver:not(.old), .palette button.auto) { background: var(--mm-soft); color: inherit; }
:host([data-look=clean]) .hero .palette button.auto.on { background: var(--mm-a); color: var(--mm-on-a, #fff); }
:host([data-look=clean]) .make:not(.arm) { background: var(--mm-a); color: var(--mm-on-a, #fff); box-shadow: none; }
:host([data-look=clean]) .progress { background: var(--mm-line); }
:host([data-look=clean]) .progress i { background: var(--mm-a); }
:host([data-look=clean]) :is(.btn, .tabs, .tabs button, .day, .stat, .make) { border-radius: 6px; }
:host([data-look=glass]) ha-card { --mm-soft: color-mix(in srgb, var(--primary-text-color) 9%, transparent); background: radial-gradient(90% 420px at 100% 0, color-mix(in srgb, var(--mm-a) 42%, transparent), transparent), radial-gradient(90% 60% at 0 100%, color-mix(in srgb, var(--mm-b) 24%, transparent), transparent), var(--ha-card-background, var(--card-background-color, #fff)); }
:host([data-look=glass]) .day { background: color-mix(in srgb, var(--card-background-color, #fff) 55%, transparent); }
:host([data-look=bold]) ha-card { --mm-soft: color-mix(in srgb, var(--mm-a) 17%, transparent); --mm-line: color-mix(in srgb, var(--mm-a) 36%, transparent); background: color-mix(in srgb, var(--mm-a) 9%, var(--ha-card-background, var(--card-background-color, #fff))); }
:host([data-look=bold]) .tabs button.on { background: var(--mm-a); color: var(--mm-on-a, #fff); }
`;
const HEX_RE = /^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i;
const COLOR_RE = /^(#[0-9a-f]{3,8}|rgb\(|hsl\(|var\(--)/i;

const STORE_COLORS = ["#1fae6a", "#ff8a1f", "#3b82f6", "#a855f7", "#ef4444", "#14b8a6", "#eab308"];

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const LOGO = `<svg viewBox="0 0 512 512" width="44" height="44" aria-hidden="true">
  <defs>
    <linearGradient id="mmbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2fbf71"/><stop offset="1" stop-color="#0f8f6a"/></linearGradient>
    <linearGradient id="mmtag" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffb52e"/><stop offset="1" stop-color="#ff7a1a"/></linearGradient>
  </defs>
  <rect width="512" height="512" rx="112" fill="url(#mmbg)"/>
  <circle cx="246" cy="262" r="150" fill="#fff"/><circle cx="246" cy="262" r="112" fill="#e9f7ef"/>
  <g fill="#0f6e52"><rect x="150" y="196" width="14" height="70" rx="7"/><rect x="176" y="196" width="14" height="70" rx="7"/><rect x="202" y="196" width="14" height="70" rx="7"/>
  <path d="M150 258h66v14a33 33 0 0 1-22 31v36a11 11 0 0 1-22 0v-36a33 33 0 0 1-22-31z"/>
  <path d="M290 192c34 6 52 40 52 96v52a11 11 0 0 1-22 0v-52h-30z"/></g>
  <g transform="rotate(14 380 140)"><path d="M316 92h96a22 22 0 0 1 22 22v52a22 22 0 0 1-22 22h-96l-34-48z" fill="url(#mmtag)"/>
  <circle cx="306" cy="140" r="9" fill="#fff"/><text x="372" y="156" font-family="Arial, sans-serif" font-weight="800" font-size="52" fill="#fff" text-anchor="middle">%</text></g>
</svg>`;

const STYLE = `
:host { display: block; }
ha-card { overflow: hidden; color: var(--primary-text-color); --mm-a: #1fae6a; --mm-b: #ff8a1f;
  --mm-green: var(--mm-a); --mm-green-dark: color-mix(in srgb, var(--mm-a) 62%, #000); --mm-orange: var(--mm-b);
  --mm-soft: color-mix(in srgb, var(--primary-text-color) 6%, transparent); --mm-line: color-mix(in srgb, var(--primary-text-color) 12%, transparent);
  --mm-green-text: color-mix(in srgb, var(--mm-green) 55%, var(--primary-text-color)); --mm-orange-text: color-mix(in srgb, var(--mm-orange) 55%, var(--primary-text-color)); --mm-blue-text: color-mix(in srgb, #3b82f6 55%, var(--primary-text-color)); }
* { box-sizing: border-box; }
button { font: inherit; color: inherit; cursor: pointer; border: 0; background: none; }
.hero { background: linear-gradient(118deg, var(--mm-a) 0%, color-mix(in srgb, var(--mm-a) 80%, #000) 57%, color-mix(in srgb, var(--mm-b) 88%, #000) 57.2%, var(--mm-b) 100%); color: var(--mm-on, #fff); padding: 16px 16px 14px; position: relative; overflow: hidden; }
.hero.mono { background: linear-gradient(135deg, var(--mm-a) 0%, color-mix(in srgb, var(--mm-a) 70%, #000) 100%); }
.palette { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; position: relative; z-index: 1; align-items: center; font-size: .78rem; }
.palette button { width: 34px; height: 34px; border-radius: 50%; border: 2px solid rgba(255,255,255,.6); box-shadow: 0 1px 4px rgba(0,0,0,.25); }
.palette.custom { gap: 10px; }
.palette .pick { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
.palette .pick input { width: 34px; height: 34px; padding: 0; border: 2px solid rgba(255,255,255,.7); border-radius: 50%; background: none; cursor: pointer; overflow: hidden; }
.palette .pick input::-webkit-color-swatch-wrapper { padding: 0; }
.palette .pick input::-webkit-color-swatch { border: 0; border-radius: 50%; }
.palette .pick input::-moz-color-swatch { border: 0; border-radius: 50%; }
.palette button.auto { width: auto; height: 30px; padding: 0 12px; border-radius: 999px; background: rgba(255,255,255,.18); color: inherit; font-size: .78rem; font-weight: 650; box-shadow: none; }
.palette button.auto.on { background: rgba(255,255,255,.9); color: #1b1b1b; }
.palette small { opacity: .85; }
.palette button.on { border-color: #fff; outline: 2px solid rgba(255,255,255,.9); outline-offset: 2px; }
.top .paint { width: 34px; height: 34px; border-radius: 50%; color: inherit; display: inline-flex; align-items: center; justify-content: center; background: rgba(255,255,255,.14); }
.hero::after { content: ""; position: absolute; right: -30px; top: -40px; width: 160px; height: 160px; border-radius: 50%; background: rgba(255,255,255,.08); }
.top { display: flex; align-items: center; gap: 12px; position: relative; z-index: 1; }
.top .name { flex: 1; min-width: 0; }
.top h2 .t2 { color: var(--mm-title-2, inherit); }
.top h2 { color: var(--mm-title, inherit); margin: 0; font-size: 1.25rem; font-weight: 700; letter-spacing: .2px; }
.top h2 { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 7px; }
.ver { display: inline-flex; align-items: center; gap: 5px; padding: 2px 8px; white-space: nowrap; border-radius: 999px; font-size: .66rem; font-weight: 700; letter-spacing: .4px; font-variant-numeric: tabular-nums; color: var(--mm-on, inherit); background: linear-gradient(120deg, rgba(255,255,255,.34), rgba(255,255,255,.12)); box-shadow: inset 0 0 0 1px rgba(255,255,255,.35); }
.ver i { width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: verpulse 2.8s ease-in-out infinite; }
.ver.old { border: 0; cursor: pointer; font-family: inherit; color: #3b2300; background: #ffd27a; }
@container (max-width: 480px) {
  .top { gap: 7px; }
  .top > svg { width: 36px; height: 36px; flex: none; }
  .top .paint { width: 30px; height: 30px; }
  .top .make { padding-left: 10px; padding-right: 12px; font-size: .84rem; }
  .top h2 { font-size: 1.15rem; gap: 2px 5px; }
  .ver { font-size: .56rem; padding: 2px 6px; letter-spacing: 0; }
  .ver:not(.old) i { display: none; }
}
@keyframes verpulse { 50% { opacity: .35; transform: scale(.7); } }
@media (prefers-reduced-motion: reduce) { .ver i { animation: none; } }
.top .sub { opacity: .88; font-size: .85rem; margin-top: 2px; }
.make { background: #fff; color: var(--mm-green-dark); font-weight: 700; padding: 9px 14px; border-radius: 999px; display: inline-flex; gap: 6px; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,.18); white-space: nowrap; }
.make.arm { background: var(--mm-orange); color: var(--mm-on-b, #fff); }
.make[disabled] { opacity: .65; cursor: default; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 14px; position: relative; z-index: 1; }
.stat { background: rgba(255,255,255,.15); border-radius: 12px; padding: 8px 10px; backdrop-filter: blur(2px); }
.stat b { display: block; font-size: 1.15rem; line-height: 1.2; }
.stat span { font-size: .72rem; opacity: .9; text-transform: uppercase; letter-spacing: .5px; }
.progress { height: 4px; background: rgba(255,255,255,.3); border-radius: 4px; overflow: hidden; margin-top: 12px; position: relative; z-index: 1; }
.progress i { display: block; height: 100%; width: 40%; background: #fff; border-radius: 4px; animation: slide 1.4s ease-in-out infinite; }
@keyframes slide { 0% { margin-left: -40%; } 100% { margin-left: 100%; } }
.storebox select { font: inherit; font-size: .84rem; padding: 6px 10px; border-radius: 10px; border: 1px solid var(--mm-line); background: transparent; color: inherit; }
.storebox .line > span:first-child { flex: 1 0 100%; font-size: .86rem; }
.storebox { margin-top: 14px; padding-top: 6px; border-top: 1px solid var(--mm-line); }
.storebox .line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 8px 0; }
.progress.known { height: 8px; }
.progress.known i { animation: none; transform: none; margin: 0; left: 0; transition: width 1s linear; }
.progress-text { font-size: .8rem; margin-top: 6px; opacity: .95; position: relative; z-index: 1; }
.body { padding: 12px 12px 14px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 12px; }
.chip { font-size: .74rem; padding: 3px 9px; border-radius: 999px; background: var(--mm-soft); color: var(--secondary-text-color); border: 1px solid var(--mm-line); }
.chip.green { background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); border-color: color-mix(in srgb, var(--mm-green) 35%, transparent); }
.chip.orange { background: color-mix(in srgb, var(--mm-orange) 16%, transparent); color: var(--mm-orange-text); border-color: color-mix(in srgb, var(--mm-orange) 40%, transparent); }
.chili { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin: 0 2px 10px; font-size: .8rem; color: var(--secondary-text-color); }
.chili button { padding: 4px 10px; border-radius: 999px; border: 1px solid var(--mm-line); font-size: .8rem; color: var(--primary-text-color); }
.chili button.on { background: var(--mm-orange); border-color: var(--mm-orange); color: var(--mm-on-b, #fff); font-weight: 650; }
.tabs { display: flex; gap: 6px; margin-bottom: 12px; padding: 4px; border-radius: 14px; background: var(--mm-soft); }
.tabs button { flex: 1; padding: 8px 6px; border-radius: 10px; font-weight: 650; font-size: .88rem; color: var(--secondary-text-color); display: inline-flex; gap: 6px; justify-content: center; align-items: center; }
.tabs button.on { background: var(--card-background-color, #fff); color: var(--primary-text-color); box-shadow: 0 1px 3px rgba(0,0,0,.12); }
.tabs button { min-width: 0; }
.tabs.many { gap: 2px; }
.tabs.many button { flex-direction: column; gap: 2px; font-size: .72rem; padding: 7px 2px; position: relative; }
.tabs.many button:has(.count) { padding-top: 15px; }
.tabs.many .count { position: absolute; top: 1px; right: 4px; min-width: 16px; padding: 0 4px; font-size: .64rem; line-height: 16px; }
.prow .editing { flex: 1; min-width: 0; display: grid; gap: 6px; font-size: .92rem; }
.prow .editing > span { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.prow .editing input.edit { flex: 1 1 70px; max-width: 120px; font-size: 1rem; }
.prow .editing select { font: inherit; padding: 7px 8px; border-radius: 10px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: inherit; }
.prow .editing button { width: auto; height: auto; border-radius: 999px; font-size: .88rem; padding: 8px 14px; }
.prow .editing button.ok { background: var(--mm-green); color: var(--mm-on-a, #fff); }
.studio {container-type:inline-size;--ink:#fff8eb;--muted:#e0d6c6;--gold:#ffca78;--goldink:#342211;--paper:#151515;--panel:#24211f;--border:#ffffff32;background:var(--paper);color:var(--ink);border-radius:20px;padding:clamp(10px,2vw,22px);overflow-wrap:anywhere;--primary-text-color:var(--ink);--secondary-text-color:var(--muted);--mm-line:var(--border);--mm-green:var(--gold);--mm-on-a:var(--goldink);--card-background-color:var(--panel)}
.web14{padding:.75rem;border:1px solid var(--border,#8886);border-radius:14px;margin:.5rem 0}
.web14 label,.web12 fieldset label{display:flex;gap:.45rem;align-items:center;min-height:44px}
.web12 fieldset{border:1px solid var(--border,#8886);border-radius:12px;min-width:0}
.web12 fieldset label{display:inline-flex;margin-right:1rem}
.web12 fieldset input,.web14 input{width:20px;flex-shrink:0}
.web14 small{display:block}
.studio.ocean {--ink:#f4faff;--muted:#bad4eb;--gold:#95ddff;--goldink:#082036;--paper:#0e2238;--panel:#19344f}
.studio.berry {--ink:#411c36;--muted:#71435f;--gold:#922557;--goldink:white;--paper:#fff1f6;--panel:white;--border:#81285944}
.studio.light {--ink:#30251d;--muted:#635445;--gold:#994128;--goldink:#fff;--paper:#fffaf0;--panel:#fff;--border:#49332338}
.studio.green {--ink:#f2fff9;--muted:#c0dace;--gold:#a9e3be;--goldink:#102c23;--paper:#102821;--panel:#1b3a31}
.studio *{box-sizing:border-box;min-width:0}
.studio .tools12,.themes12,.studio .tabs12{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.themes12{margin:.65rem 0}
.themes12 button,.studio button,.studio a{min-height:44px;font:inherit;color:inherit}
.themes12 button,.studio .tools12 button,.studio .tabs12 button,.studio .web12 button{border:1px solid var(--border,#8887);border-radius:24px;padding:8px 13px;background:transparent;cursor:pointer;font-size:.88rem}
.themes12 button[aria-pressed=true],.studio button[aria-pressed=true],.studio .tools12 .primary,.studio .tabs12 .active{background:var(--gold,var(--primary-color));color:var(--goldink,var(--text-primary-color));font-weight:700}
.studio input:not([type=checkbox]),.studio select,.studio textarea{background:var(--panel);color:var(--ink);border:1px solid var(--border);border-radius:13px;font:inherit;min-height:44px;padding:10px;width:100%}
.studio input::placeholder{color:var(--muted)}
.spread12{display:grid;grid-template-columns:1fr;gap:12px;margin:12px 0}
.feature12{position:relative;isolation:isolate;overflow:hidden;border-radius:20px;background:linear-gradient(135deg,#503927,#192c29);color:#fff7e8;display:flex;flex-direction:column;justify-content:flex-end;align-items:start;gap:14px;padding:clamp(16px,4cqw,38px);min-height:320px}
.feature12 img,.feature12::after{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2}
.feature12::after{content:"";z-index:-1;background:linear-gradient(90deg,#090908d9,transparent 95%),linear-gradient(0deg,#0b0a09c9,transparent)}
.feature12 strong{font-size:clamp(1.7rem,5cqw,3rem);font-weight:850;line-height:1.04;letter-spacing:-.04em;font-style:italic;max-width:95%}
.feature12 small{font-weight:bold;letter-spacing:.14em;text-transform:uppercase;color:#ffd69a}
.studio .feature12 p{color:#fff8ee;max-width:43ch;font-size:1rem}
.feature12 .tools12 button{background:#151412b8;border-color:#fff7;color:#fff}
.side12{padding:14px;background:var(--panel);border-radius:20px;border:1px solid var(--border);max-height:34rem;overflow:auto}
.side12 label{display:flex;align-items:center;min-height:44px;gap:10px;border-bottom:1px solid var(--border)}
.side12 input[type=checkbox]{width:21px;height:21px;flex:none;accent-color:var(--gold)}
.side12 .tools12{margin:10px 0}
.side12 ol{padding-inline-start:1.3rem;line-height:1.55}
.side12 li{margin-block:.5rem}
.studio .recs{grid-template-columns:repeat(auto-fill,minmax(min(100%,165px),1fr));gap:10px}
.studio.compact .recs{grid-template-columns:repeat(auto-fill,minmax(min(100%,128px),1fr))}
.studio .rec{background:var(--panel);position:relative;display:grid;align-content:stretch;overflow:hidden}
.studio .rec.chosen{outline:2px solid var(--gold);outline-offset:-2px}
.studio .rec>button:first-child{display:grid;padding:0;gap:0;align-content:start;width:100%}
.studio .rec .thumb{width:100%;height:110px;border-radius:0;background:linear-gradient(135deg,#9b7049,#263930);font-size:2rem}
.studio.compact .rec .thumb{height:78px}
.studio .rec .rt{padding:10px}
.studio .rec .star{position:absolute;top:6px;right:6px;border-radius:50%;background:#151515d9;color:white}
.studio .rec .star.on{color:#ffcb78}
.studio .rec[hidden]{display:none}
.studio .bookfoot .link,.studio .bookhead h3,.studio .filters button:not(.on){color:var(--ink)}
.web12{padding:.75rem 0}
.web12 summary{min-height:44px;cursor:pointer;line-height:1.5;padding:.5rem 0;font-weight:650}
.web12 .result12{display:flex;gap:12px;align-items:center;justify-content:space-between;border-top:1px solid #8885;padding:.5rem 0;flex-wrap:wrap}
.web12 a{color:inherit;text-decoration:underline}
@container (min-width:710px){.spread12{grid-template-columns:minmax(0,1.55fr) minmax(290px,1fr)}.feature12{min-height:405px}}
.book h3 { margin: 0; font-size: 1.05rem; }
.book h4 { margin: 14px 0 6px; font-size: .92rem; }
.book p { margin: 4px 0 8px; font-size: .84rem; color: var(--secondary-text-color); line-height: 1.4; }
.bookhead .link { display: inline-flex; align-items: center; gap: 4px; }
.bookhead { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; }
.book input:not([type=checkbox]):not([type=file]), .book textarea, .book select { width: 100%; box-sizing: border-box; font: inherit; font-size: 1rem; padding: 9px 12px; border-radius: 12px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); }
.book .field input:not([type=checkbox]):not([type=file]), .book .field textarea, .book .field select { font-weight: 400; }
.book textarea { resize: vertical; line-height: 1.45; }
.book .filters { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
.book .filters button { padding: 7px 12px; border-radius: 999px; border: 1px solid var(--mm-line); font-size: .82rem; color: var(--primary-text-color); }
.book .filters button.on { background: var(--mm-green); border-color: var(--mm-green); color: var(--mm-on-a, #fff); font-weight: 650; }
.recs { display: grid; gap: 8px; }
.rec { display: flex; align-items: center; gap: 10px; border: 1px solid var(--mm-line); border-radius: 14px; background: var(--card-background-color, #fff); overflow: hidden; }
.rec[hidden] { display: none; }
.rec.binned { flex-wrap: wrap; padding: 8px; } .rec .binrow { flex: 1 1 100%; min-width: 0; display: flex; align-items: center; gap: 10px; }
.rec > button:first-child { flex: 1; min-width: 0; display: flex; align-items: center; gap: 10px; text-align: left; padding: 8px; color: inherit; }
.rec .thumb { position: relative; flex: 0 0 52px; width: 52px; height: 52px; border-radius: 10px; background: var(--mm-soft); display: grid; place-items: center; font-size: 1.5rem; overflow: hidden; }
.rec .thumb img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.rec .rt { min-width: 0; } .rec .rt b { display: block; font-size: .95rem; overflow-wrap: anywhere; }
.rec .rt small { display: block; font-size: .78rem; color: var(--secondary-text-color); margin-top: 2px; }
.star { flex: 0 0 44px; height: 44px; font-size: 1.3rem; color: var(--secondary-text-color); } .star.on { color: #e6a100; }
.book .field { display: grid; gap: 4px; margin-bottom: 10px; font-size: .84rem; font-weight: 600; }
.book .field small { font-weight: 400; color: var(--secondary-text-color); }
.book .field.need input, .book .field.need textarea { border: 2px solid var(--mm-orange); }
.book .field em { font-style: normal; color: var(--mm-orange); font-size: .78rem; }
.book .two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.panel { border: 1px solid var(--mm-line); border-radius: 14px; padding: 12px; margin: 10px 0; background: var(--mm-soft); }
.panel .acts { margin-top: 8px; }
.book ul, .xday ul { margin: 0; padding-left: 18px; font-size: .92rem; line-height: 1.55; } .book ol, .xday ol { margin: 0; padding-left: 22px; font-size: .92rem; line-height: 1.5; } .book ol li, .xday ol li { margin-bottom: 6px; }
.book li.part, .xday li.part { list-style: none; margin: 8px 0 2px -18px; font-weight: 650; }
.formpic { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 10px; } .formpic img { flex: 0 0 96px; width: 96px; height: 96px; object-fit: cover; border-radius: 12px; background: var(--mm-soft); } .formpic .acts { flex: 1 1 180px; margin: 0; } .formpic small { flex: 1 1 100%; color: var(--secondary-text-color); }
.taborder { display: grid; gap: 6px; margin-top: 10px; padding: 10px; border-radius: 12px; background: var(--card-background-color, #fff); color: var(--primary-text-color); font-size: .88rem; } .taborder p { margin: 0; font-size: .8rem; color: var(--secondary-text-color); }
.taborder .row { display: flex; align-items: center; gap: 8px; } .taborder .row > span { flex: 1; min-width: 0; display: flex; align-items: center; gap: 8px; }
.taborder .row button { width: 44px; height: 40px; border: 1px solid var(--mm-line); border-radius: 10px; background: var(--mm-soft); color: inherit; font-size: 1.1rem; cursor: pointer; } .taborder .row button:disabled { opacity: .35; cursor: default; }
.taborder .reset { justify-self: start; border: 0; background: none; color: inherit; text-decoration: underline; font: inherit; padding: 8px 0; cursor: pointer; }
.hero-pic { width: 100%; max-height: 220px; object-fit: cover; border-radius: 14px; margin-bottom: 8px; }
.mixrow { display: flex; align-items: flex-start; gap: 10px; padding: 6px 2px; font-size: .9rem; line-height: 1.35; cursor: pointer; } .mixrow input { flex: 0 0 20px; width: 20px; height: 20px; margin: 0; accent-color: var(--mm-green); } .mixrow.part { font-weight: 650; }
.xday { border-left: 4px solid var(--mm-orange); }
.xday > button { width: 100%; display: flex; align-items: center; gap: 10px; text-align: left; padding: 12px 14px; color: inherit; } .xday > button .xi { font-size: 1.4rem; } .xday > button b { display: block; overflow-wrap: anywhere; } .xday > button small { color: var(--secondary-text-color); font-size: .8rem; }
.xday.done { opacity: .7; }
.xwarn { margin: 0 14px 10px; }
.book .bookfoot { margin-top: 14px; }
.book .bookfoot .link { display: inline-flex; align-items: center; gap: 4px; padding: 8px 6px; cursor: pointer; font-size: .86rem; }
.havebox { margin: 0 14px 12px; padding: 10px 12px; border-radius: 12px; background: color-mix(in srgb, var(--mm-orange) 12%, transparent); border: 1px solid color-mix(in srgb, var(--mm-orange) 40%, transparent); font-size: .86rem; } .havebox.ok { background: var(--mm-soft); border-color: var(--mm-line); } .havebox p { margin: 2px 0 6px; font-size: .8rem; color: var(--secondary-text-color); }
.haverow { display: flex; align-items: center; gap: 6px; padding: 6px 0; border-top: 1px solid var(--mm-line); } .haverow > span { flex: 1; min-width: 0; overflow-wrap: anywhere; } .haverow small { display: block; color: var(--secondary-text-color); font-size: .74rem; } .haverow .btn { padding: 8px 11px; font-size: .8rem; }
ha-card { container-type: inline-size; }
@container (max-width: 440px) {
  .tabs { gap: 3px; }
  .tabs button { padding: 8px 3px; font-size: .8rem; gap: 4px; }
  .tabs .icon { display: none; }
  .top .paint { width: 28px; height: 28px; }
  .stat span { font-size: .64rem; letter-spacing: .2px; }
}
.tabs .count { min-width: 20px; padding: 0 6px; border-radius: 999px; background: var(--mm-line); font-size: .75rem; line-height: 20px; }
.stat.click { cursor: pointer; }
.nutri { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin: 4px 0 2px; }
.nutri div { background: var(--mm-soft); border-radius: 12px; padding: 7px 6px; text-align: center; }
.nutri b { display: block; font-size: 1rem; }
.nutri span { font-size: .72rem; color: var(--secondary-text-color); }
.nutri-sub { font-size: .76rem; color: var(--secondary-text-color); margin: 4px 2px 0; }
.temps { margin: 4px 0 0; padding: 8px 12px; border-radius: 12px; background: color-mix(in srgb, #e53935 9%, transparent); border: 1px solid color-mix(in srgb, #e53935 25%, transparent); font-size: .86rem; list-style: none; }
.temps li { padding: 2px 0; }
.temps small { display: block; color: var(--secondary-text-color); font-size: .74rem; margin-top: 3px; }
.plist { display: flex; flex-direction: column; gap: 6px; }
.prow { display: flex; align-items: center; gap: 10px; padding: 8px 6px 8px 12px; border-radius: 12px; background: var(--mm-soft); border: 1px solid var(--mm-line); }
.prow .pn { flex: 1; min-width: 0; font-size: .92rem; }
.prow .pn small { display: block; font-size: .74rem; color: var(--secondary-text-color); }
.prow .pn small.soon { color: #c62828; font-weight: 650; }
.prow button { width: 30px; height: 30px; border-radius: 50%; border: 0; background: transparent; color: var(--secondary-text-color); font-size: 1.15rem; cursor: pointer; }
.prow button:hover { background: var(--mm-line); }
.li .ptxt { display: block; font-size: .72rem; color: var(--secondary-text-color); }
.note, .error { border-radius: 12px; padding: 9px 12px; font-size: .84rem; margin-bottom: 10px; line-height: 1.35; }
.note { background: color-mix(in srgb, var(--mm-green) 10%, transparent); border: 1px solid color-mix(in srgb, var(--mm-green) 28%, transparent); }
.error { background: color-mix(in srgb, #e53935 12%, transparent); border: 1px solid color-mix(in srgb, #e53935 35%, transparent); }
.empty { text-align: center; padding: 26px 14px; color: var(--secondary-text-color); }
.tools { display: flex; justify-content: space-between; align-items: center; margin: 0 2px 8px; font-size: .8rem; color: var(--secondary-text-color); }
.link { color: var(--mm-green-text); font-weight: 600; padding: 4px 6px; border-radius: 8px; }
.link:hover { background: var(--mm-soft); }
.day { border: 1px solid var(--mm-line); border-radius: 16px; margin-bottom: 10px; background: var(--card-background-color, #fff); overflow: hidden; transition: box-shadow .15s; }
.day.today { border-color: var(--mm-green); box-shadow: 0 0 0 2px color-mix(in srgb, var(--mm-green) 22%, transparent); }
.day.picked { border-color: var(--mm-orange); box-shadow: 0 0 0 2px color-mix(in srgb, var(--mm-orange) 25%, transparent); }
.row { display: flex; gap: 12px; align-items: center; padding: 10px 12px; width: 100%; text-align: left; }
.date { flex: 0 0 52px; height: 56px; border-radius: 12px; background: var(--mm-soft); display: flex; flex-direction: column; align-items: center; justify-content: center; line-height: 1.1; }
.today .date { background: linear-gradient(160deg, var(--mm-a), color-mix(in srgb, var(--mm-a) 70%, #000)); color: var(--mm-on-a, #fff); }
.date b { font-size: .78rem; text-transform: uppercase; letter-spacing: .6px; }
.date span { font-size: 1.1rem; font-weight: 700; }
.main { flex: 1; min-width: 0; }
.dish { font-weight: 650; font-size: 1rem; line-height: 1.25; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 5px; align-items: center; font-size: .78rem; color: var(--secondary-text-color); }
.pill { display: inline-flex; gap: 3px; align-items: center; padding: 2px 8px; border-radius: 999px; background: var(--mm-soft); }
.pill.price { background: color-mix(in srgb, var(--mm-orange) 16%, transparent); color: var(--mm-orange-text); font-weight: 650; }
.pill.deal { background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); font-weight: 650; }
.pill.today { background: var(--mm-green); color: var(--mm-on-a, #fff); font-weight: 650; }
.pill.verdict { background: color-mix(in srgb, #3b82f6 14%, transparent); color: var(--mm-blue-text); }
.check { width: 24px; height: 24px; border-radius: 50%; border: 2px solid var(--mm-line); flex: 0 0 auto; display: grid; place-items: center; color: #fff; }
.picked .check { background: var(--mm-orange); border-color: var(--mm-orange); }
.day { position: relative; }
.day.has-grip .row { padding-left: 34px; }
.grip { position: absolute; left: 0; top: 0; width: 32px; height: 76px; display: grid; place-items: center; color: var(--secondary-text-color); cursor: grab; touch-action: none; z-index: 1; border-radius: 16px 0 0 0; }
.grip:hover, .grip:focus-visible { color: var(--mm-green-text); background: var(--mm-soft); outline: none; }
.day.lifted { z-index: 5; box-shadow: 0 10px 26px rgba(0,0,0,.22); opacity: .95; cursor: grabbing; transition: none; }
.day.over { border-color: var(--mm-green); box-shadow: 0 0 0 3px color-mix(in srgb, var(--mm-green) 35%, transparent); }
.day.moving { border-color: var(--mm-orange); box-shadow: 0 0 0 3px color-mix(in srgb, var(--mm-orange) 30%, transparent); }
.day.target { border-color: var(--mm-green); border-style: dashed; }
.day.dim { opacity: .45; }
.pill.movehere { background: var(--mm-green); color: var(--mm-on-a, #fff); font-weight: 650; flex: 0 0 auto; }
.movebar { display: flex; gap: 8px; align-items: center; padding: 8px 12px; margin-bottom: 10px; border-radius: 12px; background: color-mix(in srgb, var(--mm-orange) 14%, transparent); color: var(--mm-orange-text); font-weight: 600; font-size: .9rem; }
.movebar span { flex: 1; }
.startbox { display: grid; gap: 8px; padding: 12px; margin-bottom: 12px; border-radius: 14px; background: var(--mm-soft); }
.starthead { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.startopt { display: grid; gap: 2px; text-align: left; padding: 10px 14px; min-height: 44px; border: 1px solid var(--divider-color, #ddd); border-radius: 12px; background: var(--card-background-color, #fff); color: inherit; font: inherit; cursor: pointer; }
.startopt.main { border: 2px solid var(--mm-a); }
.startopt span { font-size: .88rem; }
.startopt small { font-size: .8rem; opacity: .75; }
.startopt[disabled] { opacity: .5; cursor: default; }
.movebar.confirm { flex-wrap: wrap; margin: 0 10px 10px; background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); }
.chev { flex: 0 0 auto; color: var(--secondary-text-color); transition: transform .15s; }
.open .chev { transform: rotate(180deg); }
.detail { padding: 2px 14px 14px; border-top: 1px dashed var(--mm-line); }
.detail p { margin: 10px 0 6px; color: var(--secondary-text-color); font-size: .88rem; }
.detail h4 { margin: 12px 0 6px; font-size: .8rem; text-transform: uppercase; letter-spacing: .6px; color: var(--secondary-text-color); }
.ing { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 4px 12px; margin: 0; padding: 0; list-style: none; font-size: .88rem; }
.ing li { padding: 3px 0; border-bottom: 1px solid var(--mm-line); }
.ing li.deal { color: var(--mm-green-text); font-weight: 600; }
.ing li.deal::marker { color: var(--mm-green); }
.ing li small { display: block; font-weight: 500; font-size: .72rem; color: var(--secondary-text-color); }
.ing li.deal small { color: var(--mm-green-text); }
.ing li.pan { opacity: .75; }
.eat { margin: 10px 0 4px; padding: 10px 12px; border-radius: 12px; background: var(--mm-soft, rgba(127,127,127,.08)); }
.eat p { margin: 0 0 8px; font-size: .78rem; color: var(--secondary-text-color); }
.eat .step { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 4px 0; font-size: .9rem; }
.eat .step span.n { display: inline-flex; align-items: center; gap: 10px; }
.eat .step b { min-width: 1.4em; text-align: center; font-size: 1.05rem; }
.eat .round { width: 34px; height: 34px; border-radius: 50%; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font-size: 1.2rem; line-height: 1; cursor: pointer; }
.eat .round:disabled { opacity: .35; cursor: default; }
.dealkey { font-size: .74rem; color: var(--mm-green-text); margin: 0 0 4px; }
ol.steps { margin: 0; padding-left: 20px; font-size: .9rem; line-height: 1.45; }
ol.steps li { margin-bottom: 5px; }
ol.steps.tick { list-style: none; padding-left: 0; counter-reset: step; }
ol.steps.tick li { display: flex; gap: 10px; align-items: flex-start; padding: 8px 10px; border-radius: 10px; cursor: pointer; counter-increment: step; user-select: none; }
ol.steps.tick li:hover { background: var(--mm-soft); }
ol.steps.tick li .box { flex: 0 0 22px; height: 22px; border-radius: 7px; border: 2px solid var(--mm-line, #ccc); display: grid; place-items: center; color: var(--secondary-text-color, #777); font-size: .75rem; font-weight: 700; }
ol.steps.tick li .box:empty::before { content: counter(step); }
ol.steps.tick li.done .box { background: var(--mm-green); border-color: var(--mm-green); color: #fff; }
ol.steps.tick li.done > span:last-child { text-decoration: line-through; color: var(--secondary-text-color); }
.stepsdone { display: flex; gap: 8px; align-items: center; margin: -2px 0 6px; font-size: .8rem; color: var(--mm-green-text); font-weight: 600; }
.chili.season button.on { background: var(--mm-green); border-color: var(--mm-green); }
.timedays { display: grid; grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); gap: 6px; }
.timedays label { display: flex; flex-direction: column; gap: 2px; font-size: .72rem; }
.timedays label.own b { color: var(--mm-green-text); }
.timedays select { font-size: .78rem; }
.prefs .dayb.wide { width: auto; padding: 0 8px; }
.fav .favname { font: inherit; color: inherit; padding: 0; }
.fav.always { border-color: var(--mm-green); }
.acts { display: flex; flex-wrap: wrap; gap: 6px; }
.btn { display: inline-flex; gap: 5px; align-items: center; padding: 7px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--mm-soft); font-size: .84rem; font-weight: 600; }
.btn:hover { border-color: var(--mm-green); }
.btn.on { background: var(--mm-green); border-color: var(--mm-green); color: var(--mm-on-a, #fff); }
.btn.warn.on { background: #e53935; border-color: #e53935; }
.btn.primary { background: var(--mm-green); color: var(--mm-on-a, #fff); border-color: var(--mm-green); }
.btn.orange { background: var(--mm-orange); color: var(--mm-on-b, #fff); border-color: var(--mm-orange); }
.btn[disabled] { opacity: .55; cursor: default; }
.swap { display: flex; gap: 6px; margin-top: 12px; }
.swap input, .bar input { flex: 1; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.who { margin-top: 8px; font-size: .82rem; color: var(--secondary-text-color); }
.bar { position: sticky; bottom: 8px; display: flex; gap: 6px; padding: 8px; margin-top: 4px; border-radius: 18px; background: var(--card-background-color, #fff); border: 1px solid var(--mm-orange); box-shadow: 0 6px 18px rgba(0,0,0,.18); }
.weeknav { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 8px; margin: 4px 0 10px; text-align: center; }
.weeknav b { display: block; font-size: 1rem; }
.weeknav small { color: var(--secondary-text-color); font-size: .8rem; }
.weeknav .btn { padding: 7px 9px; }
.hist .keep { font-size: .8rem; color: var(--secondary-text-color); display: inline-flex; gap: 6px; align-items: center; }
.hist .keep select { padding: 4px 8px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .8rem; }
.hday .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }
.hday .name { font-weight: 650; }
.hday .pills { display: flex; flex-wrap: wrap; gap: 4px; }
.hday .pill.ok { background: color-mix(in srgb, var(--mm-a) 16%, transparent); color: var(--mm-green-text); }
.money { margin-top: 6px; display: flex; flex-direction: column; gap: 10px; }
.mbox { border: 1px solid var(--mm-line); border-radius: 16px; padding: 12px; }
.mbox h3 > span, .shop h3 > span, .pantry h3 > span, .store h4 > span { color: var(--mm-green-text); }
.mbox h3 { margin: 0 0 8px; font-size: .95rem; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.mbox h3 b { font-size: 1.3rem; }
.mbox p, .mbox .sub { margin: 4px 0; font-size: .82rem; color: var(--secondary-text-color); }
.gauge { height: 12px; border-radius: 8px; background: var(--mm-soft); overflow: hidden; display: flex; }
.gauge i { display: block; height: 100%; }
.gauge .spent { background: var(--mm-a); }
.gauge .plan { background: repeating-linear-gradient(45deg, color-mix(in srgb, var(--mm-b) 70%, transparent) 0 6px, color-mix(in srgb, var(--mm-b) 40%, transparent) 6px 12px); }
.gauge.over .spent { background: #e53935; }
.kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-top: 10px; }
.kpis div { background: var(--mm-soft); border-radius: 12px; padding: 8px; }
.kpis b { display: block; font-size: 1rem; }
.kpis span { font-size: .72rem; color: var(--secondary-text-color); }
.kpis .bad b { color: #c62828; }
.kpis .good b { color: var(--mm-green-text); }
.wk { display: grid; grid-template-columns: 1fr auto auto; gap: 4px 10px; font-size: .85rem; align-items: center; }
.wk small { color: var(--secondary-text-color); font-size: .74rem; }
.tag { font-size: .7rem; padding: 1px 7px; border-radius: 999px; background: var(--mm-soft); border: 1px solid var(--mm-line); color: var(--secondary-text-color); white-space: nowrap; }
.tag.real { background: color-mix(in srgb, var(--mm-a) 14%, transparent); border-color: color-mix(in srgb, var(--mm-a) 35%, transparent); color: var(--mm-green-text); }
.rlist { display: flex; flex-direction: column; gap: 4px; margin-top: 8px; }
.rrow { display: flex; align-items: center; gap: 8px; font-size: .85rem; padding: 6px 4px 6px 10px; border-radius: 10px; background: var(--mm-soft); }
.rrow span { flex: 1; min-width: 0; }
.rrow small { color: var(--secondary-text-color); }
.rrow button { width: 28px; height: 28px; border-radius: 50%; color: var(--secondary-text-color); }
.rrow button:hover { background: var(--mm-line); }
.form { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px; }
.form select.storesel { flex: 1 1 140px; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.sbars { display: flex; flex-direction: column; gap: 6px; }
.srow { display: grid; grid-template-columns: minmax(80px, 34%) 1fr auto; gap: 8px; align-items: center; font-size: .84rem; }
.srow span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.srow span::before { content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin-right: 6px; }
.seg { display: flex; gap: 4px; padding: 4px; margin: 8px 0; border-radius: 12px; background: var(--mm-soft); }
.seg button { flex: 1; padding: 7px 4px; border: 0; border-radius: 9px; background: none; color: inherit; font: inherit; font-size: .84rem; cursor: pointer; }
.seg button.on { background: var(--mm-a); color: var(--mm-on-a, #fff); font-weight: 700; }
.bsum { text-align: center; margin: 4px 0 12px; }
.bsum b { display: block; font-size: 1.6rem; line-height: 1.2; }
.bsum small { color: var(--secondary-text-color); font-size: .8rem; }
.catrow { width: 100%; border: 0; background: none; color: inherit; font: inherit; font-size: .84rem; text-align: left; padding: 6px 0; cursor: pointer; }
.catmore { display: grid; gap: 8px; padding: 6px 0 10px 10px; }
.catmore small { color: var(--secondary-text-color); }
.srow.catrow { grid-template-columns: minmax(80px, 46%) 1fr auto; }
.nodate { color: var(--error-color, #c62828); }
.datein { display: inline-flex; gap: 6px; align-items: center; }
.rrow button.link { width: auto; height: auto; border-radius: 0; color: inherit; }
.datein .btn { width: auto; height: auto; border-radius: 10px; }
.srow i { display: block; height: 8px; border-radius: 4px; }
.form input { flex: 1 1 120px; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.checks input { accent-color: var(--mm-a); width: 16px; height: 16px; }
.danger { border-color: color-mix(in srgb, #e53935 35%, transparent); }
.btn.red { background: #e53935; border-color: #e53935; color: #fff; }
.checks { display: flex; flex-direction: column; gap: 6px; margin: 8px 0; font-size: .86rem; }
.checks label { display: flex; gap: 8px; align-items: center; cursor: pointer; }
.ends { display: block; font-size: .72rem; color: var(--mm-orange-text); font-weight: 600; }
.ends.soon { color: #c62828; }
.price.guess { color: var(--secondary-text-color); font-style: italic; }
.stockbox { border-radius: 14px; padding: 11px 12px; margin-bottom: 10px; background: color-mix(in srgb, var(--mm-a) 9%, transparent); border: 1px solid color-mix(in srgb, var(--mm-a) 30%, transparent); }
.stockbox h3 { margin: 0 0 6px; }
.stockrow { display: flex; align-items: center; justify-content: space-between; gap: 6px 10px; flex-wrap: wrap; padding: 7px 0; border-top: 1px solid var(--mm-line); font-size: .9rem; }
.stockrow b { flex: 1 1 130px; min-width: 0; overflow-wrap: anywhere; }
.stockrow span { display: flex; gap: 6px; flex-wrap: wrap; }
.stockrow .btn { padding: 8px 12px; font-size: .82rem; }
.prow .editing input.chk { font: inherit; padding: 7px 8px; border-radius: 10px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: inherit; }
.saybox { margin: 0 2px 10px; }
.first { padding: 4px 2px 10px; }
.first ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.first li { display: flex; gap: 10px; }
.first li > i { flex: none; width: 24px; height: 24px; border-radius: 50%; border: 2px solid var(--mm-line); display: grid; place-items: center; font-style: normal; font-size: .8rem; box-sizing: border-box; }
.first li.ok > i { background: var(--mm-green); border-color: var(--mm-green); color: var(--mm-on-a, #fff); }
.first li p { margin: 2px 0 8px; font-size: .85rem; color: var(--secondary-text-color); }
.expiring { border-radius: 12px; padding: 9px 12px; margin-bottom: 10px; background: color-mix(in srgb, #e53935 9%, transparent); border: 1px solid color-mix(in srgb, #e53935 28%, transparent); font-size: .85rem; }
.expiring b { display: block; margin-bottom: 4px; }
.mealcost { font-size: .82rem; color: var(--secondary-text-color); margin: 6px 0 0; }
.shopbar { display: flex; justify-content: flex-end; gap: 6px; margin-top: 10px; flex-wrap: wrap; }
.shop { margin-top: 6px; border: 1px solid var(--mm-line); border-radius: 16px; padding: 12px; }
.shop h3 { margin: 0 0 8px; font-size: .95rem; display: flex; justify-content: space-between; align-items: baseline; }
.shop h3 b { font-size: 1.25rem; color: var(--mm-orange-text); }
.split { display: flex; height: 10px; border-radius: 6px; overflow: hidden; background: var(--mm-soft); }
.split i { display: block; height: 100%; }
.store { margin-top: 12px; border-top: 1px dashed var(--mm-line); padding-top: 10px; }
.store h4 { margin: 0 0 4px; font-size: .9rem; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.store h4 span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: var(--c); margin-right: 6px; }
.store h4 small { font-weight: 500; color: var(--secondary-text-color); }
.store .hint { font-size: .72rem; color: var(--secondary-text-color); margin-bottom: 4px; }
.li { display: flex; align-items: center; gap: 8px; padding: 6px 4px; border-radius: 8px; cursor: pointer; }
.li:hover { background: var(--mm-soft); }
.li .n { flex: 0 0 22px; height: 22px; border-radius: 50%; background: var(--mm-soft); font-size: .72rem; display: flex; align-items: center; justify-content: center; color: var(--secondary-text-color); }
.li .box { flex: 0 0 18px; height: 18px; border-radius: 5px; border: 2px solid var(--mm-line); display: flex; align-items: center; justify-content: center; font-size: .8rem; line-height: 1; }
.li.done .box { background: var(--mm-green); border-color: var(--mm-green); color: var(--mm-on-a, #fff); }
.li.done .txt { text-decoration: line-through; opacity: .55; }
.li .txt { flex: 1 1 auto; min-width: 0; }
.li .txt small { display: block; color: var(--secondary-text-color); font-size: .72rem; }
.li .price { font-size: .78rem; color: var(--mm-orange-text); white-space: nowrap; }
.li .price.paid, .li .price.pay { background: none; border: 0; padding: 2px 4px; font: inherit; font-size: .78rem; cursor: pointer; color: var(--mm-green-text); text-decoration: underline dotted; }
.li .price.pay { color: var(--secondary-text-color); }
.li .payin { display: flex; gap: 4px; align-items: center; }
.li .payin input { width: 70px; }
.warnbox { border-left: 3px solid var(--mm-orange-text); }
.pill.warn { color: var(--mm-orange-text); }
.line input[type="time"] { flex: 0 0 auto; width: 110px; min-width: 110px; }
.startat, .owntag { margin: 4px 0; font-size: .85rem; }
.recipeform { display: grid; gap: 6px; margin: 6px 0 10px; }
.recipeform textarea { font: inherit; padding: 8px; border-radius: 10px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); resize: vertical; }
.li .price.deal { color: var(--mm-green-text); font-weight: 650; }
.pantry { margin-top: 10px; border: 1px solid var(--mm-line); border-radius: 16px; padding: 12px; }
.pantry h3 { margin: 0 0 4px; font-size: .95rem; display: flex; justify-content: space-between; align-items: baseline; }
.pantry p { margin: 0 0 8px; font-size: .78rem; color: var(--secondary-text-color); }
.pantry .add { display: flex; gap: 6px; margin-bottom: 8px; }
.pantry .add input { flex: 1; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.pantry .items { display: flex; flex-wrap: wrap; gap: 6px; }
.pantry .it { display: inline-flex; align-items: center; gap: 6px; padding: 4px 4px 4px 10px; border-radius: 999px; background: var(--mm-soft); border: 1px solid var(--mm-line); font-size: .84rem; }
.checks2 { display: grid; gap: 8px; margin: 8px 0; }
.ck { padding: 8px 10px; border-radius: 12px; background: var(--mm-soft); font-size: .86rem; }
.ck .acts { margin-top: 6px; }
.pantry .it small { color: var(--secondary-text-color); }
.pantry .it button { width: 24px; height: 24px; border-radius: 50%; border: 0; background: transparent; color: var(--secondary-text-color); font-size: 1.05rem; line-height: 1; cursor: pointer; }
.pantry .it button:hover { background: var(--mm-line); }
@container (max-width: 480px) { .took { display: none; } }
.offbar { margin: 0 0 10px; padding: 10px 12px; border-radius: 12px; background: color-mix(in srgb, var(--mm-orange) 16%, transparent); font-size: .88rem; }
.viewlink { text-align: center; margin-top: 14px; }
.share .qr { width: min(220px, 70vw); margin: 10px auto; padding: 10px; border-radius: 14px; background: #fff; }
.share .qr svg { display: block; width: 100%; height: auto; }
.pantry .stale, .shop .stale { margin-top: 10px; padding: 8px 10px; border-radius: 12px; background: var(--mm-soft); font-size: .82rem; display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 8px; font-size: .8rem; color: var(--secondary-text-color); }
.legend span::before { content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin-right: 5px; }
.toast { position: sticky; bottom: 8px; margin: 8px auto 0; width: fit-content; max-width: 100%; padding: 8px 14px; border-radius: 999px; background: #263238; color: #fff; font-size: .84rem; box-shadow: 0 4px 14px rgba(0,0,0,.3); }
.toast.bad { background: #c62828; }
.spin { width: 14px; height: 14px; border-radius: 50%; border: 2px solid currentColor; border-right-color: transparent; animation: turn .8s linear infinite; display: inline-block; }
@keyframes turn { to { transform: rotate(360deg); } }
.prefs { margin: 0 2px 12px; padding: 10px 12px; border-radius: 14px; background: var(--mm-soft); display: flex; flex-direction: column; gap: 8px; font-size: .8rem; color: var(--secondary-text-color); }
.prefs .line { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.prefs .line > span:first-child { min-width: 4.5em; }
.prefs .dayb { width: 32px; height: 28px; border-radius: 8px; border: 1px solid var(--mm-line); font-size: .78rem; font-weight: 650; color: var(--primary-text-color); }
.prefs .dayb.on { background: var(--mm-green); border-color: var(--mm-green); color: var(--mm-on-a, #fff); }
.prefs .link { font-size: .78rem; }
.prefs select, .mini select, .mini input, .prefs input { padding: 6px 10px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .82rem; }
.prefs input { flex: 1; min-width: 0; }
.mini { display: flex; gap: 6px; margin-top: 8px; }
.mini input { flex: 1; min-width: 0; }
.lines { flex: 1; min-width: 0; box-sizing: border-box; min-height: 40px; max-height: 40vh; field-sizing: content; resize: none; padding: 9px 14px; border-radius: 20px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: 16px; line-height: 1.3; }
.prow .amt { display: inline-flex; align-items: center; gap: 2px; }
.prow .amt button { width: 28px; height: 28px; font-size: 1rem; border: 1px solid var(--mm-line); }
.prow .pn .tap { cursor: pointer; text-decoration: underline dotted; text-underline-offset: 3px; }
.prow input.edit { flex: 1; min-width: 0; padding: 6px 10px; border-radius: 999px; border: 1px solid var(--mm-green); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; }
.sub-h { margin: 14px 2px 4px; font-size: .9rem; font-weight: 650; display: flex; justify-content: space-between; }
.staples { display: flex; flex-wrap: wrap; gap: 6px; }
.staple select { min-width: 0; width: auto; flex: 0 0 auto; padding: 0 2px; border: 0; background: transparent; color: inherit; font-size: .82rem; }
.fixedday { display: flex; align-items: center; gap: 8px; margin: 4px 0; }
.fixedday span { flex: 0 0 5.2em; font-size: .85rem; }
.fixedday input { flex: 1; min-width: 0; }
.prefs input[data-input="kitchen"], .prefs input[data-input="weekly"] { flex: 1 1 170px; }
.morebtn { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; width: 100%; padding: 8px 0; text-align: left; color: inherit; font-size: .86rem; }
.morebtn small { flex: 1 0 100%; color: var(--secondary-text-color); }
.more { padding: 0 0 6px 10px; border-left: 3px solid var(--mm-line); }
.remabox select { padding: 6px 10px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .82rem; }
.missrow { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 8px; }
.missrow b { flex: 1 1 90px; }
.fbrow { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; margin: 6px 0; font-size: .86rem; }
.why { font-size: .86rem; }
.remabox { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin: 12px 0; padding: 10px; border: 1px solid var(--mm-line); border-radius: 12px; }
.staple { display: inline-flex; align-items: center; gap: 4px; padding: 3px 4px 3px 10px; border-radius: 999px; background: var(--card-background-color, #fff); border: 1px solid var(--mm-line); font-size: .82rem; }
.staple.missing { background: color-mix(in srgb, var(--mm-orange) 16%, transparent); border-color: var(--mm-orange); color: var(--mm-orange-text); font-weight: 650; }
.staple button { padding: 0 4px; border-radius: 999px; color: inherit; }
.staple .x { width: 22px; height: 22px; color: var(--secondary-text-color); }
.pref { display: flex; align-items: center; gap: 8px; padding: 5px 4px 5px 10px; border-radius: 10px; background: var(--card-background-color, #fff); border: 1px solid var(--mm-line); font-size: .84rem; margin-bottom: 4px; }
.pref span { flex: 1; }
.pref button { width: 26px; height: 26px; border-radius: 50%; color: var(--secondary-text-color); }
.milkbox { margin: 10px 0 4px; padding: 9px 12px; border-radius: 12px; background: color-mix(in srgb, #3b82f6 10%, transparent); border: 1px solid color-mix(in srgb, #3b82f6 30%, transparent); font-size: .86rem; }
.milkbox .acts { margin-top: 6px; }
.pill.cooked { background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); }
.pill.skipped { background: var(--mm-soft); text-decoration: line-through; }
.day.skipped .dish { text-decoration: line-through; opacity: .6; }
.icon { --mdc-icon-size: 18px; width: 18px; height: 18px; display: inline-block; }
.alts { display: grid; gap: 6px; margin-bottom: 6px; }
.alt { display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 12px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); }
.alt > span { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.alt small { color: var(--secondary-text-color); font-size: .78rem; }
.althint { color: var(--secondary-text-color); font-size: .8rem; margin: -2px 0 6px; }
.approve { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.approve span { flex: 1; min-width: 160px; }
.rrow button.lines { font-size: .82rem; text-align: left; }
.bonlines { display: flex; flex-direction: column; gap: 4px; padding: 8px 0 8px 10px; border-left: 3px solid var(--mm-a); }
.bonlines > small { color: var(--secondary-text-color); }
.rrow.line { width: 100%; border: 0; color: inherit; font-family: inherit; text-align: left; cursor: pointer; }
.rrow.line i { font-style: normal; font-size: .8rem; }
.lineform { display: flex; flex-direction: column; gap: 8px; padding: 10px; border-radius: 10px; background: var(--mm-soft); }
.lineform input, .lineform select { width: 100%; box-sizing: border-box; padding: 9px 12px; border: 1px solid var(--mm-line); border-radius: 10px; font: inherit; font-size: 16px; color: inherit; background: var(--card-background-color, #fff); }
.lineform label { display: block; min-width: 0; }
.lineform .two { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.lineform .acts { flex-wrap: wrap; }
.lineform .acts { display: flex; gap: 8px; }
.bontray { margin: 10px 0; padding: 10px; border-radius: 12px; background: var(--mm-soft); }
.bontray small { color: var(--secondary-text-color); }
.bons { display: grid; grid-template-columns: repeat(auto-fill, minmax(72px, 1fr)); gap: 8px; margin: 8px 0; }
.bon { position: relative; aspect-ratio: 3 / 4; border-radius: 10px; overflow: hidden; background: var(--mm-line); }
.bon img { width: 100%; height: 100%; object-fit: cover; display: block; }
.bon b { position: absolute; left: 5px; bottom: 5px; padding: 0 7px; border-radius: 999px; font-size: .72rem; line-height: 1.5; color: #fff; background: rgba(0,0,0,.6); }
.bon button { position: absolute; right: 4px; top: 4px; width: 28px; height: 28px; border: 0; border-radius: 50%; font-size: 1rem; line-height: 1; color: #fff; background: rgba(0,0,0,.6); cursor: pointer; }
.bontray .acts { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 8px; }
.filebtn { cursor: pointer; }
.day.out .row.static { cursor: default; opacity: .8; }
.day.out .dish { font-style: italic; }
.outacts { margin-top: 8px; }
.filebtn input { display: none; }
.li .chk { display: inline-block; font-size: .68rem; padding: 0 7px; margin-top: 3px; border-radius: 999px; background: var(--mm-soft); border: 1px solid var(--mm-line); color: var(--secondary-text-color); }
.li .chk.both { color: var(--mm-green-text); border-color: color-mix(in srgb, var(--mm-a) 35%, transparent); }
.li .alertline { display: block; font-size: .74rem; color: var(--mm-orange-text); font-weight: 600; margin-top: 2px; }
.li .wasline { display: block; font-size: .74rem; color: var(--secondary-text-color); margin-top: 2px; }
.li .wasline .link { font-size: .74rem; padding: 0 4px; }
.review { margin-top: 12px; border: 1px solid var(--mm-line); border-radius: 14px; padding: 10px 12px; }
.review > b { color: var(--mm-green-text); font-size: .92rem; }
.sug { border-top: 1px dashed var(--mm-line); padding: 10px 0; margin-top: 8px; font-size: .86rem; }
.sug .two { display: grid; grid-template-columns: auto 1fr auto; gap: 2px 10px; margin: 6px 0; }
.sug .two span:nth-child(3n+1), .sug small { color: var(--secondary-text-color); }
.sug .acts { margin-top: 8px; }
.li .waste { display: block; font-size: .74rem; color: var(--mm-green-text); font-weight: 600; margin-top: 2px; }
.waste-box { margin-top: 12px; border-top: 1px dashed var(--mm-line); padding-top: 10px; }
.waste-box > button { font-weight: 650; font-size: .9rem; color: var(--mm-green-text); padding: 6px 0; text-align: left; }
.waste-box p { margin: 4px 0; font-size: .78rem; color: var(--secondary-text-color); }
.waste-box h4 { margin: 10px 0 0; font-size: .84rem; }
.hm-two { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.hm-two label { flex: 1 1 130px; display: flex; flex-direction: column; gap: 4px; font-size: .78rem; color: var(--secondary-text-color); }
.hm-two input, .hm-meal input { min-height: 40px; box-sizing: border-box; padding: 6px 10px; border-radius: 10px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; }
.hm-meals { margin-bottom: 14px; padding: 12px; border-radius: 12px; background: var(--mm-soft); }
.hm-meals p { margin: 2px 0 6px; font-size: .8rem; }
.hm-meal { padding: 8px 0; border-top: 1px solid var(--mm-line); }
.hm-meal small { display: block; margin: 2px 0 6px; }
.hm-meal .mini { flex-wrap: wrap; }
.hm-meal .mini input { flex: 1 1 100%; }
.fridge { margin: 0 2px 12px; padding: 12px; border: 1px solid var(--mm-line); border-radius: 16px; }
.fridge h3 { margin: 0 0 4px; font-size: .95rem; display: flex; justify-content: space-between; align-items: center; gap: 8px; color: var(--mm-green-text); }
.fridge p { margin: 0 0 8px; font-size: .8rem; color: var(--secondary-text-color); }
.fridge h4 { margin: 12px 0 6px; font-size: .88rem; }
.fridge .checks { margin: 8px 0; }
.fridge .frow { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-top: 8px; }
.fridge .got { margin-top: 12px; border-top: 1px dashed var(--mm-line); padding-top: 12px; }
.fridge .got > b { font-size: 1.05rem; }
.cookline { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin: 6px 0; font-size: .86rem; }
.cookline select { padding: 6px 10px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .84rem; max-width: 100%; }
/* Kortet retter sig efter sin egen bredde, ikke skærmens: én kolonne på en mobil, to på en iPad på
   højkant og tre, når der er plads. En åben ret får hele bredden. */
@container (min-width: 700px) {
  .body { padding: 16px 18px 18px; }
  .hero { padding: 20px 22px 18px; }
  .days, .recs, .plist { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; align-items: start; }
  .days { margin-bottom: 10px; }
  .notes { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 8px; margin-bottom: 10px; }
  .notes .note { margin-bottom: 0; }
  .days > .day { margin-bottom: 0; }
  .days > .day.open, .days > .xday { grid-column: 1 / -1; }
  .stores { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 0 24px; align-items: start; }
  .money { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start; }
  .tabs.many button { flex-direction: row; gap: 7px; font-size: .88rem; padding: 10px 8px; }
  .tabs.many button:has(.count) { padding-top: 10px; }
  .tabs.many .count { position: static; min-width: 20px; padding: 0 6px; font-size: .75rem; line-height: 20px; }
}
@container (min-width: 1050px) {
  .days, .recs, .plist { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .money { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
/* Fingre skal bruge større knapper end en mus */
@media (pointer: coarse) {
  .prow button, .prow .amt button, .rrow button:not(.link):not(.line), .pref button { min-width: 44px; min-height: 44px; }
  .prefs .dayb { min-width: 44px; min-height: 44px; }
  .staple button { min-height: 34px; } .staple .x { min-width: 34px; }
  .seg button, .book .filters button { min-height: 44px; }
  .chili button, .btn, .link { min-height: 44px; }
  .seg button { min-width: 44px; } .seg select, .prefs select, .top .make { min-height: 44px; }
  .li { min-height: 44px; }
  .tabs button { min-height: 44px; }
  .top .paint { width: 44px; height: 44px; flex: none; }
  .eat .round { width: 44px; height: 44px; }
}
.timers { display: grid; gap: 6px; margin-bottom: 12px; }
.tim { display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 12px; background: color-mix(in srgb, var(--mm-orange) 16%, transparent); }
.tim span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tim b { font-size: 1.1rem; font-variant-numeric: tabular-nums; }
.tim button { width: 44px; height: 44px; border-radius: 50%; font-size: 1.2rem; }
.kpis.two { grid-template-columns: 1fr 1fr; margin-top: 0; }
[data-video] video { width: 100%; max-height: 300px; object-fit: cover; border-radius: 12px; background: #000; margin: 6px 0; }
.wall { padding: clamp(18px, 4cqw, 48px); color: var(--mm-on, #fff); background: linear-gradient(118deg, var(--mm-a), color-mix(in srgb, var(--mm-a) 65%, #000)); }
.wall .wtop { display: flex; justify-content: space-between; font-size: clamp(1rem, 3cqw, 1.8rem); opacity: .9; }
.wall h2 { margin: .3em 0 .2em; font-size: clamp(1.7rem, 7cqw, 4.6rem); line-height: 1.1; overflow-wrap: anywhere; }
.wall p { margin: 0 0 1em; font-size: clamp(1rem, 2.6cqw, 1.6rem); opacity: .92; }
.wcount { margin: 0 0 18px; font-size: clamp(1.2rem, 3.6cqw, 2.2rem); font-weight: 700; }
.wcount small { display: block; font-size: .6em; font-weight: 500; opacity: .9; }
.wcount b { font-size: clamp(2.6rem, 11cqw, 7rem); line-height: 1; font-variant-numeric: tabular-nums; }
.wall .btn.wgo { background: #fff; color: #1b1b1b; border: 0; font-size: clamp(1rem, 2.4cqw, 1.4rem); padding: 14px 22px; }
.wall .timers { margin: 18px 0 0; } .wall .tim { background: rgba(255,255,255,.18); font-size: clamp(1rem, 2.4cqw, 1.5rem); }
.wnext { margin-top: 24px; padding-top: 16px; border-top: 1px solid rgba(255,255,255,.3); font-size: clamp(1rem, 2.6cqw, 1.6rem); } .wnext small, .wnext span { display: block; opacity: .88; font-size: .8em; }
.prow button.cold { opacity: .45; filter: grayscale(1); }
.prow button.cold.on { opacity: 1; filter: none; background: color-mix(in srgb, #3b82f6 16%, transparent); }
`;

// Hvor langt kokken er lige nu. Serveren giver start, slut og den forventede tid for det skridt, der
// er i gang, og kortet flytter selv bjælken imens. Går det langsommere end ventet, stopper den lidt før.
function pctNow(v) {
  if (!v) return null;
  const gone = Math.max(0, (Date.now() - Date.parse(v.from)) / 1000);
  const share = v.expected ? Math.min(0.95, gone / v.expected) : 0;
  const left = v.left == null ? null : v.left - gone;
  return { p: Math.min(99, Math.round(v.start + (v.end - v.start) * share)), left };
}
function pctText(v, t, dur) {
  const now = pctNow(v);
  if (!now) return "";
  const parts = v.total ? [t.pctOf.replace("{p}", now.p).replace("{done}", v.done).replace("{total}", v.total)] : [];
  if (now.left != null) parts.push(now.left > 5 ? t.pctLeft.replace("{time}", dur(now.left)) : t.pctSoon);
  else if (v.total) parts.push(t.pctLearn);
  return parts.join(" · ");
}
function roundDur(seconds, da) {
  if (seconds >= 90) return `${Math.round(seconds / 60)} min`;
  return `${Math.max(5, Math.round(seconds / 10) * 10)} ${da ? "sek" : "sec"}`;
}

/** Tiderne i et trin, i minutter: "kog i 10-12 min" -> [10], "hæv 1 time" -> [60]. Det laveste tal
 * bruges, så man kigger til maden i tide. "Steg 3 min pr. side" er også 3. */
function stepTimers(text) {
  const found = [];
  const re = /(\d+(?:[.,]\d+)?|½|\ben halv|\ben|\bet)(?:\s*(?:-|–|til|to)\s*\d+(?:[.,]\d+)?)?\s*(minut(?:ter|es?)?|min\b|time(?:rs?|s)?\b|hours?\b|kvarters?\b)/gi;
  // "1 time og 20 min" er ét ur, ikke to
  const plain = String(text || "").replace(/(\d+)?\s*½/g, (_, n) => ` ${n || 0}.5`).replace(/\b(?:(\d+)\s+)?1\/2\b/g, (_, n) => `${n || 0}.5`).replace(/¾|\b3\/4\b/g, "0.75").replace(/¼|\b1\/4\b/g, "0.25").replace(/\bhalvanden\b/gi, "1.5")
    .replace(/\bhalf an hour\b/gi, "30 min").replace(/\ban? (?=hour|minute)/gi, "1 ")
    .replace(/\b(to|tre|fire|one|two|three|four)(?=\s+(?:time|minut|hour))/gi, (w) => ({ to: 2, tre: 3, fire: 4, one: 1, two: 2, three: 3, four: 4 })[w.toLowerCase()])
    .replace(/\b(\d+|et|to|tre)\s+kvarter\b/gi, (_, n) => `${({ et: 1, to: 2, tre: 3 }[n.toLowerCase()] || Number(n)) * 15} min`);
  const joined = plain.replace(/\b(\d+|en)\s*(?:timer?|hours?)\s*(?:og|and)?\s*(\d+)\s*min(?:ut(?:ter|es?)?)?\b/gi, (_, h, m) => `${(Number(h) || 1) * 60 + Number(m)} min`);
  for (const m of joined.matchAll(re)) {
    const word = m[1].toLowerCase();
    const n = word === "½" || word === "en halv" ? 0.5 : word === "en" || word === "et" ? 1 : Number(word.replace(",", "."));
    const unit = m[2].toLowerCase();
    const minutes = n * (unit.startsWith("t") || unit.startsWith("h") ? 60 : unit.startsWith("kvarter") ? 15 : 1);
    if (minutes >= 0.5 && minutes <= 1440 && !found.includes(minutes)) found.push(minutes);
  }
  return found.slice(0, 3);
}

/** Tiden til et klokkeslæt som "4:05" eller "1:02:09". Tom, når det er nået. */
function untilText(iso, now = Date.now()) {
  const s = Math.ceil((Date.parse(iso) - now) / 1000);
  if (!(s > 0)) return "";
  const p = (v) => String(v).padStart(2, "0");
  const h = Math.floor(s / 3600);
  return h ? `${h}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}` : `${Math.floor(s / 60)}:${p(s % 60)}`;
}

const TAB_ICONS = { menu: "silverware-fork-knife", shopping: "cart-outline", pantry: "fridge-outline", economy: "cash-register", recipes: "book-open-variant" };
const TAB_KEYS = Object.keys(TAB_ICONS);
TAB_ICONS.today = "silverware-fork-knife"; // kun i den enkle visning
const ORDER_KEY = "menumate-tabs";
/** Kendte faner én gang hver; dem, der mangler, står til sidst. */
function tabList(value) {
  const known = Array.isArray(value) ? value.filter((x) => TAB_KEYS.includes(x)) : [];
  return [...new Set([...known, ...TAB_KEYS])];
}

// Allergier, fryseren, madpakker og gæster. Teksterne ligger for sig, så de er nemme at finde.
const HOME = {
  da: {
    allergy: "Allergier", allergyWho: "Hvem", allergyWhat: "Tåler ikke", allergyOwn: "Andet, fx kiwi", allergyAdd: "Tilføj", allergyAdded: "Retter med det bliver altid afvist",
    allergyHint: "Retter med det bliver altid afvist. Læs stadig varedeklarationen: MenuMate kan ikke se spor af allergener eller indholdet i færdigvarer.",
    allergyRow: "{who} tåler ikke {item} (fundet: {word})", allergySwap: "Byt retten",
    freeze: "Ekstra til fryseren", freezeHint: "Så mange ekstra måltider til jer alle. De kommer med på indkøbslisten.", freezeNone: "Ingen", freezeSaved: "Mængderne er regnet om",
    batch: "Fast dag til fryseren", batchOff: "Fra", batchMeals: "{n} ekstra måltider", batchOne: "1 ekstra måltid",
    frozen: "Fra fryseren", frozenMade: "Færdiglavet {day}. Skal kun tø op og varmes godt igennem.",
    meals: "Færdige måltider i fryseren", mealsHint: "Læg et på en dag, så skal der hverken købes ind eller laves mad.", mealsLeft: "{n} tilbage", mealsMade: "lavet {day}", mealsOld: "bør spises", mealsPlanned: "på menuen {days}",
    mealsPut: "Læg på dagen", mealsGone: "Spist eller smidt ud", mealsDone: "Lagt på menuen",
    weeks: "Gemte uger", weeksHint: "Gem en uge, I var glade for. Så kan I bruge retterne igen med ét tryk, med dagens tilbud og uden AI.", weeksName: "Navn, fx {n}", weeksSave: "Gem ({n} retter)", weeksSave1: "Gem (1 ret)", weeksSaved: "Ugen er gemt", weeksPick: "Retter, der skal med", weeksThis: "Brug i denne uge", weeksNext: "Brug i næste uge", weeksUsed: "sidst brugt {day}", weeksDrop: "Slet", weeksGone: "Slettet", weeksDone: "Retterne er lagt på menuen", weeksOffer: "{n} varer på tilbud", weeksOffer1: "1 vare på tilbud", weeksTip: "God uge at bruge nu", weeksTill: "til {day}", weeksLook: "Se, hvad der er på tilbud", weeksLooked: "Tilbuddene er set efter", weeksKeep: "Gæster, dage ude og mad fra fryseren bliver stående. Er der allerede en ret på en af dagene, bliver den skiftet ud.", weeksNone: "Der er ingen menu at gemme endnu.",
    food: "Ugens næring", foodWeek: "Uge {n}", foodAvg: "Gennemsnit pr. aftensmad for én voksen", foodKnown: "Regnet ud fra {n} af {of} aftener. Resten har for mange varer, vi ikke kender tallene for.", foodUnknown: "Der er for mange varer, vi ikke kender tallene for.", foodFish: "Fisk", foodFishDays: "{n} aftener", foodFishDay: "1 aften", foodFishG: "{g} g pr. voksen. Rådet er 350 g om ugen.", foodGreens: "Grønt og frugt", foodGreensG: "{g} g pr. voksen pr. aftensmad. Rådet er 600 g om dagen.", foodNote: "Cirkatal. Kartofler tæller ikke som grønt.",
    lunch: "Madpakker", lunchHint: "Kokken bygger dem over aftensmaden dagen før og det, I har hjemme.", lunchWho: "Til hvem", lunchDays: "Hvilke dage", lunchWish: "Ønsker, fx ingen rugbrød", lunchGo: "Lav madpakker",
    party: "Gæster", partyTonight: "Gæster i aften: {who}", partyTonightHint: "Ét tryk. Er der en ret på menuen i dag, bliver den til alle.", partyHint: "Kokken laver menuen til gæsterne, og alt kommer på den samme indkøbsliste.", partyDate: "Dato", partyTime: "Gæsterne kommer kl.", partyAdults: "Voksne gæster", partyKids: "Børn", partyDrinks: "Drinks pr. person",
    partyWish: "Ønsker, fx italiensk", partyAllergy: "Gæsternes allergier, fx gluten", partyStarter: "Forret", partyDessert: "Dessert", partyKeep: "Behold retten på dagen", partyLights: "Hyggelys", partyGo: "Planlæg aftenen",
    partyNone: "Skriv, hvor mange der kommer", partyCancel: "Aflys gæsterne", partySure: "Tryk igen for at aflyse", partyCancelled: "Retten er nu kun til jer selv", partyIce: "Husk ca. {n} kg is", partyNoBar: "Med BarMate kan der også komme drinks på listen.", partyLit: "Hyggelyset tændes kl. {time}",
    useUp: "Brug det op", useUpHint: "Kokken laver hele menuen af det, I har hjemme, også fra fryseren. I skal købe så lidt som muligt.", useUpHome: "{n} ting på lageret", useUpHome1: "1 ting på lageret", useUpNone: "Skriv først det, I har hjemme, ind under Lager.",
    guest: "Gæstekort", guestHint: "Vælg, hvem der kommer. Så ved kokken, hvad de ikke tåler, og hvad de fik sidst.", guestNew: "Nyt gæstekort", guestEdit: "Ret gæstekort", guestName: "Navn, fx Mormor eller Familien Holm", guestAdults: "Voksne", guestKids: "Børn", guestCannot: "Tåler ikke, fx gluten", guestAvoid: "Kan ikke lide, fx svampe", guestNote: "Note", guestSave: "Gem", guestSaved: "Gæstekortet er gemt", guestDrop: "Slet", guestGone: "Slettet", guestLast: "Fik {day}: {dishes}", guestFirst: "Har ikke spist med endnu",
    close: "Luk", and: "og",
  },
  en: {
    allergy: "Allergies", allergyWho: "Who", allergyWhat: "Can't have", allergyOwn: "Other, e.g. kiwi", allergyAdd: "Add", allergyAdded: "Dishes with it are always rejected",
    allergyHint: "Dishes with it are always rejected. Still read the label: MenuMate can't see traces of allergens or what is in ready-made products.",
    allergyRow: "{who} can't have {item} (found: {word})", allergySwap: "Swap the dish",
    freeze: "Extra for the freezer", freezeHint: "This many extra meals for all of you. They are added to the shopping list.", freezeNone: "None", freezeSaved: "The amounts are recalculated",
    batch: "Fixed freezer day", batchOff: "Off", batchMeals: "{n} extra meals", batchOne: "1 extra meal",
    frozen: "From the freezer", frozenMade: "Ready-made {day}. Just thaw it and heat it through.",
    meals: "Ready-made meals in the freezer", mealsHint: "Put one on a day, and there is nothing to buy or cook.", mealsLeft: "{n} left", mealsMade: "made {day}", mealsOld: "should be eaten", mealsPlanned: "on the menu {days}",
    mealsPut: "Put on the day", mealsGone: "Eaten or thrown out", mealsDone: "Added to the menu",
    weeks: "Saved weeks", weeksHint: "Save a week you were happy with. Then you can use the dishes again with one tap, with today's offers and without AI.", weeksName: "Name, e.g. {n}", weeksSave: "Save ({n} dishes)", weeksSave1: "Save (1 dish)", weeksSaved: "The week is saved", weeksPick: "Dishes to include", weeksThis: "Use this week", weeksNext: "Use next week", weeksUsed: "last used {day}", weeksDrop: "Delete", weeksGone: "Deleted", weeksDone: "The dishes are on the menu", weeksOffer: "{n} items on offer", weeksOffer1: "1 item on offer", weeksTip: "A good week to use now", weeksTill: "until {day}", weeksLook: "See what's on offer", weeksLooked: "The offers have been checked", weeksKeep: "Guests, days out and meals from the freezer stay. If one of the days already has a dish, it is replaced.", weeksNone: "There is no menu to save yet.",
    food: "The week's nutrition", foodWeek: "Week {n}", foodAvg: "Average per dinner for one adult", foodKnown: "Based on {n} of {of} dinners. The others have too many items we have no numbers for.", foodUnknown: "There are too many items we have no numbers for.", foodFish: "Fish", foodFishDays: "{n} dinners", foodFishDay: "1 dinner", foodFishG: "{g} g per adult. The advice is 350 g a week.", foodGreens: "Vegetables and fruit", foodGreensG: "{g} g per adult per dinner. The advice is 600 g a day.", foodNote: "Approximate numbers. Potatoes do not count as vegetables.",
    lunch: "Packed lunches", lunchHint: "The chef builds them on the dinner the evening before and what you have at home.", lunchWho: "For whom", lunchDays: "Which days", lunchWish: "Wishes, e.g. no rye bread", lunchGo: "Make packed lunches",
    party: "Guests", partyTonight: "Guests tonight: {who}", partyTonightHint: "One tap. If there is a dish on the menu today, it is made for everyone.", partyHint: "The chef makes the menu for the guests, and everything goes on the same shopping list.", partyDate: "Date", partyTime: "Guests arrive at", partyAdults: "Adult guests", partyKids: "Children", partyDrinks: "Drinks per person",
    partyWish: "Wishes, e.g. Italian", partyAllergy: "Guests' allergies, e.g. gluten", partyStarter: "Starter", partyDessert: "Dessert", partyKeep: "Keep the dish on that day", partyLights: "Cosy lights", partyGo: "Plan the evening",
    partyNone: "Enter how many are coming", partyCancel: "Cancel the guests", partySure: "Tap again to cancel", partyCancelled: "The dish is now only for yourselves", partyIce: "Remember about {n} kg of ice", partyNoBar: "With BarMate, drinks can go on the list too.", partyLit: "The cosy lights turn on at {time}",
    useUp: "Use it up", useUpHint: "The chef makes the whole menu from what you have at home, including the freezer. You buy as little as possible.", useUpHome: "{n} things in the pantry", useUpHome1: "1 thing in the pantry", useUpNone: "First enter what you have at home under Pantry.",
    guest: "Guest cards", guestHint: "Choose who is coming. Then the chef knows what they can't have and what they had last time.", guestNew: "New guest card", guestEdit: "Edit guest card", guestName: "Name, e.g. Grandma or The Holms", guestAdults: "Adults", guestKids: "Children", guestCannot: "Can't have, e.g. gluten", guestAvoid: "Doesn't like, e.g. mushrooms", guestNote: "Note", guestSave: "Save", guestSaved: "The guest card is saved", guestDrop: "Delete", guestGone: "Deleted", guestLast: "Had {day}: {dishes}", guestFirst: "Hasn't eaten with you yet",
    close: "Close", and: "and",
  },
};

// Enkel visning, listen uden forbindelse, delte opskrifter og ✨-menuen.
const MORE = {
  da: {
    tonight: "I aften", simple: "Enkel visning", full: "Vis det hele", hub: "Alle Mate-apps",
    off: "📴 Uden forbindelse. I kan stadig krydse af og skrive varer på.", offWait: "{n} ændringer bliver sendt, når I er på nettet igen.", offWait1: "1 ændring bliver sendt, når I er på nettet igen.", offKept: "Gemt på telefonen. Den kommer på listen, når I er på nettet igen", offSent: "Listen er opdateret", waits: "venter på nettet",
    share: "Del", shareTitle: "Del opskriften", shareHint: "Linket virker i 7 dage og viser kun den her opskrift.", shareWifi: "Virker kun på jeres eget wi-fi.", shareAny: "Virker alle steder.", shareIn: "På wi-fi", shareOut: "Alle steder", shareSend: "Send opskriften", shareCopy: "Kopiér linket", shareCopied: "Kopieret", shareStop: "Stop deling", shareStopped: "Linket virker ikke længere", shareNoLink: "Home Assistant kender ikke sin egen adresse, så der er kun teksten at sende.", shareQr: "Scan koden med kameraet",
    fromText: "Fra en besked", textHint: "Indsæt teksten med opskriften", textRead: "Læs teksten",
  },
  en: {
    tonight: "Tonight", simple: "Simple view", full: "Show everything", hub: "All Mate apps",
    off: "📴 No connection. You can still tick items off and add new ones.", offWait: "{n} changes will be sent when you are online again.", offWait1: "1 change will be sent when you are online again.", offKept: "Saved on the phone. It goes on the list when you are online again", offSent: "The list is up to date", waits: "waiting for a connection",
    share: "Share", shareTitle: "Share the recipe", shareHint: "The link works for 7 days and only shows this recipe.", shareWifi: "Only works on your own Wi-Fi.", shareAny: "Works everywhere.", shareIn: "On Wi-Fi", shareOut: "Everywhere", shareSend: "Send the recipe", shareCopy: "Copy the link", shareCopied: "Copied", shareStop: "Stop sharing", shareStopped: "The link no longer works", shareNoLink: "Home Assistant doesn't know its own address, so there is only the text to send.", shareQr: "Scan the code with the camera",
    fromText: "From a message", textHint: "Paste the text with the recipe", textRead: "Read the text",
  },
};
/** MenuMates egne tjenester. Gennem vores eget kald bliver et nej til brugeren ikke en fejl i loggen. */
async function callMenu(hass, service, data, answer = false) {
  try {
    return await hass.callWS({ type: "menumate/call", service, data: data || {}, answer });
  } catch (err) {
    if (!err || err.code !== "unknown_command") throw err;
    // Opdateret, men Home Assistant er ikke genstartet endnu
    return hass.callWS({ type: "call_service", domain: "menumate", service, service_data: data || {}, return_response: answer });
  }
}

const SIMPLE_KEY = "menumate-simple";
const SIMPLE_TABS = ["today", "shopping", "pantry"];
// Home Assistant laver kortet forfra, når det har været væk. Så skal det blive på den samme fane
const LOST = new Map();
const LOST_FOR = 10 * 60 * 1000;

class MenuMateCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._open = new Set();
    this._tab = ""; // tom: den første fane, til man selv vælger en
    this._order = this._loadOrder(); // fanernes rækkefølge på denne skærm
    this._selecting = false;
    this._picked = new Set();
    this._whoFor = null;
    this._whoPicked = new Set();
    this._eatFor = null; // dagen, hvor man er ved at ændre, hvem der spiser med
    this._eat = { adults: 0, children: 0, absent: new Set() };
    this._askStart = false; // valget af dage, når man laver en ny menu
    this._busy = false;
    this._toast = null;
    this._seen = null;
    this._pendingRender = false;
    this._wish = {};
    this._in = {};
    this._phones = []; // tekst i de øvrige felter, nøglet på data-input
    this._edit = null; // varen på lageret, hvis mængde rettes lige nu
    this._armStop = false;
    this._moveFrom = null; // dagen, hvis ret er ved at blive flyttet (tryk på en anden dag)
    this._timeOpen = false; // tid pr. dag er foldet ud
    this._favAlways = false;
    this._steps = this._loadSteps(); // afkrydsede trin pr. ret: "dato|ret" -> [0, 2, ...]
    this._confirmMove = null; // { from, to }: venter på, at man siger ja
    this._drag = null; // træk i gang: { date, x, y, moving, over }
    this._paletteOpen = false;
    this._theme = this._loadTheme(); // farver valgt på denne skærm
    this._simpleOn = this._loadSimple(); // enkel visning valgt på denne skærm
    this._armClear = false; // "Ryd indkøbslisten" venter på et tryk mere
    this._armReset = false;
    this._resetParts = new Set();
    this._historyOpen = false;
    this._histWeek = null; // mandagen i den uge, der vises i historikken
    this._book = null; // opskriftssamlingen, hentet med get_recipes
    this._rb = { view: "list", kind: "", tags: new Set(), fav: false };
    this._pages = []; // billeder af kogebogssider, der venter på at blive læst
    this._bon = []; // billeder af kvitteringer, der venter på «Læs»
    this._histCache = {}; // mandag -> svar fra menumate.get_history
    this._histLoading = null;
    this._histOpenDay = null;
    this.shadowRoot.addEventListener("focusout", (ev) => {
      if (!this._pendingRender) return;
      // Går man fra et felt til en knap i kortet (fx Gem), tegner knappens handling kortet om.
      // Ellers vent lidt: tegnes kortet om midt i et tryk, forsvinder knappen, og trykket tabes.
      const next = ev.relatedTarget;
      if (next && this.shadowRoot.contains(next) && next.closest("[data-act]")) return;
      clearTimeout(this._blurTimer);
      this._blurTimer = setTimeout(() => {
        const active = this.shadowRoot.activeElement;
        if (this._pendingRender && !(active && /^(INPUT|TEXTAREA|SELECT)$/.test(active.tagName))) this._render();
      }, 350);
    });
  }

  setConfig(config) {
    this._config = { show_shopping: true, show_pantry: true, show_steps: true, ...(config || {}) };
    this._seen = null;
    const lost = LOST.get(JSON.stringify(this._config));
    if (lost && !this._tab && Date.now() - lost.at < LOST_FOR) this._tab = lost.tab;
    if (this._hass) this._render();
  }

  static getStubConfig() {
    return {};
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6, rows: "auto" };
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._dress();
    const ids = this._ids();
    const states = [ids.menu, ids.price, ids.todo, ids.pantry, ids.economy].map((id) => (id && hass.states[id]) || null);
    states.push(this._hasBar()); // knappen til BarMate kommer og går med BarMate
    const net = hass.connected !== false;
    if (net && OUT && this._net !== net) this._flush();
    this._net = net;
    if (!net) this._keepTab();
    // Home Assistant laver et nyt objekt, når en tilstand ændrer sig. Det er nok at sammenligne
    // objekterne, i stedet for at lave JSON af alle attributter ved hver eneste opdatering.
    const lang = this._lang();
    const prev = this._seen;
    const same = prev && prev.lang === lang && prev.net === net && prev.states.every((s, i) => s === states[i]);
    if (!same && prev && prev.lang === lang && prev.net === net && this._onlyProgress(prev.states, states)) {
      // Kokken har bare fået en ny statustekst: skift teksten, tegn ikke hele kortet om.
      this._seen = { states, lang, net };
      const box = this.shadowRoot.querySelector(".progress-text [data-progress]");
      if (box) {
        box.textContent = states[0].attributes.progress || this.t.making;
        this._tick();
        return;
      }
    }
    if (!same || this._stale()) {
      this._seen = { states, lang, net };
      this._render();
    }
  }

  _keepTab() {
    LOST.set(JSON.stringify(this._config), { tab: this._tab, at: Date.now() });
  }

  /** Er det blevet en ny dag, siden kortet blev tegnet? Så er «i dag» en anden ret. */
  _stale() {
    return !!this._drawnDay && this._drawnDay !== this._todayIso();
  }

  // Er det kun kokkens statustekst, der er ændret siden sidst?
  _onlyProgress(before, after) {
    if (!before[0] || !after[0]) return false;
    for (let i = 1; i < after.length; i++) if (before[i] !== after[i]) return false;
    const a = before[0].attributes;
    const b = after[0].attributes;
    if (!a.generating || !b.generating || before[0].state !== after[0].state) return false;
    const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
    for (const k of keys) {
      if (k === "progress" || k === "progress_view") continue;
      if (a[k] !== b[k] && JSON.stringify(a[k]) !== JSON.stringify(b[k])) return false;
    }
    return true;
  }

  _lang() {
    // Menuens eget sprog (valgt i indstillingerne) går forud for Home Assistants sprog.
    const menu = this._hass && this._found && this._hass.states[this._found.menu];
    const chosen = menu && menu.attributes.preferences && menu.attributes.preferences.language;
    if (chosen === "da" || chosen === "en") return chosen;
    const code = (this._hass && (this._hass.locale?.language || this._hass.language)) || "en";
    return code.toLowerCase().startsWith("da") ? "da" : "en";
  }

  _dur(seconds) {
    const s = Math.max(0, Math.round(seconds));
    const unit = this._lang() === "da" ? "sek" : "sec";
    return s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} ${unit}` : `${s} ${unit}`;
  }

  _elapsed(startedAt) {
    const began = Date.parse(startedAt);
    return Number.isNaN(began) ? 0 : (Date.now() - began) / 1000;
  }

  _tick() {
    if (this._stale()) this._render();
    for (const el of this.shadowRoot.querySelectorAll("[data-elapsed]")) {
      el.textContent = this._dur(this._elapsed(el.dataset.elapsed));
    }
    for (const el of this.shadowRoot.querySelectorAll("[data-until]")) {
      el.textContent = untilText(el.dataset.until) || el.dataset.over || "";
    }
    // Vægskærmen: er det nu, skal "Gå i gang om" også væk
    const start = this.shadowRoot.querySelector(".wcount [data-until]");
    if (start && !untilText(start.dataset.until)) this._render();
    const clock = this.shadowRoot.querySelector("[data-clock]");
    if (clock) clock.textContent = this._clock();
    const menu = this._hass && this._hass.states[this._ids().menu];
    const view = menu && menu.attributes.progress_view;
    const bar = this.shadowRoot.querySelector(".progress");
    if (!bar) return;
    const now = pctNow(view);
    bar.classList.toggle("known", !!now);
    bar.firstElementChild.style.width = now ? `${Math.max(2, now.p)}%` : "";
    const text = this.shadowRoot.querySelector("[data-pct]");
    if (text) text.textContent = pctText(view, this.t, (s) => roundDur(s, this._lang() === "da"));
  }

  _timer(on) {
    if (on && !this._tickTimer) {
      this._tickTimer = setInterval(() => this._tick(), 1000);
    } else if (!on && this._tickTimer) {
      clearInterval(this._tickTimer);
      this._tickTimer = null;
    }
  }

  // Stil, baggrund og størrelse vælges ét sted for alle Mate-apps og følger brugeren.
  _dress() {
    if (!this._hass || !this.isConnected) return;
    const hass = this._hass;
    if (!this._parts) {
      this._parts = true;
      partsReady.then(() => {
        this._flush();
        if (this._config) this._render();
      });
    }
    lookReady.then(() => {
      if (!LOOK || !this.isConnected) return;
      LOOK.wear(this, "menumate", hass, (look) => {
        LOOK.dress(this, { ...look, color: "" }, "--mm-look");
        const color = LOOK.hex(look.color);
        if (color === (this._shared || "")) return;
        this._shared = color;
        if (this._config) this._render();
      });
    });
  }

  connectedCallback() {
    this._dress();
    // Kortet kan blive taget af skærmen og sat på igen: start uret igen, og vis det nyeste.
    if (this._hass && this._config) this._render();
  }

  disconnectedCallback() {
    this._timer(false);
    if (this._camera || this._scanBack) this._scanStop();
  }

  get t() {
    return TEXT[this._lang()];
  }

  _ids() {
    const h = this._hass;
    if (!h) return {};
    // Mangler der noget (fx mens Home Assistant starter), ledes der igen lidt efter.
    if (this._found && h.states[this._found.menu] && (this._foundAll || Date.now() - this._foundAt < 5000)) return this._found;
    const registry = h.entities || {};
    const all = Object.keys(h.states);
    const mine = (id, key) => {
      const e = registry[id];
      return e && e.platform === "menumate" && e.translation_key === key;
    };
    const pick = (domain, key, test) =>
      all.find((id) => id.startsWith(domain + ".") && mine(id, key)) ||
      all.find((id) => id.startsWith(domain + ".") && test && test(h.states[id]));
    const menu =
      (this._config && this._config.entity) ||
      pick("sensor", "menu", (s) => Array.isArray(s.attributes.dinners) && "preferences" in s.attributes);
    if (!menu) return {};
    const device = registry[menu] && registry[menu].device_id;
    const sibling = (domain, key, test) =>
      all.find((id) => id.startsWith(domain + ".") && mine(id, key)) ||
      all.find((id) => id.startsWith(domain + ".") && device && registry[id] && registry[id].device_id === device) ||
      (test && all.find((id) => id.startsWith(domain + ".") && test(h.states[id])));
    const found = {
      menu,
      price: pick("sensor", "shopping_total", (s) => "by_store" in s.attributes),
      pantry: pick("sensor", "pantry", (s) => Array.isArray(s.attributes.items) && "list_stale" in s.attributes),
      economy: pick("sensor", "spent_month", (s) => Array.isArray(s.attributes.weeks) && "days_left" in s.attributes),
      todo: sibling("todo", "shopping", () => false),
      generate: pick("button", "generate", null),
    };
    if (h.states[menu]) {
      this._found = found;
      this._foundAll = Object.values(found).every(Boolean);
      this._foundAt = Date.now();
    }
    return found;
  }

  _fmtPrice(value) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return "–";
    return `${(Math.round(Number(value)) || 0).toLocaleString(this._lang() === "da" ? "da-DK" : "en-GB")} kr.`;
  }

  /** "2 voksne og 1 barn" */
  _people(adults, kids, glue = ` ${this.h.and} `) {
    const t = this.t;
    const parts = [];
    if (adults) parts.push(`${adults} ${adults === 1 ? t.adult : t.adults}`);
    if (kids) parts.push(`${kids} ${kids === 1 ? t.child : t.children}`);
    return parts.join(glue);
  }

  _dinnerWord(n) {
    return n === 1 ? this.t.dinnerOne : this.t.dinners.toLowerCase();
  }

  _fmtDate(iso) {
    const d = new Date(`${iso}T12:00:00`);
    return {
      day: d.getDate(),
      weekday: d.toLocaleDateString(this._lang() === "da" ? "da-DK" : "en-GB", { weekday: "short" }).replace(".", ""),
      month: d.toLocaleDateString(this._lang() === "da" ? "da-DK" : "en-GB", { month: "short" }).replace(".", ""),
    };
  }

  _weekNumber(iso) {
    const d = new Date(`${iso}T12:00:00Z`);
    const day = (d.getUTCDay() + 6) % 7;
    d.setUTCDate(d.getUTCDate() - day + 3);
    const first = new Date(Date.UTC(d.getUTCFullYear(), 0, 4));
    return 1 + Math.round(((d - first) / 86400000 - 3 + ((first.getUTCDay() + 6) % 7)) / 7);
  }

  _addDay(iso) {
    const d = new Date(`${iso}T12:00:00`);
    d.setDate(d.getDate() + 1);
    const p = (v) => String(v).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  _todayIso(n = new Date()) {
    const timeZone = this._hass?.config?.time_zone;
    if (timeZone) {
      try {
        return new Intl.DateTimeFormat("sv-SE", {
          timeZone, year: "numeric", month: "2-digit", day: "2-digit",
        }).format(n);
      } catch {
        // Brug browserens dato, hvis tidszonen ikke understøttes.
      }
    }
    const p = (v) => String(v).padStart(2, "0");
    return `${n.getFullYear()}-${p(n.getMonth() + 1)}-${p(n.getDate())}`;
  }

  _icon(name) {
    return `<ha-icon class="icon" icon="mdi:${name}"></ha-icon>`;
  }

  _menu(service, data, answer = false) {
    return callMenu(this._hass, service, data, answer);
  }

  async _call(domain, service, data, okText) {
    this._busy = true;
    this._render();
    try {
      const res = await (domain === "menumate" ? this._menu(service, data, UNDO.has(service)) : this._hass.callService(domain, service, data));
      if (UNDO.has(service) && this._undoable(res, okText)) return true;
      if (okText) this._say(okText);
      return true;
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
      return false;
    } finally {
      this._busy = false;
      this._render();
    }
  }

  /** Kan det fortrydes, kommer beskeden med en knap til det. */
  _undoable(res, text) {
    const key = res && res.response && res.response.undo;
    if (!key || !HUB) return false;
    HUB.offerUndo(this._hass, "menumate", key, text || undefined);
    return true;
  }

  /** Som ``_call``, men gik det galt (fx uden forbindelse i butikken), kommer det skrevne tilbage. */
  _callKeep(service, data, okText, kept) {
    this._call("menumate", service, data, okText).then((ok) => {
      if (ok) return;
      for (const [key, text] of Object.entries(kept)) if (!this._in[key]) this._in[key] = text;
      this._render();
    });
  }

  _prefs() {
    const menu = this._hass && this._hass.states[this._ids().menu];
    return (menu && menu.attributes.preferences) || {};
  }

  _say(text, bad = false) {
    this._toast = { text, bad };
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast = null;
      this._render();
    }, 4000);
    // Vises altid: mange kald sker, uden at kortet ellers bliver tegnet bagefter.
    queueMicrotask(() => this._render());
  }

  // Kortet tegnes forfra, når noget ændrer sig. Det må ikke flytte skærmen: gem, hvor man er
  // (i alle forældre, der kan scrolle, også uden for kortets shadow DOM), og sæt det tilbage.
  _scrollers() {
    const found = [];
    let node = this;
    while (node) {
      node = node.parentNode || node.host || null;
      if (node && node.nodeType === 1) {
        const style = getComputedStyle(node);
        if (/(auto|scroll|overlay)/.test(style.overflowY) && node.scrollHeight > node.clientHeight) found.push(node);
      }
    }
    if (document.scrollingElement) found.push(document.scrollingElement);
    return found;
  }

  _render() {
    if (!this.isConnected) return this._renderInner();
    // Kortet kan blive tegnet flere gange, før browseren viser det. Så gælder det første sted.
    const first = !this._place;
    if (first) {
      this._place = {
        kept: this._scrollers().map((el) => [el, el.scrollTop]),
        inner: [...this.shadowRoot.querySelectorAll("[data-keep-scroll]")].map((el) => [el.dataset.keepScroll, el.scrollLeft, el.scrollTop]),
        field: this._anchorTop(),
        top: this.getBoundingClientRect().top,
      };
      // Et tomt kort gør siden så kort, at browseren hopper til toppen. Behold højden så længe.
      this.style.minHeight = `${this.offsetHeight}px`;
    }
    try {
      this._renderInner();
      this._putBack();
    } finally {
      if (first) {
        requestAnimationFrame(() => {
          this.style.minHeight = "";
          this._putBack();
          this._place = null;
        });
      }
    }
  }

  // Feltet, der lige er skrevet i, skal blive stående, også når varen kommer ind over det.
  _anchorTop() {
    const key = this._anchor && Date.now() < this._anchor.until ? this._anchor.key : null;
    const el = key === null ? null : [...this.shadowRoot.querySelectorAll("[data-input]")].find((x) => x.dataset.input === key);
    return el ? el.getBoundingClientRect().top : null;
  }

  _putBack() {
    const { kept, inner, field, top } = this._place;
    for (const [el, y] of kept) if (Math.abs(el.scrollTop - y) > 1) el.scrollTop = y;
    for (const [key, x, y] of inner) {
      const el = this.shadowRoot.querySelector(`[data-keep-scroll="${key}"]`);
      if (el) {
        el.scrollLeft = x;
        el.scrollTop = y;
      }
    }
    // Hvis kortet alligevel er rykket (fx fordi Home Assistant scroller et andet sted), så
    // ret det, så det, man kiggede på, bliver stående.
    const now = field === null ? null : this._anchorTop();
    const moved = now === null ? this.getBoundingClientRect().top - top : now - field;
    if (Math.abs(moved) > 1 && kept.length) kept[0][0].scrollTop += moved;
  }

  _renderInner() {
    if (!this._hass || !this._config) return;
    const active = this.shadowRoot.activeElement;
    if (this._drag && this._drag.moving) {
      this._pendingRender = true;
      return;
    }
    if (active && /^(INPUT|TEXTAREA|SELECT)$/.test(active.tagName)) {
      this._pendingRender = true;
      return;
    }
    this._pendingRender = false;
    this._drawnDay = this._todayIso();
    const t = this.t;
    const ids = this._ids();
    const menu = ids.menu && this._hass.states[ids.menu];
    if (!menu) {
      this.shadowRoot.innerHTML = `<style>${STYLE}${LOOK_CSS}</style><ha-card><div class="body"><div class="error">${esc(t.missing)}</div></div></ha-card>`;
      return;
    }
    const a = menu.attributes;
    const dinners = a.dinners || [];
    const price = ids.price && this._hass.states[ids.price];
    const todo = ids.todo && this._hass.states[ids.todo];
    const generating = !!a.generating;
    const dealCount = dinners.reduce((sum, d) => sum + (d.on_offer || []).length, 0);
    const total = price ? Number(price.state) : null;
    const first = dinners[Math.floor(dinners.length / 2)]; // midt i menuen: den første kan være fra ugen før
    const clock = a.started_at
      ? ` <span data-elapsed="${esc(a.started_at)}">${esc(this._dur(this._elapsed(a.started_at)))}</span>`
      : "";
    const took = a.duration_seconds != null ? ` · ${t.took} ${this._dur(a.duration_seconds)}` : "";
    const prefsA = a.preferences || {};
    const chef = prefsA.chef_name || t.chefDefault;
    const sub = generating
      ? `${esc(chef)} ${esc(t.inKitchen)}…${clock}`
      : first
        ? `${esc(`${t.week} ${this._weekNumber(first.date)} · ${dinners.length} ${this._dinnerWord(dinners.length)}`)}<span class="took">${esc(took)}</span>`
        : esc(t.empty.split(".")[0]);
    const wall = this._config.view === "wall";
    this._timer((generating && !!a.started_at) || !!(a.timers || []).length || wall);
    const prefs = a.preferences || {};

    const chips = [];
    const people = a.household || [];
    const adults = people.filter((p) => p.adult).length;
    const kids = people.length - adults;
    if (people.length) {
      chips.push(`<span class="chip">${esc(this._people(adults, kids, " · "))}</span>`);
    }
    for (const diet of prefs.diets || []) chips.push(`<span class="chip green">${esc(t.diet[diet] || diet)}</span>`);
    if (prefs.saving) chips.push(`<span class="chip orange">${esc(t.saving)}${prefs.pool_factor > 2 ? " ×" + prefs.pool_factor : ""}</span>`);
    if (prefs.max_stores > 0) {
      const label = prefs.max_stores === 1 ? t.oneStore : t.maxStores.replace("{n}", prefs.max_stores);
      chips.push(`<span class="chip">${esc(label)}</span>`);
    }
    for (const store of prefs.favorite_stores || []) chips.push(`<span class="chip green">${esc(t.favorite)}: ${esc(store)}</span>`);

    const gone = a.removed_dish && new Date(a.removed_dish.until) > new Date() ? a.removed_dish : null;
    const undo = gone
      ? `<div class="note undo">🗑️ ${esc(t.droppedLine.replace("{dish}", gone.dish).replace("{day}", gone.weekday))} <button class="link" data-act="dish-undo" data-date="${esc(gone.date)}" ${this._busy ? "disabled" : ""}>${esc(t.dropUndo)}</button></div>`
      : "";
    const notes = undo + (a.notes || []).map((n) => `<div class="${String(n).startsWith("⚠️") ? "error" : "note"}">${esc(n)}</div>`).join("");
    const error = a.last_error ? `<div class="error">${esc(a.last_error)}</div>` : "";
    const today = this._todayIso();

    // Er en af dagene væk (fx fordi der kom en ny menu), kan der ikke byttes med den mere.
    const has = (iso) => dinners.some((d) => d.date === iso);
    if (this._confirmMove && !(has(this._confirmMove.from) && has(this._confirmMove.to))) this._confirmMove = null;
    if (this._moveFrom && !has(this._moveFrom)) this._moveFrom = null;
    for (const iso of [...this._picked]) if (!has(iso)) this._picked.delete(iso);

    const outs = (a.eating_out || []).filter((o) => !dinners.some((d) => d.date === o.date));
    const days = [...dinners.map((d) => ({ date: d.date, html: this._day(d, today) })), ...outs.map((o) => ({ date: o.date, html: this._outDay(o) })), ...(a.extras || []).map((x) => ({ date: x.date, html: this._extraTile(x) }))]
      .sort((x, y) => (x.date < y.date ? -1 : x.date > y.date ? 1 : 0))
      .map((x) => x.html)
      .join("");
    const empty = dinners.length || (a.extras || []).length || generating ? ""
      : prefs.new_here ? this._firstSteps(prefs, (ids.pantry && this._hass.states[ids.pantry] && this._hass.states[ids.pantry].attributes.items || []).length)
      : `<div class="empty">${esc(t.empty)}</div>`;
    const moveBar = this._confirmMove
      ? ""
      : this._moveFrom
      ? `<div class="movebar">${this._icon("swap-vertical")}<span>${esc(t.moveHint)}</span><button class="link" data-act="move-cancel">${esc(t.cancel)}</button></div>`
      : "";
    const fridgeOpen = this._fridgeOpen;
    const fridgeBtn = `<button class="link" data-act="fridge-open">${this._icon("fridge-outline")}${esc(t.fridge)}${a.fridge && !fridgeOpen ? " •" : ""}</button>`;
    const h = this.h;
    const parties = Object.keys(a.parties || {}).length;
    // Ældre udgaver af integrationen har ikke handlingerne
    const homeBtns = prefs.helpers ? `${a.guest_cards && this._config.show_pantry !== false ? `<button class="link" data-act="hm-open" data-key="useup" aria-expanded="${this._homeOpen === "useup"}">♻️ ${esc(h.useUp)}</button> ` : ""}<button class="link" data-act="hm-open" data-key="lunch" aria-expanded="${this._homeOpen === "lunch"}">🥪 ${esc(h.lunch)}</button> <button class="link" data-act="hm-open" data-key="party" aria-expanded="${this._homeOpen === "party"}">🎉 ${esc(h.party)}${parties ? " •" : ""}</button>${a.saved_weeks ? ` <button class="link" data-act="hm-open" data-key="weeks" aria-expanded="${this._homeOpen === "weeks"}">⭐ ${esc(h.weeks)}${a.saved_weeks.some((w) => w.tip) ? " 🏷️" : ""}</button>` : ""}${(a.week_nutrition || []).length ? ` <button class="link" data-act="hm-open" data-key="food" aria-expanded="${this._homeOpen === "food"}">🥗 ${esc(h.food)}</button>` : ""}` : "";
    const homePanel = !prefs.helpers ? "" : this._homeOpen === "lunch" ? this._lunchPanel(prefs, generating) : this._homeOpen === "party" ? this._partyPanel(a, generating) : this._homeOpen === "weeks" ? this._weeksPanel(a, generating) : this._homeOpen === "food" ? this._foodPanel(a) : this._homeOpen === "useup" ? this._useUpPanel(dinners, prefs, today, generating) : "";
    const fridge = (fridgeOpen ? this._fridgePanel(a.fridge, generating) : "") + homePanel;
    const tools = dinners.length
      ? `${moveBar}<div class="tools"><span title="${esc(t.dragHint)}">${esc(t.dinners)}</span>
           <span>${this._easyTarget(dinners, today) ? `<button class="link" data-act="easy" data-date="${esc(this._easyTarget(dinners, today))}" ${this._busy ? "disabled" : ""}>${this._icon("lightning-bolt-outline")}${esc(t.easyToday)}</button>` : ""}
           ${fridgeBtn}${homeBtns}
           <button class="link" data-act="history-open">${this._icon("history")}${esc(t.history)}</button>
           <button class="link" data-act="select">${esc(this._selecting ? t.cancel : t.swapMany)}</button></span></div>`
      : `<div class="tools"><span></span><span>${fridgeBtn} ${homeBtns} <button class="link" data-act="history-open">${this._icon("history")}${esc(t.history)}</button></span></div>`;
    const bar = this._selecting
      ? `<div class="bar"><input data-wish="__many" placeholder="${esc(t.wishPlaceholder)}" value="${esc(this._wish.__many || "")}">
           <button class="btn orange" data-act="swap-selected" ${this._picked.size && !this._busy ? "" : "disabled"}>${esc(t.swapSelected)} (${this._picked.size})</button></div>`
      : "";

    const makeLabel = generating
      ? (this._armStop ? t.confirmStop : t.stop)
      : dinners.length ? t.newMenu : t.makeMenu;
    const makeIcon = generating ? (this._armStop ? this._icon("stop") : `<span class="spin"></span>`) : this._icon("auto-fix");
    const progress = generating
      ? `<div class="progress"><i></i></div><div class="progress-text"><span data-progress>${esc(a.progress || t.making)}</span>…${clock}</div><div class="progress-text" data-pct>${esc(pctText(a.progress_view, t, (s) => roundDur(s, this._lang() === "da")))}</div>`
      : "";

    const pantryState = ids.pantry && this._hass.states[ids.pantry];
    const pantryCount = pantryState ? (pantryState.attributes.items || []).length : 0;
    const shopOn = this._config.show_shopping !== false;
    const pantryOn = this._config.show_pantry !== false && !!pantryState;
    const economyState = ids.economy && this._hass.states[ids.economy];
    const moneyOn = this._config.show_economy !== false && !!economyState;
    const fixed = ["menu", "today", "shopping", "pantry", "economy", "recipes"].includes(this._config.view) ? this._config.view : null;
    const bookOn = this._config.show_recipes !== false;
    const simple = this._simple();
    const shown = simple ? { today: true, shopping: shopOn, pantry: pantryOn } : { menu: true, shopping: shopOn, pantry: pantryOn, economy: moneyOn, recipes: bookOn };
    const order = (simple ? SIMPLE_TABS : this._tabOrder()).filter((key) => shown[key]);
    let tab = fixed || this._tab || order[0];
    if (shown[tab] === false && !(fixed && tab === "recipes")) tab = "menu";
    const openItems = todo ? Number(todo.state) : NaN;
    if (simple && !SIMPLE_TABS.includes(tab)) tab = "today";
    const tabBtn = (key, icon, label, count) =>
      `<button class="${tab === key ? "on" : ""}" data-act="tab" data-tab="${key}">${this._icon(icon)}${esc(label)}${
        count !== null && !Number.isNaN(count) ? `<span class="count">${count}</span>` : ""}</button>`;
    const extras = a.extras || [];
    const counts = { menu: dinners.length, shopping: openItems, pantry: pantryCount, economy: null, recipes: null, today: null };
    const tabs = fixed || order.length < 2
      ? ""
      : `<div class="tabs ${order.length > 4 ? "many" : ""}">${order.map((key) => tabBtn(key, TAB_ICONS[key], this._tabLabel(key), counts[key])).join("")}</div>`;
    const shopping = this._lists(price);
    const shop = tab === "shopping" && (dinners.length || extras.length || total || shopping.length) ? this._shop(price, todo, pantryState) : tab === "shopping" ? `<div class="shop">${this._offBar()}${this._quickAdd()}${simple ? "" : this._storePrefs()}</div>` : "";
    const pantry = tab === "pantry" ? this._pantry(pantryState) : "";
    const money = tab === "economy" && moneyOn ? this._money(economyState) : "";
    const book = tab === "recipes" ? this._bookView(prefs, dinners) : "";
    const levels = ["none", "mild", "medium", "hot"].concat(prefs.spice === "very_hot" ? ["very_hot"] : []);
    const chili = `<div class="chili">🌶️ ${esc(t.chili)}:${levels
      .map((l) => `<button class="${(prefs.spice || "none") === l ? "on" : ""}" data-act="chili" data-level="${l}" ${this._busy ? "disabled" : ""}>${esc(t.chiliLevels[l])}</button>`)
      .join("")}</div>`;
    const seasonLevel = prefs.seasoning || "normal";
    const seasoning = `<div class="chili season">🧂 ${esc(t.seasoning)}:${["light", "normal", "rich", "bold"]
      .map((l) => `<button class="${seasonLevel === l ? "on" : ""}" data-act="seasoning" data-level="${l}" ${this._busy ? "disabled" : ""}>${esc(t.seasoningLevels[l])}</button>`)
      .join("")}</div>`;
    const menuPart = tab === "today"
      ? `${simple && prefs.new_here ? empty : ""}${error}${this._approveBar(a)}${this._todayView(dinners, today)}${extras.filter((x) => x.date === today).map((x) => this._extraTile(x)).join("")}`
      : tab === "menu" && this._historyOpen ? this._historyView() : tab === "menu" ? `${prefs.new_here ? empty : ""}${chips.length ? `<div class="chips">${chips.join("")}</div>` : ""}${chili}${seasoning}${this._prefsPanel(prefs)}${error}${this._approveBar(a)}${notes ? `<div class="notes">${notes}</div>` : ""}${prefs.new_here ? "" : empty}${dinners.length ? this._sayBox() : ""}${tools}${fridge}<div class="days">${days}</div>${bar}${dinners.length ? this._tellBox() : ""}` : "";
    const toast = this._toast ? `<div class="toast ${this._toast.bad ? "bad" : ""}">${esc(this._toast.text)}</div>` : "";

    const theme = this._colors();
    if (wall) {
      this.shadowRoot.innerHTML = `<style>${STYLE}${LOOK_CSS}</style><ha-card style="--mm-a:${theme.a};--mm-b:${theme.b};--mm-on:${theme.text};--mm-on-a:${theme.onA};--mm-on-b:${theme.onB}">${this._wall(a, today)}</ha-card>`;
      this._bind();
      return;
    }
    const palette = this._paletteOpen ? this._palette() + (fixed || simple || order.length < 2 ? "" : this._orderPanel(order)) : "";
    // Den enkle visning viser kun knappen, når der ikke er flere retter tilbage
    const makeBtn = simple && !generating && dinners.some((d) => d.date >= today) ? "" : `<button class="make ${this._armStop ? "arm" : ""}" data-act="${generating ? "stop" : "make"}">${makeIcon}${esc(makeLabel)}</button>`;
    const viewLink = fixed || this._config.view === "simple" ? "" : `<div class="viewlink"><button class="link" data-act="simple">${esc(simple ? this.m.full : `👌 ${this.m.simple}`)}</button></div>`;
    this.shadowRoot.innerHTML = `<style>${STYLE}${LOOK_CSS}</style>
      <ha-card style="--mm-a:${theme.a};--mm-b:${theme.b};--mm-on:${theme.text};--mm-title:${theme.title};--mm-title-2:${theme.title2};--mm-on-a:${theme.onA};--mm-on-b:${theme.onB}">
        <div class="hero ${theme.mono ? "mono" : ""}">
          <div class="top">
            ${LOGO}
            <div class="name"><h2><span>${this._titleHtml()}</span>${this._versionBadge(prefs.version)}</h2><div class="sub">${sub}</div></div>
            ${PLANNER ? `<button class="paint" data-act="planner" aria-label="${this._lang() === "da" ? "Køkkenpilot" : "Kitchen pilot"}">⏱️</button>` : ""}
            ${HUB ? `<button class="paint" data-act="hub" title="${esc(this.m.hub)}" aria-label="${esc(this.m.hub)}">✨</button>` : ""}
            ${this._config.show_palette === false ? "" : `<button class="paint" data-act="palette" title="${esc(t.colors)}" aria-label="${esc(t.colors)}">${this._icon("palette-outline")}</button>`}
            ${makeBtn}
          </div>
          ${simple ? "" : `<div class="stats">
            <div class="stat"><b>${dinners.length}</b><span>${esc(this._dinnerWord(dinners.length))}</span></div>
            <div class="stat"><b>${esc(this._fmtPrice(total))}</b><span>${esc(t.price)}</span></div>
            <div class="stat"><b>${dealCount}</b><span>${esc(t.deals)}</span></div>
            <div class="stat ${pantryOn ? "click" : ""}" ${pantryOn ? 'data-act="tab" data-tab="pantry"' : ""}><b>${pantryCount}</b><span>${esc(t.tabPantry)}</span></div>
          </div>`}
          ${progress}${palette}
        </div>
        <div class="body">
          ${this._askStart && !generating ? this._startPanel(dinners, prefs, today) : ""}${this._timersBar(a.timers)}${tabs}${menuPart}${shop}${pantry}${money}${book}${viewLink}${toast}
        </div>
      </ha-card>`;
    this._bind();
    if (generating) this._tick();
  }

  _monday(iso) {
    const d = new Date(`${iso}T12:00:00`);
    d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
    const p = (v) => String(v).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  _shiftDays(iso, days) {
    const d = new Date(`${iso}T12:00:00`);
    d.setDate(d.getDate() + days);
    const p = (v) => String(v).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  async _loadHistory(monday, force = false) {
    const known = this._histCache[monday];
    if (!force && known && !known.error) {
      this._render(); // ugen er hentet før: vis den med det samme
      return;
    }
    this._histLoading = monday;
    this._render();
    try {
      const res = await this._menu("get_history", { start_date: monday, end_date: this._shiftDays(monday, 6) }, true);
      this._histCache[monday] = (res && res.response) || { days: [] };
    } catch (err) {
      this._histCache[monday] = { days: [], error: (err && err.message) || String(err) };
    } finally {
      if (this._histLoading === monday) this._histLoading = null;
      this._render();
    }
  }

  _historyView() {
    const t = this.t;
    const thisMonday = this._monday(this._todayIso());
    const monday = this._histWeek || thisMonday;
    const data = this._histCache[monday];
    const sunday = this._shiftDays(monday, 6);
    const from = this._fmtDate(monday);
    const to = this._fmtDate(sunday);
    const oldest = data && data.oldest ? this._monday(data.oldest) : null;
    const canBack = !data || !oldest || monday > oldest;
    const canFwd = monday < thisMonday;
    const keep = (data && data.keep_days) || 365;
    const keepOpts = [90, 182, 365, 730]
      .map((d) => `<option value="${d}" ${d === keep ? "selected" : ""}>${esc(t.keep[d])}</option>`)
      .join("");
    let body;
    if (!data || this._histLoading === monday) body = `<div class="empty">${esc(t.loading)}…</div>`;
    else if (data.error) body = `<div class="error">${esc(data.error)}</div>`;
    else if (!data.days.length) body = `<div class="empty">${esc(t.historyEmpty)}</div>`;
    else body = `<div class="days">${data.days.map((d) => this._historyDay(d)).join("")}</div>`;
    const spent = data && !data.error
      ? data.days.reduce((sum, d) => sum + (d.meal_cost != null ? Number(d.meal_cost) : d.estimated_cost != null ? Number(d.estimated_cost) : 0), 0)
      : 0;
    const cooked = data && !data.error ? data.days.filter((d) => d.status === "cooked").length : 0;
    return `<div class="hist">
        <div class="tools"><button class="link" data-act="history-close">${this._icon("arrow-left")}${esc(t.historyBack)}</button>
          <label class="keep">${esc(t.keepLabel)} <select data-select="history-days" ${this._busy ? "disabled" : ""}>${keepOpts}</select></label></div>
        <div class="weeknav">
          <button class="btn" data-act="history-prev" ${canBack ? "" : "disabled"} aria-label="${esc(t.prevWeek)}">${this._icon("chevron-left")}</button>
          <div><b>${esc(t.week)} ${this._weekNumber(monday)}</b><small>${from.day}. ${esc(from.month)} – ${to.day}. ${esc(to.month)}${monday === thisMonday ? ` · ${esc(t.thisWeekShort)}` : ""}</small></div>
          <button class="btn" data-act="history-next" ${canFwd ? "" : "disabled"} aria-label="${esc(t.nextWeek)}">${this._icon("chevron-right")}</button>
        </div>
        ${data && !data.error && data.days.length ? `<div class="chips"><span class="chip">${data.days.length} ${esc(this._dinnerWord(data.days.length))}</span><span class="chip green">${cooked} ${esc(t.cookedShort)}</span>${spent ? `<span class="chip orange">${esc(t.cost)} ${esc(this._fmtPrice(spent))}</span>` : ""}</div>` : ""}
        ${body}
      </div>`;
  }

  _historyDay(d) {
    const t = this.t;
    const date = this._fmtDate(d.day);
    const open = this._histOpenDay === d.day;
    const verdict = { hit: "👍", fine: "🙂", dislike: "👎" }[d.verdict] || "";
    const status = d.status === "cooked" ? `<span class="pill ok">✓ ${esc(t.cooked)}</span>` : d.status === "skipped" ? `<span class="pill">${esc(t.skipped)}</span>` : "";
    const cost = d.meal_cost != null ? `<span class="pill">${esc(this._fmtPrice(d.meal_cost))}</span>` : d.estimated_cost != null ? `<span class="pill">${esc(t.cost)} ${esc(this._fmtPrice(d.estimated_cost))}</span>` : "";
    const dish = d.leftovers_from ? `${d.dish} · ${t.leftoversShort}` : d.dish;
    const detail = open
      ? `<div class="detail">${d.description ? `<p>${esc(d.description)}</p>` : ""}
          ${(d.ingredients || []).length ? `<h4>${esc(t.ingredients)}</h4><ul class="ing">${d.ingredients.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}
          ${(d.steps || []).length ? `<h4>${esc(t.steps)}</h4><ol class="steps">${d.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
          ${d.source === "names" ? `<p class="sub">${esc(t.historyNamesOnly)}</p>` : ""}
          ${d.leftovers_from ? "" : `<div class="acts"><button class="btn primary" data-act="again" data-name="${esc(d.dish)}" ${this._busy ? "disabled" : ""}>${this._icon("repeat")}${esc(t.again)}</button></div>`}
        </div>`
      : "";
    return `<div class="day hday ${open ? "open" : ""}">
        <button class="row" data-act="history-day" data-date="${esc(d.day)}" aria-expanded="${open}">
          <span class="date"><b>${esc(date.weekday)}</b><span>${date.day}</span></span>
          <span class="info"><span class="name">${esc(dish)} ${verdict}</span><span class="pills">${d.minutes ? `<span class="pill">${d.minutes} min</span>` : ""}${status}${cost}</span></span>
        </button>${detail}</div>`;
  }

  _loadTheme() {
    // Gemt på skærmen: et farvesæt ("forest") eller egne farver ({"a": "#…", "b": "#…", "text": "auto"}).
    try {
      const raw = window.localStorage && window.localStorage.getItem(THEME_KEY);
      if (!raw) return null;
      if (THEMES[raw]) return { key: raw };
      const data = JSON.parse(raw);
      if (data && HEX_RE.test(data.a || "") && HEX_RE.test(data.b || "")) {
        const text = data.text === "auto" || HEX_RE.test(data.text || "") ? data.text : "auto";
        const title = HEX_RE.test(data.title || "") ? data.title : "auto";
        const title2 = HEX_RE.test(data.title2 || "") ? data.title2 : "auto";
        return { key: "custom", a: data.a, b: data.b, text, title, title2 };
      }
    } catch (err) {
      /* ødelagt eller utilgængelig: brug standardfarverne */
    }
    return null;
  }

  // Fanernes rækkefølge: valgt på skærmen, ellers kortets egen (tabs: [shopping, menu]).
  _loadOrder() {
    try {
      const data = JSON.parse((window.localStorage && window.localStorage.getItem(ORDER_KEY)) || "null");
      return Array.isArray(data) ? tabList(data) : null;
    } catch (err) {
      return null; // ødelagt eller utilgængelig: brug den almindelige rækkefølge
    }
  }

  _saveOrder(order) {
    this._order = order;
    try {
      if (!window.localStorage) return;
      if (order) window.localStorage.setItem(ORDER_KEY, JSON.stringify(order));
      else window.localStorage.removeItem(ORDER_KEY);
    } catch (err) {
      /* fx privat vindue: rækkefølgen gælder så kun, til siden genindlæses */
    }
  }

  _loadSimple() {
    try {
      return window.localStorage.getItem(SIMPLE_KEY) === "1";
    } catch (err) {
      return false;
    }
  }

  /** Kun aftensmaden, indkøbslisten og lageret. Vælges på hver skærm eller med view: simple. */
  _simple() {
    const view = this._config.view;
    return view === "simple" || (!view && this._simpleOn);
  }

  // --- indkøbslisten uden forbindelse -------------------------------------------------------

  _offline() {
    return !!this._hass && this._hass.connected === false;
  }

  /** Listerne, som de er lige nu: også de krydser og varer, der ikke er sendt endnu. */
  _lists(price) {
    let lists = price && price.attributes.lists;
    if (!OUT) return lists || [];
    if (lists) {
      if (lists !== this._keptLists) OUT.keep(this._keptLists = lists);
    } else if (this._offline() || !price || price.state === "unavailable") lists = OUT.kept();
    return OUT.over(lists || [], this.t.shopping);
  }

  _offBar() {
    if (!this._offline() || !OUT) return "";
    const n = OUT.rows().length;
    const wait = n === 1 ? this.m.offWait1 : n ? this.m.offWait.replace("{n}", n) : "";
    return `<div class="offbar" role="status">${esc(this.m.off)}${wait ? ` <b>${esc(wait)}</b>` : ""}</div>`;
  }

  /** Send det, der venter. Sker af sig selv, når forbindelsen er tilbage. */
  async _flush() {
    if (!OUT || !this._hass || this._offline() || !OUT.rows().length) return;
    const waited = this._waited;
    const todoId = this._ids().todo;
    const got = await OUT.send((row) => {
      if (row.kind === "add") return this._menu("add_shopping_item", { item: row.text, store: row.store });
      return this._hass.callService("todo", "update_item", { entity_id: todoId, item: row.key, status: row.done ? "completed" : "needs_action" });
    });
    if (!got) return; // et andet kort på siden er i gang
    if (got.failed.length) this._say(`${this.t.failed}: ${(got.failed[0].err && got.failed[0].err.message) || got.failed[0].err}`, true);
    else if (got.lost) this._waited = true;
    else if (waited) this._say(this.m.offSent);
    if (!got.lost) this._waited = false;
    this._render();
  }

  async _addItem(text, store) {
    const key = `add:${store}`;
    const later = () => {
      OUT.add(text, store);
      this._waited = true;
      this._say(this.m.offKept);
    };
    if (OUT && this._offline()) return later();
    this._busy = true;
    this._render();
    try {
      await this._menu("add_shopping_item", { item: text, store });
      this._say(this.t.itemAdded);
    } catch (err) {
      if (OUT && OFF.lost(err)) later();
      else {
        if (!this._in[key]) this._in[key] = text;
        this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
      }
    } finally {
      this._busy = false;
      this._render();
    }
  }

  // --- del en opskrift ----------------------------------------------------------------------

  async _shareOpen(name) {
    if (this._busy) return;
    this._busy = true;
    this._render();
    try {
      const got = await this._service("share_recipe", { name });
      this._rb = { ...this._rb, share: { ...got, link: 0 } };
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _sharePanel(s) {
    const m = this.m;
    const link = s.links[s.link];
    let code = "";
    try {
      if (link && QR) code = QR.qrSvg(link.url, esc(m.shareQr));
    } catch (err) {
      /* adressen er for lang til en kode: linket er der stadig */
    }
    const pick = s.links.length > 1
      ? `<div class="seg" role="group">${s.links.map((x, i) => `<button class="${i === s.link ? "on" : ""}" data-act="rb-share-link" data-i="${i}" aria-pressed="${i === s.link}">${esc(x.kind === "internal" ? m.shareIn : m.shareOut)}</button>`).join("")}</div>`
      : "";
    return `<div class="panel share"><h4 style="margin-top:0">🔗 ${esc(m.shareTitle)}</h4>
        ${link ? `${pick}${code ? `<div class="qr">${code}</div>` : ""}<p>${esc(link.kind === "internal" ? m.shareWifi : m.shareAny)} ${esc(m.shareHint)}</p>` : `<p>${esc(m.shareNoLink)}</p>`}
        <div class="acts"><button class="btn primary" data-act="rb-share-send">${this._icon("share-variant-outline")}${esc(m.shareSend)}</button>
        ${link ? `<button class="btn" data-act="rb-share-copy">${this._icon("content-copy")}${esc(m.shareCopy)}</button><button class="btn" data-act="rb-share-stop">${esc(m.shareStop)}</button>` : ""}
        <button class="link" data-act="rb-share-close">${esc(this.h.close)}</button></div></div>`;
  }

  async _copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (err) {
      // Uden https er der ingen udklipsholder, så teksten markeres og kopieres på den gamle måde
      const box = document.createElement("textarea");
      box.value = text;
      box.style.cssText = "position:fixed;opacity:0";
      document.body.append(box);
      box.select();
      const ok = document.execCommand("copy");
      box.remove();
      return ok;
    }
  }

  async _shareSend(s) {
    const link = s.links.find((x) => x.kind === "external");
    const text = link ? `${s.text}\n\n${link.url}` : s.text;
    if (navigator.share) {
      try {
        await navigator.share({ title: s.name, text });
        return;
      } catch (err) {
        if (err && err.name === "AbortError") return; // man fortrød selv
      }
    }
    if (await this._copy(text)) this._say(this.m.shareCopied);
    else this._say(this.t.failed, true);
  }

  _tabOrder() {
    return this._order || tabList(this._config && this._config.tabs);
  }

  _tabLabel(key) {
    const t = this.t;
    return { today: this.m.tonight, menu: t.tabMenu, shopping: t.tabShop, pantry: t.tabPantry, economy: t.tabMoney, recipes: t.tabBook }[key];
  }

  /** Byt fanen med den synlige nabo. Skjulte faner bliver, hvor de er. */
  _moveTab(key, step) {
    const visible = [...this.shadowRoot.querySelectorAll("[data-order]")].map((x) => x.dataset.order);
    const other = visible[visible.indexOf(key) + step];
    if (!other) return;
    if (!this._tab) this._tab = visible[0]; // bliv på den fane, man ser nu
    const order = [...this._tabOrder()];
    const [a, b] = [order.indexOf(key), order.indexOf(other)];
    [order[a], order[b]] = [order[b], order[a]];
    this._saveOrder(order);
    this._render();
    // Så man kan trykke flere gange, også med tastaturet.
    const row = this.shadowRoot.querySelector(`[data-order="${key}"]`);
    const next = row && (row.querySelector(`button[data-step="${step}"]:not([disabled])`) || row.querySelector("button:not([disabled])"));
    if (next) next.focus();
  }

  _orderPanel(order) {
    const t = this.t;
    const rows = order
      .map((key, i) => {
        const label = this._tabLabel(key);
        const btn = (step, arrow, text, off) => `<button data-act="tab-move" data-tab="${key}" data-step="${step}" aria-label="${esc(text.replace("{tab}", label))}" title="${esc(text.replace("{tab}", label))}" ${off ? "disabled" : ""}>${arrow}</button>`;
        return `<div class="row" data-order="${key}"><span>${this._icon(TAB_ICONS[key])}${esc(label)}</span>${btn(-1, "←", t.tabLeft, i === 0)}${btn(1, "→", t.tabRight, i === order.length - 1)}</div>`;
      })
      .join("");
    return `<div class="taborder"><b>${esc(t.tabOrder)}</b><p>${esc(t.tabOrderHint)}</p>${rows}${this._order ? `<button class="reset" data-act="tab-reset">${esc(t.tabReset)}</button>` : ""}</div>`;
  }

  _saveTheme(theme) {
    this._theme = theme;
    try {
      if (!window.localStorage) return;
      const value = theme.key === "custom" ? JSON.stringify({ a: theme.a, b: theme.b, text: theme.text || "auto", title: theme.title || "auto", title2: theme.title2 || "auto" }) : theme.key;
      window.localStorage.setItem(THEME_KEY, value);
    } catch (err) {
      /* fx privat vindue: farven gælder så kun, til siden genindlæses */
    }
  }

  _lum(color) {
    // Relativ luminans (WCAG) for en hex-farve; null, hvis det ikke er en hex-farve.
    const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(color || "").trim());
    if (!m) return null;
    let hex = m[1];
    if (hex.length === 3) hex = hex.split("").map((x) => x + x).join("");
    const lin = (i) => {
      const v = parseInt(hex.slice(i, i + 2), 16) / 255;
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    };
    return 0.2126 * lin(0) + 0.7152 * lin(2) + 0.0722 * lin(4);
  }

  _contrast(x, y) {
    const a = this._lum(x);
    const b = this._lum(y);
    if (a === null || b === null) return 0;
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  }

  _onColor(a) {
    // Tekst, der kan læses på farven: hvid på mørke farver, næsten sort på lyse.
    const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(a || "").trim());
    if (!m) return "#ffffff";
    let hex = m[1];
    if (hex.length === 3) hex = hex.split("").map((x) => x + x).join("");
    const lin = (i) => {
      const v = parseInt(hex.slice(i, i + 2), 16) / 255;
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    };
    const lum = 0.2126 * lin(0) + 0.7152 * lin(2) + 0.0722 * lin(4);
    // Hvid, medmindre farven er så lys, at hvid tekst ikke kan læses (kontrast under 2,5).
    // Toppen bliver mørkere ind mod midten, så hvid står også godt på mellemtoner.
    return 1.05 / (lum + 0.05) >= 2.5 ? "#ffffff" : "#1b1b1b";
  }

  _colors() {
    // Kortets egen opsætning (theme, color, accent, text_color) går forud for det, der er valgt
    // på skærmen. Ellers et farvesæt eller egne farver fra paletten.
    const c = this._config || {};
    const ok = (v) => typeof v === "string" && COLOR_RE.test(v.trim()) && !/[;{}<>"]/.test(v);
    const stored = this._theme || {};
    const picked = (c.theme && THEMES[c.theme] && c.theme) || (stored.key && (THEMES[stored.key] || stored.key === "custom") ? stored.key : "");
    const key = picked || (this._shared ? "shared" : "forest"); // farven, der er valgt for alle Mate-apps
    const custom = key === "custom" && !c.theme;
    const base = key === "shared" ? { a: this._shared, b: this._shared, mono: true } : THEMES[key] || THEMES.forest;
    const a = ok(c.color) ? c.color.trim() : custom ? stored.a : base.a;
    const b = ok(c.accent) ? c.accent.trim() : custom ? stored.b : base.b;
    const wanted = ok(c.text_color) ? c.text_color.trim() : custom ? stored.text : "auto";
    const text = !wanted || wanted === "auto" ? this._onColor(a) : wanted;
    const wantedTitle = ok(c.title_color) ? c.title_color.trim() : custom ? stored.title : "auto";
    const title = !wantedTitle || wantedTitle === "auto" ? text : wantedTitle;
    const wanted2 = ok(c.title_color_2) ? c.title_color_2.trim() : custom ? stored.title2 : "auto";
    // "Mate": accentfarven, hvis den kan læses på hovedfarven, ellers en blanding med teksten.
    const title2 =
      wanted2 && wanted2 !== "auto"
        ? wanted2
        : this._contrast(b, a) >= 3
          ? b
          : `color-mix(in srgb, ${b} 45%, ${text})`;
    return { a, b, text, title, title2, onA: this._onColor(a), onB: this._onColor(b), mono: !custom && !!base.mono && !ok(c.accent), key: c.theme ? key : custom ? "custom" : key };
  }

  _palette() {
    const t = this.t;
    const lang = this._lang();
    const now = this._colors();
    const buttons = Object.entries(THEMES)
      .map(([key, th]) => {
        const fill = th.mono ? th.a : `linear-gradient(135deg, ${th.a} 0 50%, ${th.b} 50% 100%)`;
        const name = th[lang] || th.en;
        return `<button class="${now.key === key ? "on" : ""}" style="background:${fill}" data-act="theme" data-theme="${key}" title="${esc(name)}" aria-label="${esc(name)}"></button>`;
      })
      .join("");
    const hex = (v, fallback) => (HEX_RE.test(v || "") ? v : fallback);
    const stored = this._theme && this._theme.key === "custom" ? this._theme : null;
    const isAuto = (v) => !v || v === "auto";
    const autoText = !stored || (isAuto(stored.text) && isAuto(stored.title) && isAuto(stored.title2));
    const pick = (role, label, value) =>
      `<label class="pick"><input type="color" data-color="${role}" value="${esc(value)}" aria-label="${esc(label)}"><span>${esc(label)}</span></label>`;
    const locked = this._config && (this._config.theme || this._config.color || this._config.accent || this._config.text_color || this._config.title_color || this._config.title_color_2);
    return `<div class="palette"><span>${esc(t.colors)}:</span>${buttons}</div>
      <div class="palette custom ${now.key === "custom" ? "on" : ""}">
        <span>${esc(t.ownColors)}:</span>
        ${pick("a", t.colorMain, hex(now.a, "#1fae6a"))}
        ${pick("b", t.colorAccent, hex(now.b, "#ff8a1f"))}
        ${pick("text", t.colorText, hex(now.text, "#ffffff"))}
        ${pick("title", t.colorTitle, hex(now.title, "#ffffff"))}
        ${pick("title2", t.colorTitle2, hex(now.title2, hex(now.b, "#ff8a1f")))}
        <button class="auto ${autoText ? "on" : ""}" data-act="text-auto" title="${esc(t.colorAutoHint)}">${esc(t.colorAuto)}</button>
      </div>
      ${LOOK ? `<div class="palette"><button class="auto" data-act="look">🎨 ${esc(t.lookMore)}</button></div>` : ""}
      ${locked ? `<div class="palette"><small>${esc(t.colorsLocked)}</small></div>` : ""}`;
  }

  // Versionen, der kører. Er kortet et andet (gemt i appen), skal siden genindlæses.
  _versionBadge(running) {
    const t = this.t;
    if (running && running !== CARD_VERSION)
      return `<button class="ver old" data-act="reload" title="${esc(t.verOld.replace("{card}", CARD_VERSION).replace("{ha}", running))}">↻ ${esc(t.verReload)}</button>`;
    return `<span class="ver" title="MenuMate ${CARD_VERSION}"><i></i>v${CARD_VERSION}</span>`;
  }

  _titleHtml() {
    // Standardnavnet deles i to farver: "Menu" og "Mate". En egen titel står i én farve.
    const own = this._config && this._config.title;
    if (own) return esc(own);
    return `<span class="t1">Menu</span><span class="t2">Mate</span>`;
  }

  _setColor(role, value) {
    if (!HEX_RE.test(value || "")) return;
    const now = this._colors();
    const stored = this._theme && this._theme.key === "custom" ? this._theme : null;
    const theme = {
      key: "custom",
      a: HEX_RE.test(now.a) ? now.a : "#1fae6a",
      b: HEX_RE.test(now.b) ? now.b : "#ff8a1f",
      text: stored ? stored.text || "auto" : "auto",
      title: stored ? stored.title || "auto" : "auto",
      title2: stored ? stored.title2 || "auto" : "auto",
    };
    theme[role] = value;
    this._saveTheme(theme);
    this._render();
  }

  _money(state) {
    const t = this.t;
    const a = state.attributes || {};
    const spent = Number(state.state) || 0;
    const budget = a.budget != null ? Number(a.budget) : 0;
    const planned = Number(a.planned) || 0;
    const monthName = (() => {
      const [y, m] = String(a.month || "").split("-").map(Number);
      if (!y || !m) return "";
      return new Date(y, m - 1, 15).toLocaleDateString(this._lang() === "da" ? "da-DK" : "en-GB", { month: "long" });
    })();
    const parts = [];
    if (Number(a.actual) > 0) parts.push(t.actualPart.replace("{amount}", this._fmtPrice(a.actual)));
    if (Number(a.estimated) > 0) parts.push(t.estPart.replace("{amount}", this._fmtPrice(a.estimated)));
    let gauge = "";
    let kpis = "";
    let warn = "";
    if (budget > 0) {
      const over = spent > budget;
      const spentW = Math.min(100, (spent / budget) * 100);
      const planW = Math.max(0, Math.min(100 - spentW, (planned / budget) * 100));
      gauge = `<div class="gauge ${over ? "over" : ""}" role="img" aria-label="${esc(this._fmtPrice(spent))} / ${esc(this._fmtPrice(budget))}"><i class="spent" style="width:${spentW}%"></i><i class="plan" style="width:${planW}%"></i></div>`;
      const remaining = Number(a.remaining);
      kpis = `<div class="kpis">
          <div class="${remaining < 0 ? "bad" : "good"}"><b>${esc(this._fmtPrice(remaining))}</b><span>${esc(t.left)}</span></div>
          <div><b>${a.per_day_left != null ? esc(this._fmtPrice(Math.max(0, a.per_day_left))) : "–"}</b><span>${esc(t.perDayLeft)}</span></div>
          <div class="${Number(a.after_list) < 0 ? "bad" : ""}"><b>${esc(this._fmtPrice(a.after_list))}</b><span>${esc(t.afterList)}</span></div></div>`;
      if (a.status === "over") warn = `<div class="error">${esc(t.overBy.replace("{amount}", this._fmtPrice(-remaining)))}</div>`;
      else if (a.status === "tight") warn = `<div class="note">${esc(t.tight.replace("{amount}", this._fmtPrice(planned)))}</div>`;
    }
    const weeks = (a.weeks || [])
      .filter((w) => w.spent > 0 || w.meals > 0)
      .map((w) => {
        const from = this._fmtDate(w.from);
        const to = this._fmtDate(w.to);
        const src = w.source === "actual" || w.source === "both" ? `<span class="tag real">${esc(w.source === "both" ? t.sourceBoth : t.sourceActual)}</span>` : w.source === "estimated" ? `<span class="tag">${esc(t.sourceEst)}</span>` : "<span></span>";
        return `<span>${esc(t.week)} ${this._weekNumber(w.from)} <small>${from.day}.–${to.day}.</small></span>${src}<b>${esc(this._fmtPrice(w.spent))}</b>`;
      })
      .join("");
    const empty = !spent && !(a.meals || []).length && !(a.receipts || []).length ? `<p>${esc(t.noMoney)}</p>` : "";
    const receipts = (a.receipts || [])
      .map((r) => {
        const d = this._fmtDate(r.day);
        const info = [r.store, r.items ? (r.items === 1 ? t.receiptItem : t.receiptItems.replace("{n}", r.items)) : r.note].filter(Boolean).join(" · ");
        const edit = r.no_date || this._dateOpen === r.id;
        const when = edit
          ? `${r.no_date ? `<b class="nodate">⚠️ ${esc(t.noDate)}</b> ` : ""}<span class="datein"><input type="date" max="${this._todayIso()}" data-input="date:${esc(r.id)}" data-enter="receipt-date" data-id="${esc(r.id)}" aria-label="${esc(t.noDate)}" value="${esc(this._in[`date:${r.id}`] || (r.no_date ? "" : r.day))}"><button class="btn" data-act="receipt-date" data-id="${esc(r.id)}" ${this._busy ? "disabled" : ""}>${esc(t.dateSave)}</button></span>`
          : `<button class="link" data-act="receipt-date-open" data-id="${esc(r.id)}" title="${esc(t.dateEdit)}">${esc(d.weekday)} ${d.day}. ${esc(d.month)}</button>`;
        return `<div class="rrow"><span>${when}${r.id ? ` <button class="link lines" data-act="bon-lines" data-id="${esc(r.id)}" aria-expanded="${this._linesOpen === r.id}">${esc(info || t.lineOpen)}${r.unknown ? ` · ⚠️ ${r.unknown}` : ""} ${this._linesOpen === r.id ? "▴" : "▾"}</button>` : info ? ` <small>· ${esc(info)}</small>` : ""}</span><b>${esc(this._fmtPrice(r.amount))}</b>
          <button data-act="receipt-remove" data-id="${esc(r.id)}" title="${esc(t.receiptRemove)}" aria-label="${esc(t.receiptRemove)}">×</button></div>${this._linesOpen === r.id ? this._bonLines(r.id) : ""}`;
      })
      .join("");
    const meals = (a.meals || [])
      .slice()
      .reverse()
      .slice(0, 10)
      .map((m) => {
        const d = this._fmtDate(m.day);
        return `<div class="rrow"><span>${esc(m.dish)} <small>· ${esc(d.weekday)} ${d.day}.${m.estimated_share > 0.5 ? ` · ${esc(t.mealGuess)}` : ""}</small></span><b>${esc(this._fmtPrice(m.cost))}</b></div>`;
      })
      .join("");
    const mealHead = a.meal_count
      ? `<h3><span>${esc(t.meals)} · ${a.meal_count}</span><b>${esc(this._fmtPrice(a.meal_total))}</b></h3>${a.meal_per_portion != null ? `<p>${esc(this._fmtPrice(a.meal_per_portion))} ${esc(t.mealAvg)}</p>` : ""}`
      : "";
    const resetChecks = ["dishes", "prices", "economy"]
      .map((k) => `<label><input type="checkbox" data-reset="${k}" ${this._resetParts.has(k) ? "checked" : ""}> ${esc(t.resetParts[k])}</label>`)
      .join("");
    return `<div class="money">
        <div class="mbox">
          <h3><span>${esc(t.spentIn.replace("{month}", monthName))}</span><b>${esc(this._fmtPrice(spent))}${budget > 0 ? ` <small style="font-size:.8rem;font-weight:500">/ ${esc(this._fmtPrice(budget))}</small>` : ""}</b></h3>
          ${gauge}${kpis}
          ${parts.length ? `<p>${esc(parts.join(" · "))}${a.estimates ? ` <button class="link" data-act="check-run">${esc(t.estSee)}</button>` : ""}</p>` : ""}
          <p>${esc(t.thisWeek)}: <b>${esc(this._fmtPrice(a.week_spent))}</b></p>
          ${warn}${empty}
          ${weeks ? `<h4 style="margin:10px 0 6px;font-size:.85rem">${esc(t.weeks)}</h4><div class="wk">${weeks}</div>` : ""}
        </div>
        ${this._reportBox(a.week_report)}
        ${this._checkBox(a)}
        ${this._bought(state)}
        <div class="mbox">
          <h3><span>${esc(t.receipts)}</span></h3>
          <p>${esc(t.receiptHint)}</p>
          <div class="form">${this._input("receipt", t.receiptAmount, 'inputmode="decimal" data-enter="receipt-add"')}${this._storeSelect(a.stores || [])}
            <button class="btn primary" data-act="receipt-add" ${this._busy ? "disabled" : ""}>${this._icon("receipt-text-plus-outline")}${esc(t.receiptAdd)}</button>
            ${this._fileButton("camera-outline", this._bon.length ? t.receiptMore : t.receiptCamera, 'capture="environment"')}
            ${this._fileButton("image-multiple-outline", t.receiptPhoto, "multiple")}</div>
          ${this._bonTray()}
          <p>${esc(t.receiptPhotoHint)}</p>
          ${this._receiptJob(a.receipt_job)}
          ${receipts ? `<div class="rlist">${receipts}</div>` : ""}
          ${this._byStore(a.receipts_by_store || {})}
        </div>
        ${mealHead ? `<div class="mbox">${mealHead}<div class="rlist">${meals}</div></div>` : ""}
        <div class="mbox">
          <h3><span>${esc(t.budgetLabel)}</span><b style="font-size:1rem">${budget > 0 ? esc(this._fmtPrice(budget)) : esc(t.budgetOff)}</b></h3>
          <div class="form">${this._input("budget", t.budgetPlaceholder, 'inputmode="numeric" data-enter="budget-save"')}
            <button class="btn" data-act="budget-save" ${this._busy ? "disabled" : ""}>${esc(t.budgetSave)}</button></div>
        </div>
        <div class="mbox danger">
          <h3><span>${esc(t.resetTitle)}</span></h3>
          <p>${esc(t.resetHint)}</p>
          <div class="checks">${resetChecks}</div>
          <button class="btn ${this._armReset ? "red" : ""}" data-act="reset" ${this._resetParts.size && !this._busy ? "" : "disabled"}>${this._icon("restore")}${esc(this._armReset ? t.resetConfirm : t.resetGo)}</button>
        </div>
      </div>`;
  }

  // Passer kvitteringer, kryds, lager og liste sammen? Svaret kommer fra check_economy.
  _checkBox(a) {
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const c = this._check;
    const n = Number(a.to_check) || 0;
    const go = `<button class="btn ${c ? "" : "primary"}" data-act="check-run" ${off}>${this._icon("scale-balance")}${esc(c ? t.checkAgain : t.checkGo)}</button>`;
    let body = "";
    if (c && c.error) body = `<div class="error">${esc(c.error)}</div>`;
    else if (c && c.ok) body = `<div class="note">✅ ${esc(t.checkOk)}</div>`;
    else if (c) {
      const count = (f) => c.issues.filter(f).length;
      const all = (id, act, text, num, cls = "") => (num > 1 ? `<button class="btn ${cls}" data-act="check-fix" data-id="${id}" data-do="${act}" ${off}>${esc(text.replace("{n}", num))}</button>` : "");
      const est = count((i) => i.id.startsWith("estimate:"));
      const gone = count((i) => i.kind === "gone");
      const bulk = [
        all("safe", "", t.checkSafe, count((i) => i.safe)),
        all("estimate", "remove", this._checkArm ? t.checkAllEstSure : t.checkAllEst, est, this._checkArm ? "red" : ""),
        all("gone", "used", t.checkAllUsed, gone),
        all("gone", "back", t.checkAllBack, gone),
      ].join("");
      body = `${bulk ? `<div class="acts">${bulk}</div>` : ""}<div class="checks2">${c.issues
        .map((i) => `<div class="ck"><span>${esc(i.text)}</span>${i.actions.length ? `<div class="acts">${i.actions.map((x) => `<button class="btn" data-act="check-fix" data-id="${esc(i.id)}" data-do="${esc(x.key)}" ${off}>${esc(x.label)}</button>`).join("")}</div>` : ""}</div>`)
        .join("")}</div>`;
    }
    return `<div class="mbox" data-check><h3><span>⚖️ ${esc(t.checkTitle)}</span>${n ? `<small>${esc(n === 1 ? t.checkFoundOne : t.checkFound.replace("{n}", n))}</small>` : ""}</h3>
        <p>${esc(t.checkHint)}</p>${body}<div class="acts">${go}</div></div>`;
  }

  async _checkCall(service, data = {}) {
    if (this._busy) return;
    this._busy = true;
    this._checkArm = false;
    this._render();
    try {
      const res = await this._menu(service, data, true);
      this._check = (res && res.response) || null;
      if (service === "fix_economy") this._say(this.t.checkDone);
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._boughtData = null; // tallene under «Brugt og købt» kan være ændret
      this._render();
    }
  }

  async _dropDish(date, remove) {
    if (this._busy) return;
    this._busy = true;
    this._dropArm = null;
    this._render();
    try {
      const res = await this._menu("remove_dish", { date, remove }, true);
      const out = (res && res.response) || {};
      this._say(out.list_updated === false ? this.t.droppedStale : remove ? this.t.dropped : this.t.dropBack, out.list_updated === false);
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _receiptJob(job) {
    if (!job) return "";
    const busy = job.state === "reading" || job.state === "sorting";
    return `<div class="${job.state === "failed" ? "error" : "note"}" role="status">${busy ? `<span class="spin"></span> ` : job.state === "done" ? "✅ " : "⚠️ "}${esc(job.text)}</div>`;
  }

  // Den uge, måned eller det år, der vises: [første dag, sidste dag, overskrift, undertekst].
  _boughtRange() {
    const t = this.t;
    const mode = this._boughtMode || "month";
    const at = this._boughtAt || this._todayIso();
    const [y, m] = at.split("-").map(Number);
    const p = (v) => String(v).padStart(2, "0");
    if (mode === "week") {
      const first = this._monday(at);
      const last = this._shiftDays(first, 6);
      const a = this._fmtDate(first);
      const b = this._fmtDate(last);
      return [first, last, `${t.week} ${this._weekNumber(first)}`, `${a.day}. ${a.month} – ${b.day}. ${b.month} ${last.slice(0, 4)}`];
    }
    if (mode === "year") return [`${y}-01-01`, `${y}-12-31`, String(y), ""];
    const name = new Date(y, m - 1, 1, 12).toLocaleDateString(this._lang() === "da" ? "da-DK" : "en-GB", { month: "long" });
    return [`${y}-${p(m)}-01`, `${y}-${p(m)}-${p(new Date(y, m, 0).getDate())}`, name.charAt(0).toUpperCase() + name.slice(1), String(y)];
  }

  // Hentes først, når økonomien vises, og igen, når der er sket noget i den.
  async _loadBought(key, range) {
    this._boughtLoading = key;
    let data;
    try {
      const res = await this._menu("get_purchases", { start_date: range[0], end_date: range[1] }, true);
      data = (res && res.response) || {};
    } catch (err) {
      data = { error: (err && err.message) || String(err) };
    }
    if (this._boughtLoading !== key) return; // en nyere forespørgsel er i gang
    this._boughtLoading = null;
    this._boughtData = { key, data };
    this._render();
  }

  _dayMonth(iso) {
    const f = this._fmtDate(iso);
    return `${f.day}. ${f.month}`;
  }

  // De sidste måneder for én slags varer, og grænsen for den.
  _boughtMore(d, key, color) {
    const t = this.t;
    const months = d.months || [];
    const spent = (d.history || {})[key] || months.map(() => 0);
    const limit = (d.limits || {})[key];
    const top = Math.max(1, limit || 0, ...spent);
    const bars = months
      .map((m, i) => {
        const [y, n] = m.split("-").map(Number);
        const name = new Date(y, n - 1, 1, 12).toLocaleDateString(this._lang() === "da" ? "da-DK" : "en-GB", { month: "long" });
        return `<div class="srow"><span style="--c:${color}">${esc(name)}</span><i style="width:${Math.max(1, (spent[i] / top) * 100)}%;background:${color}"></i><b>${esc(this._fmtPrice(spent[i]))}</b></div>`;
      })
      .join("");
    const value = this._in.catlimit ?? (limit ? this._num(limit) : "");
    return `<div class="catmore"><small>${esc(t.historyTitle)}</small><div class="sbars">${bars}</div>
        <div class="form"><input data-input="catlimit" inputmode="decimal" data-enter="limit-save" data-key="${esc(key)}" placeholder="${esc(t.limitLabel)}" aria-label="${esc(t.limitLabel)}" value="${esc(value)}">
          <button class="btn" data-act="limit-save" data-key="${esc(key)}" ${this._busy ? "disabled" : ""}>${esc(t.limitSave)}</button></div></div>`;
  }

  _bought(state) {
    const t = this.t;
    const range = this._boughtRange();
    const key = [range[0], range[1], state.last_updated].join("|");
    if ((!this._boughtData || this._boughtData.key !== key) && this._boughtLoading !== key) this._loadBought(key, range);
    const [first, last, head, sub] = range;
    const mode = this._boughtMode || "month";
    const d = this._boughtData && this._boughtData.key === key ? this._boughtData.data : null;
    const oldest = this._boughtData && this._boughtData.data.oldest;
    const canBack = !oldest || first > oldest;
    const canFwd = last < this._todayIso();
    const nav = `<div class="seg" role="group">${["week", "month", "year"].map((k) => `<button class="${k === mode ? "on" : ""}" data-act="bought-mode" data-key="${k}" aria-pressed="${k === mode}">${esc(t.boughtModes[k])}</button>`).join("")}</div>
        <div class="weeknav">
          <button class="btn" data-act="bought-prev" ${canBack ? "" : "disabled"} aria-label="${esc(t.boughtPrev)}">${this._icon("chevron-left")}</button>
          <div><b>${esc(head)}</b><small>${esc(sub)}</small></div>
          <button class="btn" data-act="bought-next" ${canFwd ? "" : "disabled"} aria-label="${esc(t.boughtNext)}">${this._icon("chevron-right")}</button>
        </div>`;
    let body;
    if (!d) body = `<p>${esc(t.loading)}…</p>`;
    else if (d.error) body = `<div class="error">${esc(d.error)}</div>`;
    else if (!d.total && !Object.keys(d.limits || {}).length) body = `<p>${esc(t.boughtNone)}</p>`;
    else {
      // En grænse kan altid ses og rettes, også før der er købt noget
      const limits = d.limits || {};
      const shown = new Set(d.categories.map((c) => c.key));
      const all = [...d.categories, ...Object.keys(limits).filter((k) => !shown.has(k)).map((k) => ({ key: k, name: d.limit_names[k], total: 0, count: 0, items: [] }))];
      const top = Math.max(1, ...all.map((c) => c.total));
      const rows = all
        .map((c, i) => {
          const color = STORE_COLORS[i % STORE_COLORS.length];
          const open = this._boughtOpen === c.key;
          const items = open
            ? `<div class="rlist">${c.items.map((x) => `<div class="rrow"><span>${esc(x.name)} <small>${esc([x.amount, x.count > 1 ? t.boughtTimes.replace("{n}", x.count) : ""].filter(Boolean).join(" · "))}</small></span><b>${x.estimated ? "~" : ""}${esc(this._fmtPrice(x.total))}</b></div>`).join("")}</div>`
            : "";
          const limit = mode === "month" ? limits[c.key] : 0;
          const share = limit ? c.total / limit : c.total / top;
          const paint = limit && share >= 1 ? "var(--error-color, #c62828)" : color;
          const sum = limit ? `${share >= 1 ? "⚠️ " : ""}${t.limitOf.replace("{spent}", this._fmtPrice(c.total)).replace("{limit}", this._fmtPrice(limit))}` : this._fmtPrice(c.total);
          return `<button class="srow catrow" data-act="bought-open" data-key="${esc(c.key)}" aria-expanded="${open}"><span style="--c:${color}">${esc(c.name)} · ${c.count}</span><i style="width:${Math.max(2, Math.min(1, share) * 100)}%;background:${paint}"></i><b>${esc(sum)} ${open ? "▴" : "▾"}</b></button>${open ? items + this._boughtMore(d, c.key, color) : ""}`;
        })
        .join("");
      const rest = Math.abs(d.rest) >= 0.5 ? `<div class="rrow"><span>${esc(t.boughtRest)}</span><b>${esc(this._fmtPrice(d.rest))}</b></div>` : "";
      const stores = d.stores.length
        ? `<h4 style="margin:12px 0 6px;font-size:.85rem">${esc((d.store_count === 1 ? t.boughtStore : t.boughtStores).replace("{n}", d.store_count))} · ${esc(d.trips === 1 ? t.boughtTrip : t.boughtTrips.replace("{n}", d.trips))}</h4><div class="rlist">${d.stores
            .map((s) => {
              const dates = s.dates.map((x) => { const f = this._fmtDate(x); return `${f.day}. ${f.month}`; }).join(", ");
              return `<div class="rrow"><span>${esc(s.name || t.noStore)} <small>· ${esc(dates || t.noDate)}</small></span><b>${esc(this._fmtPrice(s.total))}</b></div>`;
            })
            .join("")}</div>`
        : "";
      const guess = d.total - d.actual;
      const how = guess < 0.5 ? t.boughtActual : d.actual < 0.5 ? t.boughtGuess : t.boughtMixed.replace("{actual}", this._fmtPrice(d.actual)).replace("{guess}", this._fmtPrice(guess));
      body = `<div class="bsum"><b>${esc(this._fmtPrice(d.total))}</b><small>${esc(how)}</small></div><div class="sbars">${rows}</div>${rest}${stores}`;
    }
    if (d && d.thrown && d.thrown.items.length) {
      const list = d.thrown.items.slice(0, 20).map((x) => `<div class="rrow"><span>${esc(x.name)} <small>${esc([x.text, this._dayMonth(x.day)].filter(Boolean).join(" · "))}</small></span><b>~${esc(this._fmtPrice(x.cost))}</b></div>`).join("");
      body += `<h4 style="margin:12px 0 6px;font-size:.85rem">🗑 ${esc(t.thrownTitle)} · ~${esc(this._fmtPrice(d.thrown.total))}</h4><div class="rlist">${list}</div><p>${esc(t.thrownHint)}</p>`;
    }
    return `<div class="mbox"><h3><span>🧺 ${esc(t.boughtTitle)}</span></h3>${nav}${body}</div>`;
  }

  _storeSelect(stores) {
    const t = this.t;
    const cur = this._receiptStore || "";
    const known = stores.includes(cur) || cur === "" || cur === "__other";
    const list = known ? stores : [cur, ...stores];
    const opts = [`<option value="" ${cur === "" ? "selected" : ""}>${esc(t.receiptNoStore)}</option>`]
      .concat(list.map((n) => `<option value="${esc(n)}" ${n === cur ? "selected" : ""}>${esc(n)}</option>`))
      .concat(`<option value="__other" ${cur === "__other" ? "selected" : ""}>${esc(t.receiptOther)}</option>`)
      .join("");
    const other = cur === "__other" ? this._input("receipt-store", t.receiptOtherName, 'data-enter="receipt-add"') : "";
    return `<select class="storesel" data-select="receipt-store" aria-label="${esc(t.receiptStore)}" ${this._busy ? "disabled" : ""}>${opts}</select>${other}`;
  }

  _byStore(map) {
    const entries = Object.entries(map);
    if (entries.length < 2 && !(entries.length === 1 && entries[0][0])) return "";
    const total = entries.reduce((sum, [, v]) => sum + Number(v || 0), 0) || 1;
    const rows = entries
      .map(([name, v], i) => {
        const color = STORE_COLORS[i % STORE_COLORS.length];
        return `<div class="srow"><span style="--c:${color}">${esc(name || this.t.noStore)}</span><i style="width:${Math.max(2, (Number(v) / total) * 100)}%;background:${color}"></i><b>${esc(this._fmtPrice(v))}</b></div>`;
      })
      .join("");
    return `<h4 style="margin:12px 0 6px;font-size:.85rem">${esc(this.t.byStore)}</h4><div class="sbars">${rows}</div>`;
  }

  _amount(text) {
    // "412,50", "412.50", "1.234,50 kr.", "3.400" -> 412.5 / 1234.5 / 3400
    let v = String(text || "").replace(/kr\.?|dkk/gi, "").replace(/\s/g, "");
    if (/^\d{1,3}(,\d{3})+$/.test(v)) v = v.replace(/,/g, ""); // "1,200" på engelsk
    else if (v.includes(",") && v.lastIndexOf(".") > v.indexOf(",")) v = v.replace(/,/g, "");
    else if (v.includes(",")) v = v.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(v)) v = v.replace(/\./g, "");
    const n = Number(v);
    return Number.isFinite(n) ? n : NaN;
  }

  _input(key, placeholder, extra = "") {
    return `<input data-input="${esc(key)}" placeholder="${esc(placeholder)}" value="${esc(this._in[key] || "")}" ${extra}>`;
  }

  // WattMate kan sige, om en langtidsret er billigere at starte før. Der spørges én gang i timen.
  _cheapOven(d) {
    if (!(this._prefs().helpers || {}).wattmate || (d.minutes || 0) < 120) return "";
    const key = `${d.date}|${d.dish}|${d.start_at}|${new Date().getHours()}`;
    this._oven = this._oven || {};
    if (!(key in this._oven)) {
      this._oven = { [key]: null };
      this._menu("cheap_oven", { date: d.date }, true)
        .then((res) => {
          this._oven[key] = (res && res.response) || null;
          if (this._oven[key] && this._oven[key].start) this._render();
        })
        .catch(() => undefined);
    }
    const o = this._oven[key];
    return o && o.start ? `<p class="startat">⚡ ${esc(this.t.cheapOven.replace("{start}", o.start).replace("{end}", o.end))}</p>` : "";
  }

  // Et felt, der beholder linjerne i en kopieret besked. Et almindeligt felt smelter dem sammen.
  _listInput(key, placeholder, extra = "") {
    return `<textarea class="lines" rows="1" enterkeyhint="done" data-input="${esc(key)}" placeholder="${esc(placeholder)}" aria-label="${esc(placeholder)}" ${extra}>${esc(this._in[key] || "")}</textarea>`;
  }

  _prefsPanel(prefs) {
    const t = this.t;
    const on = new Set((prefs.weekdays || [0, 1, 2, 3, 4, 5, 6]).map(Number));
    const days = t.weekdaysShort
      .map((n, i) => `<button class="dayb ${on.has(i) ? "on" : ""}" data-act="day" data-day="${i}" ${this._busy ? "disabled" : ""}>${esc(n)}</button>`)
      .join("");
    const lo = String(prefs.leftovers_day || "off");
    const names = this._lang() === "da"
      ? ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"]
      : ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
    const options = [["off", t.bigOff], ["random", t.bigRandom], ...names.map((n, i) => [String(i), n])]
      .map(([v, label]) => `<option value="${v}" ${v === lo ? "selected" : ""}>${esc(label)}</option>`)
      .join("");
    const wish = this._in.wishes !== undefined ? this._in.wishes : prefs.next_wishes || "";
    const chef = this._in.chef !== undefined ? this._in.chef : prefs.chef_name || "";
    const avoid = (prefs.avoid || [])
      .map((x) => `<span class="staple"><span>${esc(x)}</span><button class="x" data-act="avoid-remove" data-name="${esc(x)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
      .join("");
    return `<div class="prefs">
        ${this._themeLine(prefs)}
        <div class="line"><span>${esc(t.days)}</span>${days}
          <button class="link" data-act="days-preset" data-days="0,1,2,3,4">${esc(t.workdays)}</button>
          <button class="link" data-act="days-preset" data-days="0,1,2,3,4,5,6">${esc(t.allDays)}</button></div>
        <div class="line"><span>${esc(t.bigDish)}</span><select data-select="leftovers" ${this._busy ? "disabled" : ""}>${options}</select></div>
        <div class="line"><span>${esc(t.wishesNext)}</span>
          <input data-input="wishes" data-enter="wishes-save" placeholder="${esc(t.wishesPlaceholder)}" value="${esc(wish)}">
          <button class="btn primary" data-act="wishes-save" ${this._busy ? "disabled" : ""}>${esc(t.save)}</button></div>
        ${(prefs.season || []).length ? `<div class="line"><span>🥕 ${esc(t.inSeason)}</span><small>${esc(prefs.season.join(", "))}</small></div>` : ""}
        ${this._batchLine(prefs, names)}
        ${this._timeLine(prefs)}
        ${this._moreLines(prefs, names)}
        ${this._favoritesLine(prefs)}
        <div class="line"><span>🚫 ${esc(t.avoid)}</span>${avoid}
          <input data-input="avoid" data-enter="avoid-add" placeholder="${esc(t.avoidPlaceholder)}" value="${esc(this._in.avoid || "")}">
          <button class="btn" data-act="avoid-add" ${this._busy ? "disabled" : ""}>${esc(t.avoidAdd)}</button></div>
        ${this._allergyLine(prefs)}
        ${this._learnedLine(prefs)}
        ${this._dinnerLine(prefs)}
        ${this._cooksPrefs()}
        ${this._recipesLine(prefs)}
        <div class="line"><span>👨‍🍳 ${esc(t.chefName)}</span>
          <input data-input="chef" data-enter="chef-save" placeholder="${esc(t.chefDefault)}" value="${esc(chef)}">
          <button class="btn" data-act="chef-save" ${this._busy ? "disabled" : ""}>${esc(t.save)}</button></div>
      </div>`;
  }

  // Faste dage, det til hver uge og køkkenmaskiner er foldet sammen: de ændres sjældent.
  _moreLines(prefs, names) {
    const t = this.t;
    const open = !!this._moreOpen;
    const n = (prefs.kitchen || []).length;
    const parts = [
      prefs.fixed_days_on ? `${t.fixedTitle}: ${Object.keys(prefs.fixed_days || {}).length}` : "",
      (prefs.weekly || []).length ? `${t.weeklyTitle}: ${prefs.weekly.map((x) => `${x.times} × ${x.name}`).join(", ")}` : "",
      n ? `${t.kitchenTitle}: ${n}` : "",
    ].filter(Boolean);
    const head = `<button class="morebtn" data-act="more-toggle" aria-expanded="${open}"><b>📌 ${esc(t.moreTitle)}</b>${this._icon(open ? "chevron-up" : "chevron-down")}${open ? "" : `<small>${esc(parts.join(" · "))}</small>`}</button>`;
    return open ? `${head}<div class="more">${this._fixedLine(prefs, names)}${this._weeklyLine(prefs)}${this._kitchenLine(prefs)}${this._feedbackLine(prefs)}</div>` : head;
  }

  _themeLine(prefs) {
    const t = this.t;
    const now = prefs.next_theme || "";
    const off = this._busy ? "disabled" : "";
    const own = now && !t.themePresets.includes(now);
    const opts = [["", t.themeNone], ...(own ? [[now, now]] : []), ...t.themePresets.map((x) => [x, x]), ["__own", t.themeOwn]]
      .map(([v, label]) => `<option value="${esc(v)}" ${v === (this._themeOwn ? "__own" : now) ? "selected" : ""}>${esc(label)}</option>`)
      .join("");
    const box = this._themeOwn
      ? `${this._input("theme", t.themePlaceholder, 'data-enter="theme-save" maxlength="60"')}<button class="btn primary" data-act="theme-save" ${off}>${esc(t.save)}</button>`
      : "";
    return `<div class="line"><span>🎨 ${esc(t.themeTitle)}</span><select data-select="theme" aria-label="${esc(t.themeTitle)}" ${off}>${opts}</select>${box}</div>`;
  }

  _fixedLine(prefs, names) {
    const t = this.t;
    const on = !!prefs.fixed_days_on;
    const off = this._busy ? "disabled" : "";
    const toggle = `<button class="btn" data-act="fixed-toggle" ${off}>${esc(on ? t.cookOff : t.cookOn)}</button>`;
    if (!on) return `<div class="line"><span>📌 ${esc(t.fixedTitle)}</span>${toggle}<small class="sub">${esc(t.fixedOffHint)}</small></div>`;
    const days = prefs.fixed_days || {};
    const rows = names
      .map((n, i) => {
        const value = this._in[`fixed${i}`] !== undefined ? this._in[`fixed${i}`] : days[String(i)] || "";
        return `<label class="fixedday"><span>${esc(n)}</span><input data-input="fixed${i}" data-enter="fixed-save" maxlength="60" placeholder="${esc(t.fixedPlaceholder)}" value="${esc(value)}"></label>`;
      })
      .join("");
    return `<div class="line"><span>📌 ${esc(t.fixedTitle)}</span>${toggle}</div>${rows}
        <div class="acts"><button class="btn primary" data-act="fixed-save" ${off}>${esc(t.save)}</button></div>`;
  }

  _weeklyLine(prefs) {
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const times = (n, now) => [1, 2, 3, 4, 5, 6, 7].map((v) => `<option value="${v}" ${v === now ? "selected" : ""}>${v} ×</option>`).join("");
    const chips = (prefs.weekly || [])
      .map((x) => `<span class="staple"><select data-select="weekly" data-name="${esc(x.name)}" aria-label="${esc(x.name)}" ${off}>${times(x.name, x.times)}</select><span>${esc(x.name)}</span><button class="x" data-act="weekly-remove" data-name="${esc(x.name)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
      .join("");
    return `<div class="line"><span>🔁 ${esc(t.weeklyTitle)}</span>${chips}
          ${this._input("weekly", t.weeklyPlaceholder, 'data-enter="weekly-add" maxlength="60"')}
          <button class="btn" data-act="weekly-add" ${off}>${esc(t.avoidAdd)}</button>
          <small class="sub">${esc(t.weeklyHint)}</small></div>`;
  }

  _kitchenLine(prefs) {
    const t = this.t;
    const chips = (prefs.kitchen || [])
      .map((x) => `<span class="staple"><span>${esc(x)}</span><button class="x" data-act="kitchen-remove" data-name="${esc(x)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
      .join("");
    return `<div class="line"><span>🍳 ${esc(t.kitchenTitle)}</span>${chips}
          ${this._input("kitchen", t.kitchenPlaceholder, 'data-enter="kitchen-add" maxlength="60"')}
          <button class="btn" data-act="kitchen-add" ${this._busy ? "disabled" : ""}>${esc(t.avoidAdd)}</button>
          <small class="sub">${esc(t.kitchenHint)}</small></div>`;
  }

  // Mobilerne vælges hver gang. Uden et valg sendes der ingenting.
  _tellBox() {
    const t = this.t;
    const phones = this._prefs().phones || [];
    if (!phones.length) return "";
    const off = this._busy ? "disabled" : "";
    const picked = this._phones.filter((v) => phones.some((p) => p.value === v));
    const chips = picked
      .map((v) => `<span class="staple"><span>${esc(phones.find((p) => p.value === v).label)}</span><button class="x" data-act="tell-remove" data-name="${esc(v)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
      .join("");
    const rest = phones.filter((p) => !picked.includes(p.value));
    const select = rest.length
      ? `<select data-select="tell" aria-label="${esc(t.tellTitle)}" ${off}><option value="" selected>${esc(t.tellPick)}</option>${rest.map((p) => `<option value="${esc(p.value)}">${esc(p.label)}</option>`).join("")}</select>`
      : "";
    return `<div class="remabox"><span>🔔 ${esc(t.tellTitle)}</span>${chips}${select}
        ${picked.length ? `<button class="btn primary" data-act="tell-send" ${off}>${this._icon("send")}${esc(t.tellSend)}</button>${this._voteOpen() ? `<button class="btn" data-act="vote-ask" ${off}>🗳️ ${esc(t.voteAsk)}</button>` : ""}` : ""}</div>`;
  }

  // Hvorfor var retten god eller dårlig? Vises, når den er lavet eller bedømt.
  _feedbackBox(d) {
    const t = this.t;
    const f = d.feedback || { tags: [], comment: "" };
    if (!(d.verdict || d.cooked || d.date <= this._todayIso() || f.tags.length || f.comment)) return "";
    const off = this._busy ? "disabled" : "";
    const chips = Object.entries(t.fbTags)
      .map(([k, label]) => `<button class="btn ${f.tags.includes(k) ? "on" : ""}" data-act="fb-tag" data-date="${esc(d.date)}" data-key="${k}" aria-pressed="${f.tags.includes(k)}" ${off}>${esc(label)}</button>`)
      .join("");
    const key = `fb:${d.date}`;
    const value = this._in[key] !== undefined ? this._in[key] : f.comment;
    return `<h4>${esc(t.fbTitle)}</h4><div class="acts fb">${chips}</div>
        <div class="swap"><input data-input="${esc(key)}" data-enter="fb-comment" data-date="${esc(d.date)}" maxlength="160" placeholder="${esc(t.fbPlaceholder)}" value="${esc(value)}">
          <button class="btn" data-act="fb-comment" data-date="${esc(d.date)}" ${off}>${esc(t.save)}</button></div>`;
  }

  _feedbackLine(prefs) {
    const t = this.t;
    const rows = prefs.feedback || [];
    if (!rows.length) return "";
    const items = rows
      .map((x) => `<div class="fbrow"><span><b>${esc(x.dish)}</b><br><small>${esc([...x.tags.map((k) => t.fbTags[k] || k), x.comment ? `«${x.comment}»` : ""].filter(Boolean).join(" · "))}</small></span><button class="x" data-act="fb-forget" data-name="${esc(x.dish)}" title="${esc(t.fbForget)}" aria-label="${esc(t.fbForget)}">×</button></div>`)
      .join("");
    return `<div class="line"><span>💬 ${esc(t.fbLearned)}</span></div>${items}`;
  }

  _changeBox(d) {
    const t = this.t;
    const off = this._busy || this._generating() ? "disabled" : "";
    return `<div class="swap"><input data-wish="${esc(d.date)}" maxlength="200" placeholder="${esc(t.changePlaceholder)}" value="${esc(this._wish[d.date] || "")}"></div>
        <div class="acts"><button class="btn primary" data-act="adjust" data-date="${esc(d.date)}" ${off}>${this._icon("pencil-outline")}${esc(t.adjust)}</button>
          <button class="btn orange" data-act="swap" data-date="${esc(d.date)}" ${off}>${this._icon("swap-horizontal")}${esc(t.swapOne)}</button></div>
        <small class="sub">${esc(t.changeHint)}</small>`;
  }

  _adjustedBox(d) {
    const t = this.t;
    const a = d.adjusted;
    if (!a) return "";
    const rows = [...(a.removed || []).map((x) => `− ${x}`), ...(a.added || []).map((x) => `+ ${x}`)].join(" · ");
    const undo = !d.cooked && d.date >= this._todayIso()
      ? `<div class="acts"><button class="btn" data-act="adjust-undo" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("undo")}${esc(t.undo)}</button></div>`
      : "";
    return `<div class="milkbox">✏️ ${esc(t.adjusted.replace("{change}", a.change))}${rows ? `<br><small>${esc(rows)}</small>` : ""}${undo}</div>`;
  }

  _whyBox(d) {
    const t = this.t;
    const why = (d.why || []).length ? `<p class="why"><b>💡 ${esc(t.whyTitle)}</b> ${esc(d.why.join(" · "))}</p>` : "";
    const machines = (d.machines || []).length ? `<p class="why">🍳 ${esc(t.usesMachine.replace("{items}", d.machines.join(", ")))}</p>` : "";
    return why + machines;
  }

  _remaBox() {
    const t = this.t;
    const accounts = this._prefs().rema_accounts || [];
    if (!accounts.length) return "";
    const off = this._busy ? "disabled" : "";
    const chosen = accounts.includes(this._remaAccount) ? this._remaAccount : accounts[0];
    const who = accounts.length > 1
      ? `<select data-select="rema-account" aria-label="${esc(t.remaWho)}" ${off}>${accounts.map((n) => `<option ${n === chosen ? "selected" : ""}>${esc(n)}</option>`).join("")}</select>`
      : "";
    const what = `<select data-select="rema-all" aria-label="${esc(t.remaTitle)}" ${off}><option value="" ${this._remaAll ? "" : "selected"}>${esc(t.remaOnly)}</option><option value="1" ${this._remaAll ? "selected" : ""}>${esc(t.remaAll)}</option></select>`;
    return `<div class="remabox">${accounts.length > 1 ? `<span>${esc(t.remaWho)}</span>` : ""}${who}${what}
        <button class="btn primary" data-act="rema-send" ${off}>${this._icon("cellphone-arrow-down")}${esc(t.remaSend)}</button></div>`;
  }

  async _remaSend() {
    const t = this.t;
    const accounts = this._prefs().rema_accounts || [];
    if (this._busy || !accounts.length) return;
    this._busy = true;
    this._say(t.remaSending);
    this._render();
    try {
      const account = accounts.includes(this._remaAccount) ? this._remaAccount : accounts[0];
      const out = await this._menu("send_to_rema_app", { account, everything: !!this._remaAll }, true);
      const x = (out && out.response) || {};
      this._say(t.remaSent.replace("{account}", x.account).replace("{n}", (x.added || 0) + (x.changed || 0)).replace("{list}", x.list || t.remaTitle).replace("{same}", x.already_there || 0));
    } catch (err) {
      this._say(`${t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _saveFixed() {
    const days = this._prefs().fixed_days || {};
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    const changed = keys
      .map((key, i) => ({ key, i, text: this._in[`fixed${i}`] }))
      .filter((x) => x.text !== undefined && x.text.trim() !== (days[String(x.i)] || ""));
    if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
    for (const x of changed) {
      const ok = await this._call("menumate", "set_fixed_days", { days: [x.key], text: x.text.trim() }, this.t.fixedSaved);
      if (!ok) return; // det skrevne bliver stående, så man kan prøve igen
      delete this._in[`fixed${x.i}`];
    }
    if (!changed.length) this._say(this.t.fixedSaved);
  }

  _dinnerLine(prefs) {
    const t = this.t;
    const value = this._in.dinner !== undefined ? this._in.dinner : prefs.dinner_time || "";
    const lead = Number(prefs.start_lead ?? 10);
    const leads = [0, 5, 10, 15, 20, 30, 45, 60].concat([lead]).filter((v, i, a) => a.indexOf(v) === i).sort((a, b) => a - b);
    return `<div class="line"><span>⏰ ${esc(t.dinnerTime)}</span>
        <input type="time" data-input="dinner" data-enter="dinner-save" value="${esc(value)}">
        <select data-select="start-lead" ${this._busy ? "disabled" : ""}>${leads.map((v) => `<option value="${v}" ${v === lead ? "selected" : ""}>${esc(t.leadMinutes.replace("{n}", v))}</option>`).join("")}</select>
        <button class="btn" data-act="dinner-save" ${this._busy ? "disabled" : ""}>${esc(t.save)}</button>
        ${prefs.dinner_time ? `<button class="link" data-act="dinner-off">${esc(t.dinnerOff)}</button>` : ""}
        <small class="sub">${esc(t.dinnerHint)}</small></div>`;
  }

  _recipesLine(prefs) {
    const t = this.t;
    const count = Number(prefs.own_count ?? 2);
    const own = (prefs.recipes || []).filter((r) => this._kinds(r).includes("dinner")).length;
    return `<div class="line"><span>📖 ${esc(t.ownRecipes)}</span>
        <select data-select="own-count" ${this._busy ? "disabled" : ""}>${[0, 1, 2, 3, 4, 5, 6, 7].map((v) => `<option value="${v}" ${v === count ? "selected" : ""}>${esc(t.ownPerMenu.replace("{n}", v))}</option>`).join("")}</select>
        ${this._config.show_recipes === false ? "" : `<button class="link" data-act="tab" data-tab="recipes">${esc(t.tabBook)} · ${own}</button>`}</div>`;
  }

  // --- opskrifter ---------------------------------------------------------------------

  _blur() {
    // Et felt, der skrives i, tegnes ikke om. Når man har trykket på en knap, er man færdig.
    const active = this.shadowRoot.activeElement;
    if (active) active.blur();
  }

  _num(value) {
    const text = String(Math.round(Number(value) * 1000) / 1000);
    return this._lang() === "da" ? text.replace(".", ",") : text;
  }

  _unitOptions(current) {
    const units = ["stk", "g", "kg", "ml", "dl", "l", "pakke", "dåse"];
    if (current && !units.includes(current)) units.unshift(current);
    const names = this._lang() === "da" ? {} : { stk: "pcs", pakke: "pack", dåse: "can" };
    return units.map((u) => `<option value="${esc(u)}" ${u === current ? "selected" : ""}>${esc(names[u] || u)}</option>`).join("");
  }

  async _service(service, data = {}) {
    const res = await this._menu(service, data, true);
    return (res && res.response) || {};
  }

  /** Hent samlingen, når den er ændret. Sensoren har kun et nummer, så den ikke bliver tung. */
  _bookSync(prefs) {
    const rev = prefs.recipe_rev;
    // Undgå-listen giver advarsler på opskrifterne, så de hentes igen, når den er ændret.
    const avoid = JSON.stringify([prefs.avoid, prefs.allergies]);
    if (rev === undefined || this._bookLoading || (this._book && this._book.rev === rev && this._bookAvoid === avoid)) return;
    if (this._bookFailed === rev) return;
    this._bookLoading = true;
    this._service("get_recipes")
      .then((got) => {
        this._book = got;
        this._bookAvoid = avoid;
        this._bookFailed = null;
        this._bookTold = false;
      })
      .catch((err) => {
        // Prøv selv igen om lidt, ellers står fanen og henter efter et kort udfald. Sig det kun én gang.
        this._bookFailed = rev;
        if (!this._bookTold) this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
        this._bookTold = true;
        setTimeout(() => {
          this._bookFailed = null;
          if (this.isConnected) this._render();
        }, 10000);
      })
      .finally(() => {
        this._bookLoading = false;
        this._render();
      });
  }

  _kindIcon(kind) {
    return { dinner: "🍽️", lunch: "🥪", breakfast: "🥣", dessert: "🍨", cake: "🎂", bread: "🍞", side: "🥗", drink: "🥤" }[kind] || "🍽️";
  }

  _kindName(kind) {
    return (((this._book || {}).kinds || []).find((k) => k.value === kind) || { label: kind }).label;
  }

  _tagName(tag) {
    return (((this._book || {}).tags || []).find((k) => k.value === tag) || { label: tag }).label;
  }

  _forN(n, makes) {
    const b = this.t.bk;
    return `${this._num(n)} ${makes || (Number(n) === 1 ? b.person : b.people)}`;
  }

  /** 375 -> "6 t 15 min": lang tid er tit frost eller hævning. */
  _time(minutes) {
    const b = this.t.bk;
    const m = Number(minutes) || 0;
    if (m < 120) return `${m} ${b.min}`;
    return `${Math.floor(m / 60)} ${b.hour}${m % 60 ? ` ${m % 60} ${b.min}` : ""}`;
  }

  // Kort og Home Assistant kan kortvarigt være hver sin version, så én type læses også.
  _kinds(r) {
    return r.kinds && r.kinds.length ? r.kinds : [r.kind || "dinner"];
  }

  _kindNames(r) {
    return this._kinds(r).map((k) => this._kindName(k)).join(", ");
  }

  _pic(url) {
    return url.startsWith("/") && this._hass.hassUrl ? this._hass.hassUrl(url) : url;
  }

  _recipe(name) {
    return ((this._book || {}).recipes || []).find((r) => r.name === name);
  }

  _bookView(prefs, dinners) {
    const t = this.t;
    const b = t.bk;
    this._bookSync(prefs);
    if (!this._book) return `<div class="book"><p>${esc(t.loading)}…</p></div>`;
    const v = this._rb.view;
    const job = prefs.recipe_job;
    let top = "";
    if (job && job.state === "reading") top = `<div class="note"><span class="spin"></span> ${esc(job.text)}</div>`;
    else if (job && job.state === "failed") top = `<div class="error">${esc(job.text)}<div class="acts" style="margin-top:8px"><button class="btn" data-act="rb-write">${esc(b.write)}</button><button class="link" data-act="rb-discard">${esc(b.dismiss)}</button></div></div>`;
    else if (this._book.draft && v !== "form")
      top = `<div class="note">📖 <b>${esc(this._book.draft.name || "?")}</b><br>${esc(b.ready)}<div class="acts" style="margin-top:8px"><button class="btn primary" data-act="rb-look">${esc(b.look)}</button><button class="link" data-act="rb-discard">${esc(b.discard)}</button></div></div>`;
    const open = v === "open" || v === "mix" ? this._recipe(this._rb.name) : null;
    const body = v === "add" ? this._bookAdd(job) : v === "bin" ? this._bookBin() : v === "form" ? this._bookForm() : open && v === "open" ? this._bookOpen(open, dinners) : open ? this._bookMix(open) : this._bookList();
    return `<div class="book">${top}${body}</div>`;
  }

  _backHead(title, act = "rb-list") {
    return `<div class="bookhead"><h3>${esc(title)}</h3><button class="link" data-act="${act}">${this._icon("arrow-left")}${esc(this.t.bk.back)}</button></div>`;
  }

  _studioSettings() {
    const key=this._hass.user?.id && "menumate.studio."+this._hass.user.id;
    if(this._studio && this._studio.key===key) return this._studio;
    let saved;
    try { saved=key && JSON.parse(localStorage.getItem(key)); } catch { /* Optional preferences */ }
    this._studio={key,theme:["classic","light","green","gold","ocean","berry"].includes(saved?.theme)?saved.theme:"gold",
      compact:!!saved?.compact,hide:!!saved?.hide,favorites:!!saved?.favorites};
    this._studio.sources=Array.isArray(saved?.sources)?saved.sources:null;
    this._rb.fav=this._studio.favorites;
    this._prep=new Map();
    this._web=null;
    return this._studio;
  }

  _stylePicker() {
    const st=this._studioSettings(), da=this._lang()==="da";
    const themes={gold:da?"Midnatsguld":"Midnight gold",light:da?"Nordisk lys":"Nordic light",green:da?"Skov":"Forest",ocean:da?"Hav":"Ocean",berry:da?"Bær":"Berry",classic:da?"Klassisk":"Classic"};
    const choice=(key,label,on)=>`<button data-act="rb-style" data-id="${key}" aria-pressed="${on}">${label}</button>`;
    return `<details class="web12" ${this._picker?"open":""}><summary>${da?"Tilpas opskriftsbog":"Customize cookbook"} · ${themes[st.theme]}</summary>
      <div class="themes12">${Object.entries(themes).map(([k,label])=>choice(k,label,st.theme===k)).join("")}</div>
      <div class="themes12">${st.theme==="classic"?"":choice("compact",da?"Små kort":"Small cards",st.compact)+choice("hide",da?"Skjul stort billede":"Hide feature",st.hide)}
      ${choice("favorites",da?"Start med favoritter":"Start with favorites",st.favorites)}</div></details>`;
  }

  _previewMeals(preview) {
    if(!preview)return "";
    const da=this._lang()==="da";
    if(!preview.rows.length)return `<p>${da?"Ingen komplette, nye aftensretter inden for budgettet på ledige dage. Prøv et andet søgeord.":"No complete new dinners fit the budget and open days. Try another search."}</p>`;
    return `<h3>${da?"Gennemgå ugeforslaget":"Review week proposal"} · ≈ ${esc(preview.total)} kr.</h3>
      <p>${da?"Tjek kilder, mængder og allergener. Prisoverslag for alle forslag beregnes pr. ret og kan afvige fra indkøbslisten. Gyldigt i 15 minutter.":"Check sources, quantities and allergens. Total estimate for all suggestions is calculated per dish and may differ from the shopping list. Valid for 15 minutes."}</p>
      ${preview.rows.map((r,i)=>`<article class="web14"><label><input type="checkbox" checked data-meal="${i}"> ${esc(r.date)} · ${esc(r.name)} · ≈ ${esc(r.price)} kr.</label>
      <small>${da?"Lagermatch":"Pantry matches"} · ${r.stock} · ${da?"Tilbudsmatch":"Offer matches"} · ${r.offers}</small>
      <details><summary>${da?"Ingredienser og trin":"Ingredients and steps"}</summary>
      <p>${r.ingredients.map(x=>esc(x)).join("<br>")}</p><ol>${r.steps.map(x=>`<li>${esc(x)}</li>`).join("")}</ol>
      <a href="${esc(r.url)}" rel="noopener noreferrer" target="_blank">${da?"Se kilde":"Open source"}</a></details></article>`).join("")}
      <button class="btn" data-act="rb-accept" ${this._busy?"disabled":""}>${da?"Gem valgte dage":"Save selected days"}</button>`;
  }

  async _acceptMeals(){
    if(this._busy)return;
    const p=this._web?.preview,da=this._lang()==="da";
    if(!p)return;
    const [first,...week]=[...this.shadowRoot.querySelectorAll("[data-meal]:checked")].map(x=>{
      const {name,date}=p.rows[Number(x.dataset.meal)];
      return {name,date};
    });
    if(!first)return this._say(da?"Vælg mindst én dag.":"Select a day.",true);
    if(!window.confirm([first,...week].map(r=>r.date+" · "+r.name+" × "+p.people).join("\n")))return;
    if(await this._call("menumate","plan_recipe",{...first,week,people:p.people,preview:p.code},da?"Madplan gemt":"Menu saved")){
      this._web=null;
      this._render();
    }
  }

  async _accountNote(name,push){
    const da=this._lang()==="da",root=this.shadowRoot;
    const note=root.querySelector("[data-chef-note]"),stars=root.querySelector("[data-rating]");
    const status=root.querySelector("[data-note-status]");
    const key="menumate.note."+encodeURIComponent(name);
    try{
      const value={note:note.value,rating:stars.value};
      if(push){
        if(!window.confirm(da?"Erstat kontoens note og bedømmelse?":"Replace the account note and rating?"))return;
        await this._hass.callWS({type:"frontend/set_user_data",key,value});
        status.textContent=da?"Gemt på min konto":"Saved to my account";
        return;
      }
      const result=(await this._hass.callWS({type:"frontend/get_user_data",key})).value;
      if(!result||typeof result.note!=="string"||result.note.length>1500||!/^[1-5]?$/.test(result.rating))throw Error();
      if(!note.isConnected||value.note!==note.value||value.rating!==stars.value)return;
      if(!window.confirm(da?"Erstat lokal note og bedømmelse?":"Replace local note and rating?"))return;
      note.value=result.note;
      stars.value=result.rating;
      for(const field of [note,stars])field.dispatchEvent(new Event("input"));
    }catch{status.textContent=da?"Ingen kopi eller ingen forbindelse. Prøv igen.":"No copy or no connection. Please retry.";}
  }


  _webPanel() {
    const da=this._lang()==="da", state=this._web;
    const label=da?"Søg på danske madsider":"Search Danish recipe sites";
    return `<details class="web12" ${state?"open":""}><summary>⌕ ${label}</summary>
      <fieldset><legend>${da?"Vælg madsider":"Choose sites"}</legend>
      ${["Gourministeriet","Mummum","Madmusen","Madens Verden","Madbanditten"].map(x=>`<label><input type="checkbox" data-site value="${x}" ${!this._studio.sources||this._studio.sources.includes(x)?"checked":""}>${x}</label>`).join("")}</fieldset>
      <p>${da?"Søgning sender søgeordet til de valgte sider. Ugeforslag læser op til syv links uden AI og fravælger kendte gengangere fra 21 dage.":"Search sends the term to selected sites. Week suggestions read up to seven links without AI and skip known repeats from the last 21 days."}</p>
      <label>${da?"Personer":"People"}<input data-input="rbsize" type="number" min="1" max="200" value="${esc(this._in.rbsize??4)}"></label>
      <label>${da?"Budget i kr. (0 = frit)":"Budget in kr. (0 = open)"}<input data-input="rbmax" type="number" min="0" value="${esc(this._in.rbmax??0)}"></label>
      <input data-input="rbweb" data-enter="rb-web" type="search" maxlength="80" aria-label="${label}" placeholder="${da?"Fx tomatsuppe":"Try tomatsuppe"}" value="${esc(this._in.rbweb||"")}">
      <div class="acts"><button class="btn" data-act="rb-web" ${state?.busy?"disabled":""}>${label}</button><button class="btn" data-act="rb-suggest" ${state?.busy?"disabled":""}>${da?"Foreslå uge fra nettet":"Suggest week from web"}</button>${state?`<button class="btn" data-act="rb-clear-web">${da?"Ryd":"Clear"}</button>`:""}</div>
      <p role="status">${state?esc(state.message):""}</p>
      ${this._previewMeals(state?.preview)}
      ${(state?.results||[]).map((x,i)=>`<div class="result12"><span>${esc(x.source)} · <a target="_blank" rel="noopener noreferrer" href="${esc(x.url)}">${esc(x.title)}</a></span>
       <button class="btn" data-act="rb-web-import" data-i="${i}" ${this._busy || this._book.draft || this._prefs().recipe_job?.state==="reading"?"disabled":""}>${da?"Hent udkast":"Import draft"}</button></div>`).join("")}</details>`;
  }

  async _searchSites(week=false) {
    if(this._web?.busy) return;
    const da=this._lang()==="da", search=(this._in.rbweb||"").trim();
    if(search.length<2) return this._say(da?"Skriv mindst to tegn.":"Enter at least two characters.",true);
    const sources=[...this.shadowRoot.querySelectorAll("[data-site]:checked")].map(x=>x.value);
    if(!sources.length)return this._say(da?"Vælg en madside.":"Choose a site.",true);
    const week_people=Number(this._in.rbsize??4),budget=Number(this._in.rbmax??0);
    if(week&&(!Number.isInteger(week_people)||week_people<1||week_people>200||!Number.isFinite(budget)||budget<0||budget>1000000))return this._say(da?"Tjek antal og budget.":"Check servings and budget.",true);
    this._studio.sources=sources;
    try{if(this._studio.key)localStorage.setItem(this._studio.key,JSON.stringify(this._studio));}catch{ /* optional */ }
    const state=this._web={busy:true,message:da?"Søger…":"Searching…"};
    this._render();
    try {
      const result=await this._service("get_recipes",{search,sources,...(week?{week_people,budget}:{})});
      state.preview=result.preview;
      if(!Array.isArray(result.results)) throw Error();
      state.results=result.results.filter(x=>/^https:\/\/(www\.)?(gourministeriet|mummum|madmusen|madensverden|madbanditten)\.dk\//i.test(x.url));
      state.message=search+" · "+state.results.length+(da?" resultater":" results");
      if(result.unavailable?.length) state.message+=(da?" · Intet svar fra ":" · Unavailable: ")+result.unavailable.join(", ");
    } catch { state.message=da?"Søgning mislykkedes. Prøv igen eller indsæt et link under Ny opskrift.":"Search failed. Retry or paste a link under New recipe."; }
    state.busy=false;
    if(this._web===state) this._render();
  }

  _prepFor(r) {
    const signature=JSON.stringify([r.servings,r.shown]);
    if(this._prep.get(r.name)?.signature!==signature) this._prep.set(r.name,{signature,tab:"ing",n:r.servings,checks:new Set()});
    const p=this._prep.get(r.name);
    p.lines=r.shown.map((line,i)=>{
      const x=r.quantities?.[i];
      if(!x || !Number.isFinite(x.amount) || !r.servings || p.n===r.servings || x.unit==="knsp") return line;
      return (x.amount*p.n/r.servings).toLocaleString(this._lang()==="da"?"da-DK":"en-GB",{maximumFractionDigits:3})+" "+(x.unit?x.unit+" ":"")+x.name;
    });
    return p;
  }

  _feature(r) {
    if(!r || this._studio.hide || this._studio.theme==="classic") return "";
    const da=this._lang()==="da", b=this.t.bk, p=this._prepFor(r), name=esc(r.name);
    const act=(action,label,more="")=>`<button data-act="rb-${action}" data-name="${name}" ${more}>${esc(label)}</button>`;
    const tabs=[["ing",b.ing],["how",b.how],["notes",da?"Noter":"Notes"]];
    const photo=r.picture?`<img src="${esc(this._pic(r.picture))}" referrerpolicy="no-referrer" alt="">`:"";
    let rating="", note="";
    try { if(this._studio.key) rating=localStorage.getItem(this._studio.key+".rating."+r.name)||""; } catch { /* optional */ }
    try { if(this._studio.key) note=localStorage.getItem(this._studio.key+".note."+r.name)||""; } catch { /* storage disabled */ }
    const lists=Object.keys(this._hass.states).filter(k=>k.startsWith("todo.") && (this._hass.states[k].attributes.supported_features&1));
    const list=lists.length?`<label>${da?"Indkøbsliste":"Shopping list"}<select data-destination><option value="">${da?"Vælg liste":"Choose list"}</option>${lists.map(k=>`<option value="${esc(k)}" ${this._destination===k?"selected":""}>${esc(this._hass.states[k].attributes.friendly_name||k)}</option>`).join("")}</select></label>
      ${act("send-items",da?"Overfør valgte varer":"Transfer selected items",this._sending?"disabled":"")}`:"";
    const ingredients=`<div class="tools12">${r.quantities && !r.makes?act("less","−",`aria-label="${da?"Færre":"Fewer"}"`):""}<b>${esc(this._forN(p.n,r.makes))}</b>${r.quantities && !r.makes?act("more","+",`aria-label="${da?"Flere":"More"}"`):""}</div>
      ${p.lines.map((line,i)=>`<label><input type="checkbox" data-grocery="${i}" data-name="${name}" ${p.checks.has(i)?"checked":""}>${esc(line)}</label>`).join("")}${list}`;
    return `<div class="spread12"><div class="feature12">${photo}<small>${esc(r.favorite?b.favs:this._kindNames(r))}</small>
      <strong>${name}</strong><b>${esc(this._time(r.minutes))} · ${esc(this._forN(r.servings,r.makes))}</b>
      ${r.description?`<p>${esc(r.description.slice(0,200))}</p>`:""}
      <div class="tools12">${act("open",da?"Se opskrift":"View recipe",'class="primary"')}${act("star",r.favorite?"★ "+b.fav:"☆ "+b.fav)}${act("feature-edit",b.edit)}${act("feature-plan",b.plan)}</div></div>
      <aside class="side12">${this._allergyBox(r.allergy)}${this._avoidNote(r)}
      <div class="tabs12">${tabs.map(([k,label])=>act("part",label,`data-id="${k}" aria-pressed="${p.tab===k}"`)).join("")}</div>
      ${p.tab==="ing"?ingredients:p.tab==="how"?r.steps.length?`<ol>${this._listLines(r.steps)}</ol>`:`<p>${da?"Tilføj trin under Redigér.":"Add steps using Edit."}</p>`:
      `<label>${da?"Min bedømmelse":"My rating"}<select data-rating data-name="${name}"><option value="">—</option>${[1,2,3,4,5].map(i=>`<option value="${i}" ${String(i)===rating?"selected":""}>${i} ★</option>`).join("")}</select></label><p>${da?"Privat note på denne enhed":"Private note on this device"}</p><textarea maxlength="1500" data-chef-note data-name="${name}" aria-label="${da?"Noter":"Notes"}">${esc(note)}</textarea><div class="tools12">${act("upload-note",da?"Gem på konto":"Save to account")}${act("download-note",da?"Hent fra konto":"Load from account")}</div><small role="status" data-note-status></small>`}</aside></div>`;
  }

  async _sendItems(r) {
    if(this._sending || !r) return;
    const da=this._lang()==="da", p=this._prepFor(r);
    const entity_id=this.shadowRoot.querySelector("[data-destination]")?.value;
    if(!entity_id || !p.checks.size) return this._say(da?"Vælg varer og en liste.":"Select items and a list.",true);
    const dest=this._hass.states[entity_id]?.attributes.friendly_name||entity_id;
    if(!window.confirm((da?"Send valgte varer til ":"Send selected items to ")+dest+"?")) return;
    this._sending=true;
    const selected=[...p.checks], lines=[...p.lines];
    let added=0;
    try {
      const found=await this._hass.callWS({type:"call_service",domain:"todo",service:"get_items",service_data:{entity_id,status:["needs_action"]},return_response:true});
      const items=found.response?.[entity_id]?.items;
      if(!Array.isArray(items)) throw Error();
      const norm=x=>String(x).trim().toLowerCase().replace(/\s+/g," ");
      const existing=new Set(items.map(x=>norm(x.summary)));
      for(const i of selected) {
        const item=lines[i];
        if(!item) continue;
        if(!existing.has(norm(item))) {
          await this._hass.callService("todo","add_item",{entity_id,item});
          existing.add(norm(item));
          added++;
        }
        if(p.lines[i]===item) p.checks.delete(i);
      }
      this._say((da?"Tilføjet · ":"Added · ")+added+(da?" · Dubletter sprunget over · ":" · Duplicates skipped · ")+(selected.length-added));
    } catch { this._say((da?"Tjek listen og prøv igen. Tilføjet · ":"Check the list and retry. Added · ")+added,true); }
    finally { this._sending=false; this._render(); }
  }


  _weekPicker() {
    const da=this._lang()==="da";
    const choices=this._book.recipes.filter(r=>r.on_menu&&!r.allergy?.length&&!r.avoid?.length)
      .sort((a,b)=>Number(b.favorite)-Number(a.favorite)||a.minutes-b.minutes);
    if(!choices.length)return "";
    const a=this._hass.states[this._ids().menu]?.attributes||{};
    const taken=new Set([...(a.dinners||[]),...(a.eating_out||[]),...(a.extras||[]).filter(e=>e.kind==="dinner")].map(d=>d.date));
    const days=this._nextDays(7).filter(day=>!taken.has(day));
    return `<details class="web12"><summary>${da?"Ugeplan fra egne opskrifter · uden AI":"Week from my recipes · no AI"}</summary>
      <p>${da?"Ledige dage fra i dag. Favoritter først, derefter hurtige retter. Vælg — for at springe en dag over. Tjek allergener inden du gemmer.":"Open days from today. Favorites first, then quick meals. Choose — to skip a day. Check allergens before saving."}</p>
      ${days.length?`<label>${da?"Personer pr. dag":"Servings per day"}<input type="number" min="1" max="200" data-week-count value="${esc(choices[0].servings||2)}"></label>
      ${days.map((day,i)=>`<label>${esc(this._longDay(day))}<select data-week-day="${day}"><option value="">—</option>${choices.map((r,j)=>`<option value="${esc(r.name)}" ${i===j?"selected":""}>${esc(r.name)} · ${esc(this._time(r.minutes))}</option>`).join("")}</select></label>`).join("")}
      <button class="btn" data-act="rb-week" ${this._busy?"disabled":""}>${da?"Gem plan og opdatér indkøbslisten":"Save plan and update shopping list"}</button>`:(da?"Ingen ledige dage":"No open days")}</details>`;
  }

  _saveWeek() {
    if(this._busy)return;
    const da=this._lang()==="da",root=this.shadowRoot;
    const people=Number(root.querySelector("[data-week-count]").value);
    const [first,...week]=[...root.querySelectorAll("[data-week-day]")].filter(x=>x.value)
      .map(x=>({date:x.dataset.weekDay,name:x.value}));
    if(!first||!Number.isInteger(people)||people<1||people>200)return this._say(da?"Vælg retter og antal personer.":"Choose meals and servings.",true);
    if(!window.confirm([first,...week].map(x=>x.date+" · "+x.name+" × "+people).join("\n")))return;
    return this._call("menumate","plan_recipe",{...first,people,week},da?"Ugeplan gemt":"Week saved");
  }


  _bookList() {
    const st=this._studioSettings();
    const theme=st.theme==="classic"?"":"studio "+st.theme+(st.compact?" compact":"");
    const start=`<div class="${theme}">${this._stylePicker()}`;
    const b = this.t.bk;
    const all = this._book.recipes || [];
    const f = this._rb;
    const head = `<div class="bookhead"><h3>${esc(b.title)} · ${all.length}</h3><button class="btn primary" data-act="rb-add">${this._icon("plus")}${esc(b.add)}</button></div>`;
    const binned = (this._book.bin || []).length;
    const off = this._busy ? "disabled" : "";
    const bin = `<div class="acts bookfoot">${binned ? `<button class="link" data-act="rb-bin">${this._icon("trash-can-outline")}${esc(b.bin)} · ${binned}</button>` : ""}
        ${all.length ? `<button class="link" data-act="rb-save-file" ${off}>${this._icon("download")}${esc(b.save_file)}</button>` : ""}
        <label class="link filebtn ${off}">${this._icon("upload")}${esc(b.load_file)}<input type="file" accept=".json,application/json" data-load-recipes ${off}></label></div>`;
    if (!all.length) return `${start}${head}${this._webPanel()}<div class="empty">${esc(b.none)}</div>${bin}</div>`;
    const kinds = (this._book.kinds || []).filter((k) => all.some((r) => this._kinds(r).includes(k.value)));
    const used = [...new Set(all.filter((r) => !f.kind || this._kinds(r).includes(f.kind)).flatMap((r) => r.tags))].sort((x, y) => x.localeCompare(y));
    const filters = `<div class="filters">
        <button class="${!f.kind && !f.fav && !f.quick20 ? "on" : ""}" data-act="rb-kind" data-kind="">${esc(b.all)}</button>
        <button class="${f.quick20 ? "on" : ""}" data-act="rb-quick20" aria-pressed="${!!f.quick20}">⏱ ${esc(b.quick20)}</button>
        ${all.some((r) => r.favorite) ? `<button class="${f.fav ? "on" : ""}" data-act="rb-favs">★ ${esc(b.favs)}</button>` : ""}
        ${kinds.map((k) => `<button class="${f.kind === k.value ? "on" : ""}" data-act="rb-kind" data-kind="${k.value}">${this._kindIcon(k.value)} ${esc(k.label)}</button>`).join("")}</div>
        ${used.length ? `<div class="filters">${used.map((x) => `<button class="${f.tags.has(x) ? "on" : ""}" data-act="rb-tag" data-tag="${esc(x)}">${esc(this._tagName(x))}</button>`).join("")}</div>` : ""}`;
    const lead=all.find(r=>r.name===f.feature && this._bookHit(r)) || all.find(r=>r.favorite && this._bookHit(r)) || all.find(r=>this._bookHit(r));
    const show=!!theme && !st.hide;
    const rows = [...all]
      .sort((x, y) => Number(y.favorite) - Number(x.favorite) || x.name.localeCompare(y.name))
      .map((r) => `<div class="rec${lead===r && show?" chosen":""}" data-rec="${esc(r.name)}" ${this._bookHit(r) ? "" : "hidden"}><button data-act="${show?"rb-feature":"rb-open"}" data-name="${esc(r.name)}">${this._thumb(r)}<span class="rt"><b>${esc(r.name)}</b><small>${esc([this._kindNames(r), this._time(r.minutes), this._forN(r.servings, r.makes)].join(" · "))}</small></span></button>
          <button class="star ${r.favorite ? "on" : ""}" data-act="rb-star" data-name="${esc(r.name)}" aria-pressed="${!!r.favorite}" aria-label="${esc(b.fav)}: ${esc(r.name)}">${r.favorite ? "★" : "☆"}</button></div>`)
      .join("");
    const none = all.some((r) => this._bookHit(r));
    return `${start}${head}<input data-booksearch data-input="rbq" type="search" placeholder="${esc(b.search)}" aria-label="${esc(b.search)}" value="${esc(this._in.rbq || "")}">${this._webPanel()}${this._weekPicker()}<div data-spot>${this._feature(lead)}</div>${filters}
        <div class="recs">${rows}</div><div class="empty" data-nohits ${none ? "hidden" : ""}>${esc(b.noHits)}</div>${bin}</div>`;
  }

  /** Slettede opskrifter, der kan hentes tilbage i 30 dage. */
  _bookBin() {
    const b = this.t.bk;
    const off = this._busy ? "disabled" : "";
    const rows = (this._book.bin || [])
      .map((r) => {
        const sure = this._rb.binSure === r.id;
        const left = r.days_left === 1 ? b.dayLeft : b.daysLeft.replace("{n}", r.days_left);
        return `<div class="rec binned"><span class="binrow">${this._thumb(r)}<span class="rt"><b>${esc(r.name)}</b><small>${esc(`${this._kindNames(r)} · ${left}`)}</small></span></span>
          <span class="acts"><button class="btn primary" data-act="rb-restore" data-id="${esc(r.id)}" ${off}>${this._icon("restore")}${esc(b.restore)}</button>
          <button class="btn ${sure ? "on warn" : ""}" data-act="rb-bin-gone" data-id="${esc(r.id)}" ${off}>${esc(sure ? b.binSure : b.binGone)}</button></span></div>`;
      })
      .join("");
    return `${this._backHead(b.bin)}<p>${esc(b.binHint)}</p>${rows ? `<div class="recs">${rows}</div>` : `<div class="empty">${esc(b.binEmpty)}</div>`}`;
  }

  _thumb(r) {
    return `<span class="thumb">${this._kindIcon(r.kind)}${r.picture ? `<img src="${esc(this._pic(r.picture))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">` : ""}</span>`;
  }

  _bookHit(r) {
    const f = this._rb;
    if (f.quick20 && !(r.minutes > 0 && r.minutes <= 20)) return false;
    if (f.fav && !r.favorite) return false;
    if (f.kind && !this._kinds(r).includes(f.kind)) return false;
    if ([...f.tags].some((x) => !r.tags.includes(x))) return false;
    const words = (this._in.rbq || "").toLowerCase().split(/\s+/).filter(Boolean);
    const text = [r.name, ...r.shown, ...r.tags].join(" ").toLowerCase();
    return words.every((w) => text.includes(w));
  }

  // Mens man skriver, skjules rækkerne bare. Så mister feltet ikke markøren.
  _bindActions(root) {
    root.querySelectorAll("[data-act]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        // Kun det inderste: en knap inde i en række må ikke også krydse rækken af.
        if (ev.target.closest("[data-act]") !== el) return;
        if (ev.target !== el && ev.target.closest("input, select, textarea")) return;
        // Nogle telefoner lader markøren stå i feltet, når man trykker på en knap. Så blev kortet
        // ikke tegnet om, og det, der lige var gemt, stod der stadig.
        const field = this.shadowRoot.activeElement;
        if (field && field !== el && /^(INPUT|TEXTAREA|SELECT)$/.test(field.tagName)) field.blur();
        this._act(el);
      })
    );
  }

  _wireSpot(root) {
    root.querySelectorAll("[data-grocery]").forEach(el=>el.addEventListener("change",()=>{
      const checks=this._prepFor(this._recipe(el.dataset.name)).checks;
      if(el.checked) checks.add(+el.dataset.grocery); else checks.delete(+el.dataset.grocery);
    }));
    root.querySelector("[data-destination]")?.addEventListener("change",e=>{this._destination=e.target.value;});
    for(const field of root.querySelectorAll("[data-chef-note],[data-rating]")) field.addEventListener("input",e=>{
      const status=root.querySelector("[data-note-status]");
      try {
        if(!this._studio.key) throw Error();
        localStorage.setItem(this._studio.key+(field.hasAttribute("data-rating")?".rating.":".note.")+e.target.dataset.name,e.target.value);
        status.textContent=this._lang()==="da"?"Gemt lokalt":"Saved locally";
      } catch { status.textContent=this._lang()==="da"?"Ikke gemt. Kopiér teksten.":"Unsaved. Copy the text."; }
    });
  }

  _bookFilter() {
    let hits = 0;
    this.shadowRoot.querySelectorAll("[data-rec]").forEach((row) => {
      const r = this._recipe(row.dataset.rec);
      row.hidden = !r || !this._bookHit(r);
      if (!row.hidden) hits += 1;
    });
    const none = this.shadowRoot.querySelector("[data-nohits]");
    if (none) none.hidden = hits > 0;
    const spot=this.shadowRoot.querySelector("[data-spot]");
    if(spot && !this._studio.hide && this._studio.theme!=="classic") {
      const first=this.shadowRoot.querySelector("[data-rec]:not([hidden])");
      const name=first?.dataset.rec;
      this._rb.feature=name;
      this.shadowRoot.querySelectorAll("[data-rec]").forEach(row=>row.classList.toggle("chosen",row===first));
      spot.innerHTML=this._feature(this._recipe(name));
      this._wireSpot(spot);
      this._bindActions(spot);
    }
  }

  _bookAdd(job) {
    const b = this.t.bk;
    const off = this._busy || (job && job.state === "reading") ? "disabled" : "";
    const pics = this._pages
      .map((x, i) => `<span class="bon"><img src="${esc(x.url)}" alt="${i + 1}"><b>${i + 1}</b><button data-act="rb-page-drop" data-i="${i}" aria-label="${esc(this.t.receiptDrop)}" ${off}>×</button></span>`)
      .join("");
    const file = (icon, text, attrs) => `<label class="btn filebtn ${off}">${this._icon(icon)}${esc(text)}<input type="file" accept="image/*" ${attrs} data-recipe-file ${off}></label>`;
    return `${this._backHead(b.add)}
        <div class="panel"><h4 style="margin-top:0">🔗 ${esc(b.fromLink)}</h4>
          <input data-input="rburl" data-enter="rb-fetch" type="url" inputmode="url" autocapitalize="off" autocorrect="off" placeholder="${esc(b.linkHint)}" aria-label="${esc(b.linkHint)}" value="${esc(this._in.rburl || "")}">
          <div class="acts"><button class="btn primary" data-act="rb-fetch" ${off}>${esc(b.fetch)}</button></div></div>
        <div class="panel"><h4 style="margin-top:0">💬 ${esc(this.m.fromText)}</h4>
          <textarea data-input="rbtext" rows="3" placeholder="${esc(this.m.textHint)}" aria-label="${esc(this.m.textHint)}">${esc(this._in.rbtext || "")}</textarea>
          <div class="acts"><button class="btn primary" data-act="rb-text" ${off}>${esc(this.m.textRead)}</button></div></div>
        <div class="panel"><h4 style="margin-top:0">📷 ${esc(b.fromPhoto)}</h4><p>${esc(b.photoHint.replace("{max}", MAX_PAGES))}</p>
          ${pics ? `<div class="bons">${pics}</div>` : ""}
          <div class="acts">${file("camera", b.camera, 'capture="environment"')}${file("image-multiple-outline", b.pick, "multiple")}
          ${pics ? `<button class="btn primary" data-act="rb-read" ${off}>${esc(b.read)}</button>` : ""}</div></div>
        <div class="acts"><button class="btn" data-act="rb-write">${this._icon("pencil-outline")}${esc(b.write)}</button></div>`;
  }

  _pageAdd(files) {
    const room = MAX_PAGES - this._pages.length;
    for (const file of files.slice(0, room)) this._pages.push({ file, url: URL.createObjectURL(file), id: "" });
    if (files.length > room) this._say(this.t.receiptFull.replace("{max}", MAX_PAGES), true);
    this._render();
  }

  _pageDrop(index) {
    const gone = index == null ? this._pages.splice(0) : this._pages.splice(index, 1);
    for (const x of gone) URL.revokeObjectURL(x.url);
  }

  _import(data) {
    // AI'en kan være minutter om det. Sensoren viser, hvor langt den er, så kortet venter ikke.
    this._menu("import_recipe", data, true).catch((err) => {
      if (err && err.code === 3) return; // forbindelsen røg, men Home Assistant læser videre
      // Gik det galt, skal man ikke finde linket eller beskeden frem igen
      if (data.url && !this._in.rburl) this._in.rburl = data.url;
      if (data.text && !this._in.rbtext) this._in.rbtext = data.text;
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    });
    this._rb = { ...this._rb, view: "list" };
    this._say(this.t.bk.sent);
  }

  async _readPages() {
    if (!this._pages.length || this._busy) return;
    this._busy = true;
    this._render();
    try {
      await this._upload(this._pages);
      this._import({ image: this._pages.map((x) => x.id) });
      this._pageDrop();
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  /** Åbn formularen med en opskrift: tom, et udkast, en der skal rettes, eller to blandet. */
  _fillForm(r, replaces = "", back = "rb-list") {
    this._photoDrop();
    Object.assign(this._in, {
      rbname: r.name || "",
      rbmin: r.minutes ? String(r.minutes) : "",
      rbserv: r.servings ? this._num(r.servings) : "",
      rbmakes: r.makes || "",
      rbing: (r.ingredients || []).join("\n"),
      rbsteps: (r.steps || []).join("\n"),
      rbsource: r.source || "",
      rbowntag: "",
    });
    this._rb = {
      ...this._rb,
      view: "form",
      form: { kinds: new Set(this._kinds(r)), photo: null, tags: new Set(r.tags || []), picture: r.picture || "", description: r.description || "", missing: r.missing || [], unread: r.unread || [], warn: !!r.warn, replaces, back, draft: !!r.missing },
    };
    this._render();
  }

  _bookForm() {
    const b = this.t.bk;
    const f = this._rb.form;
    const v = (k) => this._in[k] || "";
    const need = (k) => f.missing.includes(k);
    const field = (key, label, html) => `<label class="field ${need(key) ? "need" : ""}">${esc(label)}${need(key) ? `<em>${esc(b.missing)}</em>` : ""}${html}</label>`;
    const known = (this._book.tags || []).map((x) => x.value);
    const tags = [...known, ...[...f.tags].filter((x) => !known.includes(x))]
      .map((x) => `<button class="${f.tags.has(x) ? "on" : ""}" data-act="rb-formtag" data-tag="${esc(x)}" aria-pressed="${f.tags.has(x)}">${esc(this._tagName(x))}</button>`)
      .join("");
    return `${this._backHead(f.replaces ? b.edit : b.add, f.back)}
        ${f.draft ? `<div class="note">${esc(b.checkForm)}</div>` : ""}
        ${f.warn ? `<div class="error">${esc(b.mixScaled)}</div>` : ""}
        ${f.unread.length ? `<div class="error">${esc(b.unread)}<br>${f.unread.map((x) => `• ${esc(x)}`).join("<br>")}</div>` : ""}
        ${field("name", b.name, `<input data-input="rbname" maxlength="120" value="${esc(v("rbname"))}">`)}
        <label class="field">${esc(b.kind)}</label><div class="filters" style="margin-top:-6px">${(this._book.kinds || []).map((k) => `<button class="${f.kinds.has(k.value) ? "on" : ""}" data-act="rb-formkind" data-kind="${k.value}" aria-pressed="${f.kinds.has(k.value)}">${this._kindIcon(k.value)} ${esc(k.label)}</button>`).join("")}</div>
        ${this._formPicture(f)}
        <div class="two">${field("servings", b.servings, `<input data-input="rbserv" inputmode="decimal" value="${esc(v("rbserv"))}">`)}
          ${field("makes", b.makes, `<input data-input="rbmakes" maxlength="30" value="${esc(v("rbmakes"))}">`)}</div>
        ${field("minutes", b.minutes, `<input data-input="rbmin" inputmode="numeric" value="${esc(v("rbmin"))}">`)}
        ${field("ingredients", b.ingredients, `<textarea data-input="rbing" rows="10">${esc(v("rbing"))}</textarea>`)}
        ${field("steps", b.steps, `<textarea data-input="rbsteps" rows="8">${esc(v("rbsteps"))}</textarea>`)}
        ${field("source", b.source, `<input data-input="rbsource" value="${esc(v("rbsource"))}">`)}
        <label class="field">${esc(b.tags)}</label><div class="filters" style="margin-top:-6px">${tags}</div>
        <div class="two"><input data-input="rbowntag" data-enter="rb-owntag" maxlength="30" placeholder="${esc(b.ownTag)}" aria-label="${esc(b.ownTag)}" value="${esc(v("rbowntag"))}"><button class="btn" data-act="rb-owntag" style="justify-content:center">${this._icon("plus")}${esc(b.ownTag)}</button></div>
        <p>${esc(b.offMenu)}</p>
        <div class="acts"><button class="btn primary" data-act="rb-save" ${this._busy ? "disabled" : ""}>${esc(b.save)}</button><button class="link" data-act="${f.back}">${esc(this.t.cancel)}</button></div>`;
  }

  /** Billedet er valgfrit. Et nyt lægges først op, når opskriften gemmes. */
  _formPicture(f) {
    const b = this.t.bk;
    const off = this._busy ? "disabled" : "";
    const src = f.photo ? f.photo.url : f.picture ? this._pic(f.picture) : "";
    const file = (icon, text, attrs) => `<label class="btn filebtn ${off}">${this._icon(icon)}${esc(text)}<input type="file" accept="image/*" ${attrs} data-recipe-picture ${off}></label>`;
    return `<label class="field">${esc(b.picture)}</label><div class="formpic" style="margin-top:-6px">${src ? `<img src="${esc(src)}" alt="" referrerpolicy="no-referrer" onerror="this.remove()">` : ""}
        <div class="acts">${file("camera", b.camera, 'capture="environment"')}${file("image-outline", src ? b.pictureOther : b.pictureNew, "")}
        ${src ? `<button class="link" data-act="rb-photo-drop" ${off}>${esc(b.pictureGone)}</button>` : ""}</div><small>${esc(b.pictureHint)}</small></div>`;
  }

  _photoDrop() {
    const f = this._rb.form;
    if (!f || !f.photo) return false;
    URL.revokeObjectURL(f.photo.url);
    f.photo = null;
    return true;
  }

  async _photoPick(file) {
    const f = this._rb.form;
    if (!f) return;
    try {
      const blob = await this._smallPicture(file);
      if (this._rb.form !== f) return; // formularen er lukket imens
      this._photoDrop();
      f.photo = { blob, url: URL.createObjectURL(blob) };
    } catch (err) {
      this._say(this.t.receiptBadImage, true);
    }
    this._render();
  }

  // Et foto fylder let 5 MB. 1200 punkter er rigeligt her, og stedet, det er taget, kommer ikke med.
  async _smallPicture(file) {
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      const k = Math.min(1, 1200 / Math.max(img.naturalWidth, img.naturalHeight));
      const canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(img.naturalWidth * k));
      canvas.height = Math.max(1, Math.round(img.naturalHeight * k));
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#fff"; // en gennemsigtig baggrund bliver ellers sort
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.85));
      if (!blob || !blob.size) throw new Error("toBlob");
      return blob;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  /** Send en fil til MenuMate, og få svaret. */
  async _post(path, body) {
    const res = await this._hass.fetchWithAuth(path, { method: "POST", body });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || `HTTP ${res.status}`);
    return data;
  }

  async _saveRecipe() {
    const b = this.t.bk;
    const f = this._rb.form;
    const v = (k) => (this._in[k] || "").trim();
    const number = (k) => Number(v(k).replace(",", "."));
    const minutes = Math.round(number("rbmin"));
    if (v("rbowntag")) f.tags.add(v("rbowntag").toLowerCase());
    if (!v("rbname") || !(minutes > 0) || !(number("rbserv") > 0) || !v("rbing")) {
      f.missing = [["name", v("rbname")], ["minutes", minutes > 0], ["servings", number("rbserv") > 0], ["ingredients", v("rbing")]].filter((x) => !x[1]).map((x) => x[0]);
      this._say(b.fill, true);
      this._render();
      return;
    }
    if (this._busy) return;
    if (f.photo) {
      this._busy = true;
      this._render();
      try {
        f.picture = (await this._post("/api/menumate/pictures", f.photo.blob)).picture;
        this._photoDrop(); // lagt op: skal ikke sendes igen, hvis navnet fx er brugt
      } catch (err) {
        this._busy = false;
        this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
        this._render();
        return;
      }
      this._busy = false;
    }
    const data = { name: v("rbname"), minutes, servings: number("rbserv"), makes: v("rbmakes"), ingredients: v("rbing"), steps: v("rbsteps"), kind: [...f.kinds], tags: [...f.tags], source: v("rbsource"), picture: f.picture, description: f.description };
    if (f.replaces) data.replaces = f.replaces;
    const ok = await this._call("menumate", "add_recipe", data, b.saved);
    if (!ok) return; // fx et navn, der er brugt: det skrevne bliver stående
    this._rb = { ...this._rb, view: "open", name: data.name.split(/\s+/).join(" "), form: null, plan: null };
    if (f.draft) this._call("menumate", "clear_recipe_draft", {}, null);
    this._render();
  }

  _listLines(lines) {
    // Overskrifter tæller ikke med i trinnenes numre.
    let n = 0;
    return lines.map((x) => (/:$/.test(x) ? `<li class="part">${esc(x.slice(0, -1))}</li>` : `<li value="${++n}">${esc(x)}</li>`)).join("");
  }

  // Ingredienserne, som de vises, med overskriften over hver del.
  _shownParts(r) {
    const out = [];
    let last = "";
    r.shown.forEach((x, i) => {
      const part = (r.sections || [])[i] || "";
      if (part !== last && part) out.push(`${part}:`);
      last = part;
      out.push(x);
    });
    return out;
  }

  _bookOpen(r, dinners) {
    const b = this.t.bk;
    const off = this._busy ? "disabled" : "";
    const link = /^https?:\/\//i.test(r.source);
    const actions = `<div class="acts"><button class="btn primary" data-act="rb-plan" ${off}>${this._icon("cart-plus")}${esc(b.plan)}</button>
        ${this._prefs().version ? `<button class="btn" data-act="rb-share" ${off}>${this._icon("share-variant-outline")}${esc(this.m.share)}</button>` : ""}
        <button class="btn" data-act="rb-edit" ${off}>${this._icon("pencil-outline")}${esc(b.edit)}</button>
        ${this._book.recipes.length > 1 ? `<button class="btn" data-act="rb-mix" ${off}>${this._icon("blender-outline")}${esc(b.mix)}</button>` : ""}
        <button class="btn ${this._rb.sure ? "on warn" : ""}" data-act="rb-remove" ${off}>${this._icon("trash-can-outline")}${esc(this._rb.sure ? b.sure : b.remove)}</button></div>`;
    return `${this._backHead(r.name)}
        ${r.picture ? `<img class="hero-pic" src="${esc(this._pic(r.picture))}" alt="" referrerpolicy="no-referrer" onerror="this.remove()">` : ""}
        <p>${esc([`${this._kindIcon(r.kind)} ${this._kindNames(r)}`, this._time(r.minutes), this._forN(r.servings, r.makes), ...r.tags.map((x) => this._tagName(x))].join(" · "))}</p>
        ${this._allergyBox(r.allergy)}${this._avoidNote(r)}
        ${r.description ? `<p>${esc(r.description)}</p>` : ""}
        ${this._rb.share && this._rb.share.name === r.name ? this._sharePanel(this._rb.share) : this._rb.plan ? this._bookPlan(r, dinners) : actions}
        <h4>${esc(b.ing)}</h4><ul>${this._listLines(this._shownParts(r))}</ul>
        ${r.steps.length ? `<h4>${esc(b.how)}</h4><ol>${this._listLines(r.steps)}</ol>` : ""}
        ${this._bookNutrition(r)}
        ${r.source ? `<p>${link ? `<a href="${esc(r.source)}" target="_blank" rel="noopener noreferrer">${esc(b.open)}</a>` : esc(r.source)}</p>` : ""}`;
  }

  /** Kalorier som på madplanen, og hvad der ikke er regnet med. */
  _bookNutrition(r) {
    const b = this.t.bk;
    const items = r.not_counted || [];
    const left = items.length ? `<div class="nutri-sub">${esc(b.notCounted.replace("{items}", items.join(", ")))}</div>` : "";
    if (r.nutrition) return `${this._nutrition(r)}${left}`;
    return r.nutrition === null ? `<h4>${esc(this.t.nutrition)}</h4><div class="nutri-sub">${esc(b.noNutrition)}</div>${left}` : "";
  }

  _avoidNote(r) {
    const items = r.avoid || [];
    return items.length ? `<div class="error">⚠️ ${esc(this.t.bk.avoid.replace("{items}", items.join(", ")))}</div>` : "";
  }

  /** Filen hentes med en underskrevet adresse, så det også virker i Home Assistants app. */
  async _saveFile() {
    try {
      const signed = await this._hass.callWS({ type: "auth/sign_path", path: "/api/menumate/recipes" });
      const link = document.createElement("a");
      link.href = this._hass.hassUrl ? this._hass.hassUrl(signed.path) : signed.path;
      link.target = "_blank";
      link.download = `menumate-${this._lang() === "da" ? "opskrifter" : "recipes"}-${this._todayIso()}.json`;
      link.style.display = "none";
      document.body.appendChild(link);
      link.dispatchEvent(new MouseEvent("click", { bubbles: false }));
      link.remove();
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    }
  }

  async _loadFile(file) {
    const b = this.t.bk;
    this._busy = true;
    this._render();
    try {
      const got = await this._post("/api/menumate/recipes", file);
      const text = b.fileDone.replace("{added}", got.added).replace("{same}", got.same);
      this._say(got.failed ? `${text}. ${b.fileFailed.replace("{n}", got.failed)}` : text, !!got.failed);
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _longDay(iso) {
    const f = this._fmtDate(iso);
    return `${f.weekday} ${f.day}. ${f.month}`;
  }

  _bookPlan(r, dinners) {
    const b = this.t.bk;
    const p = this._rb.plan;
    const today = this._todayIso();
    const on = dinners.find((d) => d.date === p.day);
    const kinds = this._kinds(r);
    const as = kinds.includes(p.as) ? p.as : kinds[0];
    const days = Array.from({ length: 28 }, (_, i) => this._shiftDays(today, i))
      .map((iso) => {
        const d = dinners.find((x) => x.date === iso);
        return `<option value="${iso}" ${iso === p.day ? "selected" : ""}>${esc(iso === today ? this.t.today : this._longDay(iso))}${d ? ` · ${esc(d.dish)}` : ""}</option>`;
      })
      .join("");
    return `<div class="panel"><label class="field">${esc(b.planDay)}<select data-select="rb-day">${days}</select></label>
        <label class="field">${esc(b.planPeople)}${r.makes ? ` (${esc(r.makes)})` : ""}<input data-input="rbpeople" data-enter="rb-plan-go" inputmode="decimal" value="${esc(this._in.rbpeople || "")}"><small>${esc(b.planNote.replace("{n}", this._forN(r.servings, r.makes)))}</small></label>
        ${kinds.length > 1 ? `<label class="field">${esc(b.planAs)}<select data-select="rb-as">${kinds.map((k) => `<option value="${k}" ${k === as ? "selected" : ""}>${esc(this._kindName(k))}</option>`).join("")}</select></label>` : ""}
        ${as === "dinner" && on && !on.cooked ? `<label class="mixrow"><input type="checkbox" data-mix="swap" ${p.swap ? "checked" : ""}>${esc(b.planSwap.replace("{dish}", on.dish))}</label>` : ""}
        <div class="acts"><button class="btn primary" data-act="rb-plan-go" ${this._busy ? "disabled" : ""}>${esc(b.planGo)}</button><button class="link" data-act="rb-plan-close">${esc(this.t.cancel)}</button></div></div>`;
  }

  async _planGo() {
    const b = this.t.bk;
    const r = this._recipe(this._rb.name);
    const p = this._rb.plan;
    const people = Number((this._in.rbpeople || "").trim().replace(",", "."));
    if (!r || !(people > 0)) return this._say(b.planPeople, true);
    const data = { name: r.name, date: p.day, people };
    if (this._kinds(r).length > 1) data.kind = p.as || this._kinds(r)[0];
    if (p.swap) data.replace_dinner = true;
    const ok = await this._call("menumate", "plan_recipe", data, b.planned.replace("{day}", this._longDay(p.day)));
    if (!ok) return;
    this._rb = { ...this._rb, plan: null };
    if (!["recipes"].includes(this._config.view)) this._tab = "menu";
    this._render();
  }

  // --- bland to opskrifter ---

  _mixPart(r) {
    // Alt er valgt fra start. Overskrifter vælger hele delen til og fra.
    return { name: r.name, times: "1", ing: new Set(r.ingredients.map((_, i) => i)), steps: new Set(r.steps.map((_, i) => i)) };
  }

  _bookMix(first) {
    const b = this.t.bk;
    const m = this._rb.mix;
    const others = this._book.recipes.filter((r) => r.name !== first.name);
    const second = m.second && this._recipe(m.second.name);
    const list = (r, part, side) => {
      const rows = (kind, lines, chosen) =>
        lines
          .map((x, i) => `<label class="mixrow ${/:$/.test(x) ? "part" : ""}"><input type="checkbox" data-mix="${kind}" data-side="${side}" data-i="${i}" ${chosen.has(i) ? "checked" : ""}><span>${esc(x)}</span></label>`)
          .join("");
      return `<div class="panel"><h4 style="margin-top:0">${this._kindIcon(r.kind)} ${esc(r.name)}</h4>
          <label class="field">${esc(b.mixTimes)}<input data-input="rbtimes${side}" inputmode="decimal" value="${esc(this._in[`rbtimes${side}`] ?? "1")}"></label>
          <div class="acts"><button class="btn" data-act="rb-mix-all" data-side="${side}">${esc(b.mixAll)}</button><button class="btn" data-act="rb-mix-none" data-side="${side}">${esc(b.mixNone)}</button></div>
          <h4>${esc(b.ing)}</h4>${rows("ing", r.ingredients, part.ing)}
          ${r.steps.length ? `<h4>${esc(b.how)}</h4>${rows("steps", r.steps, part.steps)}` : ""}</div>`;
    };
    return `${this._backHead(b.mixTitle, "rb-reopen")}<p>${esc(b.mixHint)}</p>
        ${list(first, m.first, "first")}
        <label class="field">${esc(b.mixPick)}<select data-select="rb-other"><option value="">–</option>${others.map((r) => `<option value="${esc(r.name)}" ${second && r.name === second.name ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</select></label>
        ${second ? list(second, m.second, "second") : ""}
        <div class="acts"><button class="btn primary" data-act="rb-mix-go" ${second ? "" : "disabled"}>${esc(b.mixGo)}</button></div>`;
  }

  _mixTick(box) {
    if (box.dataset.mix === "swap") {
      this._rb.plan.swap = box.checked;
      return;
    }
    const part = this._rb.mix[box.dataset.side];
    const r = part && this._recipe(part.name);
    if (!r) return;
    const lines = box.dataset.mix === "ing" ? r.ingredients : r.steps;
    const chosen = part[box.dataset.mix];
    const from = Number(box.dataset.i);
    let to = from;
    if (/:$/.test(lines[from])) while (to + 1 < lines.length && !/:$/.test(lines[to + 1])) to += 1;
    for (let i = from; i <= to; i++) box.checked ? chosen.add(i) : chosen.delete(i);
    box.blur();
    this._render();
  }

  _mixGo() {
    const b = this.t.bk;
    const m = this._rb.mix;
    const parts = [m.first, m.second].map((part, n) => {
      const r = this._recipe(part.name);
      const times = Number(String(this._in[n ? "rbtimessecond" : "rbtimesfirst"] ?? "1").trim().replace(",", ".")) || 1;
      const pick = (lines, chosen) => {
        // En overskrift er kun med, når noget under den er valgt.
        const out = [];
        let head = "";
        lines.forEach((x, i) => {
          if (/:$/.test(x)) head = x;
          else if (chosen.has(i)) {
            if (head) out.push(head);
            head = "";
            out.push(x);
          }
        });
        return out;
      };
      const title = `${r.name.replace(/[\d½¼¾⅓⅔⅛:]/g, "").replace(/\s+/g, " ").trim().slice(0, 55) || (n ? "B" : "A")}:`;
      const label = (lines) => (lines.length && !/:$/.test(lines[0]) ? [title, ...lines] : lines);
      const frac = { "¼": 0.25, "½": 0.5, "¾": 0.75 };
      const scale = (x) =>
        times === 1
          ? x
          : x.replace(/^(\d+(?:[.,]\d+)?)?([¼½¾])?(?= )/, (q, n, f) => (q ? this._num((Number((n || "0").replace(",", ".")) + (frac[f] || 0)) * times) : q));
      return { r, times, ing: label(pick(r.ingredients, part.ing)).map(scale), steps: label(pick(r.steps, part.steps)) };
    });
    if (parts.some((p) => !p.ing.length)) return this._say(b.mixEmpty, true);
    const [x, y] = parts;
    this._fillForm({
      name: `${x.r.name} + ${y.r.name}`.slice(0, 120),
      minutes: x.r.minutes + y.r.minutes,
      servings: x.r.servings,
      makes: x.r.makes,
      kinds: this._kinds(x.r),
      tags: [...new Set([...x.r.tags, ...y.r.tags])],
      picture: x.r.picture,
      ingredients: [...x.ing, ...y.ing],
      steps: [...x.steps, ...y.steps],
      warn: parts.some((q) => q.times !== 1 && q.steps.some((line) => /\d/.test(line))),
    }, "", "rb-remix");
  }

  _bookSelect(sel) {
    if (sel.dataset.select === "rb-day") this._rb.plan = { ...this._rb.plan, day: sel.value, swap: false };
    else if (sel.dataset.select === "rb-as") this._rb.plan = { ...this._rb.plan, as: sel.value, swap: false };
    else {
      const r = this._recipe(sel.value);
      this._rb.mix.second = r ? this._mixPart(r) : null;
      this._in.rbtimessecond = "1";
    }
    this._render();
  }

  _bookAct(el) {
    const { act, name, kind, tag, side, id, item } = el.dataset;
    const b = this.t.bk;
    this._blur();
    const go = (changes) => {
      if (changes.form === null) this._photoDrop();
      this._rb = { ...this._rb, sure: false, binSure: "", ...changes };
      this._render();
    };
    const toggle = (set, x) => {
      const next = new Set(set);
      next.has(x) ? next.delete(x) : next.add(x);
      return next;
    };
    switch (act) {
      case "rb-style": {
        const st=this._studioSettings();
        if(["gold","green","light","classic","ocean","berry"].includes(id)) st.theme=id;
        else if(["favorites","compact","hide"].includes(id)) st[id]=!st[id];
        if(id==="favorites") this._rb.fav=st.favorites;
        this._picker=true;
        try {
          if(!st.key) throw Error();
          localStorage.setItem(st.key,JSON.stringify(st));
        } catch { this._say(this._lang()==="da"?"Kun i dette vindue":"Only in this window"); }
        return go({});
      }
      case "rb-upload-note":
      case "rb-download-note":return this._accountNote(name,act==="rb-upload-note");
      case "rb-suggest":return this._searchSites(true);
      case "rb-accept":return this._acceptMeals();
      case "rb-week": return this._saveWeek();
      case "rb-web": return this._searchSites();
      case "rb-clear-web": this._web=null; delete this._in.rbweb; return go({});
      case "rb-web-import": {
        const result=this._web?.results?.[+el.dataset.i];
        if(!result || this._book.draft) return;
        this._web=null;
        return this._import({url:result.url,structured_only:true});
      }
      case "rb-feature": {
        go({feature:name});
        this.shadowRoot.querySelector("[data-spot]")?.scrollIntoView({block:"nearest"});
        return;
      }
      case "rb-send-items": return this._sendItems(this._recipe(name));
      case "rb-feature-edit": this._rb.name=name; return this._fillForm(this._recipe(name),name,"rb-list");
      case "rb-feature-plan": {
        const r=this._recipe(name);
        this._in.rbpeople=this._num(this._prepFor(r).n);
        return go({view:"open",name,share:null,plan:{day:this._todayIso(),swap:false}});
      }
      case "rb-part":
      case "rb-more":
      case "rb-less": {
        const p=this._prepFor(this._recipe(name));
        if(act==="rb-part") p.tab=id;
        else p.n=Math.max(1,Math.min(100,p.n+(act==="rb-more"?1:-1)));
        return go({feature:name});
      }
      case "rb-list": return go({ view: "list", plan: null, form: null });
      case "rb-add": return go({ view: "add" });
      case "rb-quick20": return go({ quick20: !this._rb.quick20 });
      case "rb-kind": return go({ kind, quick20: !!kind && this._rb.quick20, fav: false, tags: new Set() });
      case "rb-favs": return go({ fav: !this._rb.fav });
      case "rb-tag": return go({ tags: toggle(this._rb.tags, tag) });
      case "rb-open": return go({ view: "open", name, plan: null, share: null });
      case "rb-reopen": return go({ view: "open", plan: null, form: null });
      case "rb-remix": return go({ view: "mix", form: null });
      case "rb-star": {
        const r = this._recipe(name);
        return this._call("menumate", "mark_recipe", { name, favorite: !(r && r.favorite) }, null);
      }
      case "rb-fetch": {
        const url = (this._in.rburl || "").trim();
        if (!url) return this._say(b.linkHint, true);
        delete this._in.rburl;
        return this._import({ url });
      }
      case "rb-text": {
        const text = (this._in.rbtext || "").trim();
        if (!text) return this._say(this.m.textHint, true);
        delete this._in.rbtext;
        return this._import({ text: text.slice(0, 14000) });
      }
      case "rb-share": return this._shareOpen(this._rb.name);
      case "rb-share-link": return go({ share: { ...this._rb.share, link: Number(el.dataset.i) } });
      case "rb-share-send": return this._shareSend(this._rb.share);
      case "rb-share-copy": return this._copy(this._rb.share.links[this._rb.share.link].url).then((ok) => this._say(ok ? this.m.shareCopied : this.t.failed, !ok));
      case "rb-share-stop": return this._call("menumate", "stop_sharing_recipe", { name: this._rb.share.name }, this.m.shareStopped).then((ok) => ok && go({ share: null }));
      case "rb-share-close": return go({ share: null });
      case "rb-read": return this._readPages();
      case "rb-page-drop":
        this._pageDrop(Number(el.dataset.i));
        return this._render();
      case "rb-look": return this._fillForm(this._book.draft);
      case "rb-discard": return this._call("menumate", "clear_recipe_draft", {}, null);
      case "rb-write": return this._fillForm({});
      case "rb-edit": {
        const r = this._recipe(this._rb.name);
        return r && this._fillForm(r, r.name, "rb-reopen");
      }
      case "rb-formkind":
        // Der skal altid være mindst én type.
        if (!(this._rb.form.kinds.size === 1 && this._rb.form.kinds.has(kind))) this._rb.form.kinds = toggle(this._rb.form.kinds, kind);
        return this._render();
      case "rb-photo-drop":
        // Et nyt billede fortrydes først. Var der et i forvejen, kommer det tilbage.
        if (!this._photoDrop()) this._rb.form.picture = "";
        return this._render();
      case "rb-formtag":
        this._rb.form.tags = toggle(this._rb.form.tags, tag);
        return this._render();
      case "rb-owntag": {
        const text = this._take("rbowntag").trim().toLowerCase();
        if (text) this._rb.form.tags.add(text);
        return this._render();
      }
      case "rb-save": return this._saveRecipe();
      case "rb-remove":
        if (!this._rb.sure) return go({ sure: true });
        return this._call("menumate", "remove_recipe", { name: this._rb.name }, b.removed).then((ok) => ok && go({ view: "list" }));
      case "rb-save-file": return this._saveFile();
      case "rb-bin": return go({ view: "bin" });
      case "rb-restore": return this._call("menumate", "restore_recipe", { id }, b.restored);
      case "rb-bin-gone":
        if (this._rb.binSure !== id) return go({ binSure: id });
        return this._call("menumate", "delete_binned_recipe", { id }, b.binDone);
      case "rb-plan": {
        const r = this._recipe(this._rb.name);
        this._in.rbpeople = this._num(r.servings);
        return go({ plan: { day: this._todayIso(), swap: false } });
      }
      case "rb-plan-close": return go({ plan: null });
      case "rb-plan-go": return this._planGo();
      case "rb-mix":
        this._in.rbtimesfirst = "1";
        return go({ view: "mix", mix: { first: this._mixPart(this._recipe(this._rb.name)), second: null } });
      case "rb-mix-all":
      case "rb-mix-none": {
        const part = this._rb.mix[side];
        const all = this._mixPart(this._recipe(part.name));
        Object.assign(part, act === "rb-mix-all" ? { ing: all.ing, steps: all.steps } : { ing: new Set(), steps: new Set() });
        return this._render();
      }
      case "rb-mix-go": return this._mixGo();
      case "rb-x-open":
        this._open.has(`x${id}`) ? this._open.delete(`x${id}`) : this._open.add(`x${id}`);
        return this._render();
      case "rb-x-have":
      case "rb-x-lack": {
        const data = { id, have: act === "rb-x-have" };
        if (item) data.item = item;
        return this._call("menumate", "planned_recipe_have", data, null);
      }
      case "rb-x-done": return this._call("menumate", "planned_recipe_done", { id, done: el.dataset.on === "1" }, el.dataset.on === "1" ? b.madeDone : null);
      case "rb-x-off": return this._call("menumate", "unplan_recipe", { id }, b.offDone);
      default: return undefined;
    }
  }

  /** En opskrift, der er lagt på en dag, fx en dessert under aftensmaden. */
  _extraTile(x) {
    const b = this.t.bk;
    const off = this._busy ? "disabled" : "";
    const open = this._open.has(`x${x.id}`);
    const cost = x.estimated_cost ? ` · ${this.t.cost} ${this._fmtPrice(x.estimated_cost)}` : "";
    const where = { staple: b.staple, pantry: b.stock, buy: b.buy };
    const rows = (x.check || [])
      .map((c) => `<div class="haverow"><span>${esc(c.text)}<small>${esc(c.have === false ? b.onList : where[c.status])}</small></span>
          <button class="btn ${c.have === true ? "on" : ""}" data-act="rb-x-have" data-id="${esc(x.id)}" data-item="${esc(c.key)}" aria-pressed="${c.have === true}" ${off}>${esc(b.have)}</button>
          <button class="btn ${c.have === false ? "on warn" : ""}" data-act="rb-x-lack" data-id="${esc(x.id)}" data-item="${esc(c.key)}" aria-pressed="${c.have === false}" ${off}>${esc(b.lack)}</button></div>`)
      .join("");
    const ask = rows && (x.unanswered || open)
      ? `<div class="havebox ${x.unanswered ? "" : "ok"}"><b>🏠 ${esc(b.haveTitle)}</b><p>${esc(b.haveHint)}</p>${rows}
          ${x.unanswered ? `<div class="acts" style="margin-top:8px"><button class="btn primary" data-act="rb-x-have" data-id="${esc(x.id)}" ${off}>${esc(b.haveAll)}</button></div>` : ""}</div>`
      : "";
    const detail = open
      ? `<div class="detail"><h4>${esc(b.ing)}</h4><ul>${this._listLines(x.ingredients)}</ul>${x.steps.length ? `<h4>${esc(b.how)}</h4><ol>${this._listLines(x.steps)}</ol>` : ""}${this._nutrition(x)}
          <div class="acts" style="margin-top:8px"><button class="btn ${x.done ? "on" : ""}" data-act="rb-x-done" data-id="${esc(x.id)}" data-on="${x.done ? "0" : "1"}" ${off}>${this._icon("pot-steam-outline")}${esc(x.done ? b.unmade : b.made)}</button>
          <button class="btn" data-act="rb-x-off" data-id="${esc(x.id)}" ${off}>${this._icon("calendar-remove-outline")}${esc(b.off)}</button></div></div>`
      : "";
    return `<div class="day xday ${x.done ? "done" : ""}"><button data-act="rb-x-open" data-id="${esc(x.id)}" aria-expanded="${open}"><span class="xi">${this._kindIcon(x.kind)}</span><span><b>${esc(x.dish)}</b><small>${esc(this._longDay(x.date))} · ${esc(b.forN.replace("{n}", this._forN(x.people, x.makes)))}${esc(cost)}</small></span></button>${x.done || !(x.avoid || []).length ? "" : `<div class="xwarn">${this._avoidNote(x)}</div>`}${x.done || !(x.allergy || []).length ? "" : `<div class="xwarn">${this._allergyBox(x.allergy)}</div>`}${ask}${detail}</div>`;
  }

  _day(d, today) {
    const t = this.t;
    const date = this._fmtDate(d.date);
    const isOpen = this._open.has(d.date);
    const picked = this._picked.has(d.date);
    const isToday = d.date === today;
    const deals = d.on_offer || [];
    const meta = [
      isToday ? `<span class="pill today">${esc(t.today)}</span>` : "",
      d.busy && !d.cooked ? `<span class="pill warn">📅 ${esc(d.busy)}</span>` : "",
      d.cook && !d.cooked ? `<span class="pill">👩‍🍳 ${esc(d.cook)}</span>` : "",
      (d.thaw || []).length && !d.cooked && d.date >= today ? `<span class="pill warn">🧊 ${esc(t.thaw)}</span>` : "",
      this._voteCount(d.date) ? `<span class="pill">🗳️ ${this._voteCount(d.date)}</span>` : "",
      (d.allergy || []).length ? `<span class="pill warn">⛔ ${esc(d.allergy.map((x) => x.item).join(", "))}</span>` : "",
      this._partyOn(d.date) ? `<span class="pill">🎉 ${esc(this.h.party)}</span>` : "",
      d.freeze && !d.cooked ? `<span class="pill">🧊 +${d.freeze}</span>` : "",
      d.cold ? `<span class="pill">❄️ ${esc(t.cold)}</span>` : "",
      d.leftovers_from
        ? `<span class="pill deal">${d.frozen ? "🧊 " : this._icon("food-variant")}${esc(d.frozen ? this.h.frozen : t.leftovers)}</span>`
        : `<span class="pill">${this._icon("clock-outline")}${d.minutes} ${esc(t.minutes)}</span>`,
      d.leftovers_for ? `<span class="pill">${this._icon("food-variant")}×2</span>` : "",
      d.estimated_cost !== null && d.estimated_cost !== undefined
        ? `<span class="pill price">${esc(t.cost)} ${esc(this._fmtPrice(d.estimated_cost))}</span>`
        : "",
      d.extra_adults || d.extra_children
        ? `<span class="pill">${this._icon("account-plus-outline")}+${(d.extra_adults || 0) + (d.extra_children || 0)} ${esc((d.extra_adults || 0) + (d.extra_children || 0) === 1 ? t.guest : t.guests)}</span>`
        : "",
      (d.absent || []).length
        ? `<span class="pill">${this._icon("account-minus-outline")}${esc(t.without)} ${esc(d.absent.join(", "))}</span>`
        : "",
      deals.length ? `<span class="pill deal">${this._icon("tag-outline")}${deals.length} ${esc(t.onOffer.toLowerCase())}</span>` : "",
      d.verdict ? `<span class="pill verdict">${esc(t[d.verdict] || d.verdict)}</span>` : "",
      d.own ? `<span class="pill">📖 ${esc(t.ownShort)}</span>` : "",
      (d.title_missing || []).length && !d.cooked ? `<span class="pill warn">⚠️ ${esc(t.titleShort)}</span>` : "",
      d.start_at && isToday && !d.cooked ? `<span class="pill">⏰ ${esc(d.start_at)}</span>` : "",
      d.cooked ? `<span class="pill cooked">${this._icon("check")}${esc(t.cooked)}</span>` : "",
      d.skipped ? `<span class="pill skipped">${esc(t.skipped)}</span>` : "",
    ].join("");
    const lead = this._selecting
      ? `<span class="check">${picked ? this._icon("check") : ""}</span>`
      : `<span class="chev">${this._icon("chevron-down")}</span>`;
    const movable = this._movable(d, today);
    const c = this._confirmMove;
    const moving = this._moveFrom === d.date || (!!c && (c.from === d.date || c.to === d.date));
    const target = !!this._moveFrom && !c && !moving && movable;
    const grip = movable && !this._selecting && !c
      ? `<span class="grip" data-grip="${esc(d.date)}" role="button" tabindex="0" title="${esc(t.dragHint)}" aria-label="${esc(t.moveDay)}">${this._icon("drag")}</span>`
      : "";
    const act = this._selecting ? "pick" : c ? "noop" : this._moveFrom ? (target || moving ? "move-to" : "noop") : "toggle";
    const tail = target ? `<span class="pill movehere">${this._icon("swap-vertical")}${esc(t.moveHere)}</span>` : "";
    const row = `${grip}<button class="row" data-act="${act}" data-date="${esc(d.date)}">
        <span class="date"><b>${esc(date.weekday)}</b><span>${date.day}</span></span>
        <span class="main"><span class="dish">${esc(d.dish)}</span><span class="meta">${meta}</span></span>${tail}${lead}</button>`;
    const detail = isOpen && !this._selecting && !this._moveFrom && !c ? this._detail(d) : "";
    const ask = c && c.to === d.date ? this._confirmBar(this._hass.states[this._ids().menu].attributes.dinners || []) : "";
    return `<div data-day="${esc(d.date)}" data-movable="${movable ? 1 : ""}" class="day ${grip ? "has-grip" : ""} ${moving ? "moving" : ""} ${target ? "target" : ""} ${(this._moveFrom || c) && !target && !moving ? "dim" : ""} ${isToday ? "today" : ""} ${d.skipped ? "skipped" : ""} ${picked ? "picked" : ""} ${isOpen && !this._selecting ? "open" : ""}">${row}${ask}${detail}</div>`;
  }

  _detail(d) {
    const t = this.t;
    // Rækkerne i ``ingredient_info`` hører til rækkerne i ``ingredients``, ét for ét. Ældre menuer
    // har dem ikke, så der falder vi tilbage på at lede efter varens navn i teksten.
    const deals = (d.on_offer || []).map((n) => n.toLowerCase());
    const info = d.ingredient_info || [];
    const ingredients = (d.ingredients || [])
      .map((line, i) => {
        const x = info[i];
        const status = x ? x.status : deals.some((n) => line.toLowerCase().includes(n)) ? "offer" : "none";
        const tag =
          status === "offer"
            ? `${t.tagOffer}${x && x.store ? " · " + x.store : ""}`
            : status === "regular"
              ? `${t.tagRegular}${x && x.store ? " · " + x.store : ""}`
              : status === "pantry"
                ? t.tagPantry
                : "";
        const cls = status === "offer" ? "deal" : status === "pantry" ? "pan" : "";
        return `<li class="${cls}">${esc(line)}${tag ? `<small>${esc(tag)}</small>` : ""}</li>`;
      })
      .join("");
    const temps = (d.core_temps || []).length
      ? `<h4>${esc(t.coreTemp)}</h4><ul class="temps">${d.core_temps.map((x) => `<li>🌡️ ${esc(x)}</li>`).join("")}<small>${esc(t.coreTempHint)}</small></ul>`
      : "";
    const stepKey = `${d.date}|${d.dish}`;
    const done = new Set(this._steps[stepKey] || []);
    const total = (d.steps || []).length;
    const progress = done.size
      ? `<div class="stepsdone">${esc(t.stepsDone.replace("{n}", done.size).replace("{total}", total))}<button class="link" data-act="steps-reset" data-key="${esc(stepKey)}">${esc(t.stepsReset)}</button></div>`
      : "";
    const steps = this._config.show_steps !== false && total
      ? `${temps}<h4>${esc(t.steps)}</h4><div class="acts" style="margin-bottom:8px"><button class="btn primary" data-act="cook-open" data-date="${esc(d.date)}">${this._icon("chef-hat")}${esc(t.cookOpen)}</button></div>${progress}<ol class="steps tick">${d.steps
          .map((s, i) => `<li class="${done.has(i) ? "done" : ""}" data-act="step" data-key="${esc(stepKey)}" data-step="${i}" role="checkbox" aria-checked="${done.has(i)}" tabindex="0"><span class="box">${done.has(i) ? this._icon("check") : ""}</span><span>${esc(s)}</span></li>`)
          .join("")}</ol>`
      : "";
    const verdictBtn = (key, icon, cls = "") =>
      `<button class="btn ${cls} ${d.verdict === key ? "on" : ""}" data-act="rate" data-date="${esc(d.date)}" data-verdict="${key}">${this._icon(icon)}${esc(t[key])}</button>`;
    let who = "";
    if (this._whoFor === d.date) {
      const names = (this._hass.states[this._ids().menu].attributes.household || []).map((p) => p.name);
      const none = this._whoPicked.size === 0;
      who = `<div class="who">${esc(t.who)}<div class="acts" style="margin-top:6px">
        <button class="btn ${none ? "on warn" : ""}" data-act="who-all">${esc(t.everyone)}</button>
        ${names.map((n) => `<button class="btn ${this._whoPicked.has(n) ? "on warn" : ""}" data-act="who" data-name="${esc(n)}">${this._icon(this._whoPicked.has(n) ? "check" : "account-outline")}${esc(n)}</button>`).join("")}
        <button class="btn primary" data-act="dislike-save" data-date="${esc(d.date)}">${esc(none ? t.saveAll : t.saveSome.replace("{n}", this._whoPicked.size))}</button></div></div>`;
    }
    const all = this._hass.states[this._ids().menu].attributes.dinners || [];
    const next = all.find((x) => x.date === this._addDay(d.date));
    let leftovers = "";
    if (d.frozen) {
      leftovers = `<p><b>🧊 ${esc(this.h.frozenMade.replace("{day}", this._hmDay(d.leftovers_from)))}</b></p>`;
    } else if (d.leftovers_from) {
      const from = this._fmtDate(d.leftovers_from);
      leftovers = `<p><b>${esc(t.leftoversFrom)} ${esc(from.weekday)} ${from.day}.</b></p>
        <div class="acts"><button class="btn" data-act="leftovers-off" data-date="${esc(d.leftovers_from)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(t.noLeftovers)}</button></div>`;
    } else if (next && !(next.leftovers_for)) {
      leftovers = `<div class="acts"><button class="btn ${d.leftovers_for ? "on" : ""}" data-act="${d.leftovers_for ? "leftovers-off" : "leftovers-on"}" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("food-variant")}${esc(t.cookDouble)}</button></div>`;
    }
    if (d.leftovers_from) {
      return `<div class="detail">${this._allergyBox(d.allergy, d.date)}${this._cookLine(d)}${leftovers}${this._eatPanel(d)}${this._barBox(d)}
        <h4>${esc(t.rate)}</h4>
        <div class="acts">${verdictBtn("hit", "thumb-up-outline")}${verdictBtn("fine", "emoticon-neutral-outline")}${verdictBtn("dislike", "thumb-down-outline", "warn")}</div>${who}${this._feedbackBox(d)}
        <div class="acts" style="margin-top:8px">
          <button class="btn ${d.cooked ? "on" : ""}" data-act="cooked" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("pot-steam-outline")}${esc(t.cooked)}</button>
          <button class="btn ${d.skipped ? "on warn" : ""}" data-act="skip" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("debug-step-over")}${esc(t.skipped)}</button></div>
        ${this._outButtons(d)}
      </div>`;
    }
    const mismatch = (d.title_missing || []).length && !d.cooked
      ? `<div class="milkbox warnbox">⚠️ ${esc(t.titleMissing.replace("{words}", d.title_missing.join(", ")))}<div class="acts">
          <button class="btn orange" data-act="swap" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(t.swapOne)}</button></div></div>`
      : "";
    const start = d.start_at && !d.cooked && d.date >= this._todayIso()
      ? `<p class="startat">⏰ ${esc(t.startAt.replace("{time}", d.start_at))}</p>${this._cheapOven(d)}`
      : "";
    const own = d.own ? `<p class="owntag">📖 ${esc(t.ownRecipe)}</p>` : "";
    const stepsMissing = (d.steps_missing || []).length && !d.cooked
      ? `<div class="milkbox warnbox">⚠️ ${esc(t.stepsMissing.replace("{items}", d.steps_missing.join(", ")))}${d.date >= this._todayIso() ? d.steps_missing.map((x) => `<div class="missrow"><b>${esc(x)}</b><button class="btn" data-act="miss-have" data-date="${esc(d.date)}" data-name="${esc(x)}" ${this._busy ? "disabled" : ""}>${this._icon("check")}${esc(t.missHave)}</button><button class="btn orange" data-act="miss-buy" data-date="${esc(d.date)}" data-name="${esc(x)}" ${this._busy ? "disabled" : ""}>${this._icon("cart-plus")}${esc(t.missBuy)}</button></div>`).join("") : ""}</div>`
      : "";
    return `<div class="detail">
        ${this._allergyBox(d.allergy, d.cooked ? "" : d.date)}${mismatch}${stepsMissing}${own}${start}${this._cookLine(d)}
        ${this._thawBox(d)}
        ${d.description ? `<p>${esc(d.description)}</p>` : ""}
        ${this._adjustedBox(d)}
        ${this._whyBox(d)}
        ${this._eatPanel(d)}${leftovers}${this._freezeBox(d)}
        ${this._milkNotice(d)}
        ${this._barBox(d)}
        ${this._nutrition(d)}
        <h4>${esc(t.ingredients)}</h4>${(d.on_offer || []).length ? `<div class="dealkey">${esc(t.legendDeal)}</div>` : ""}<ul class="ing">${ingredients}</ul>${steps}
        <h4>${esc(t.rate)}</h4>
        <div class="acts">${verdictBtn("hit", "thumb-up-outline")}${verdictBtn("fine", "emoticon-neutral-outline")}${verdictBtn("dislike", "thumb-down-outline", "warn")}</div>${who}${this._feedbackBox(d)}
        <div class="acts" style="margin-top:8px">
          <button class="btn ${d.cooked ? "on" : ""}" data-act="cooked" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("pot-steam-outline")}${esc(t.cooked)}</button>
          <button class="btn ${d.skipped ? "on warn" : ""}" data-act="skip" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("debug-step-over")}${esc(t.skipped)}</button>
          ${this._movable(d, this._todayIso()) ? `<button class="btn" data-act="move-start" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-vertical")}${esc(t.moveDay)}</button>` : ""}
          ${!d.cooked && d.date >= this._todayIso() ? `<button class="btn" data-act="easy" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("lightning-bolt-outline")}${esc(t.easy)}</button>` : ""}
          ${!d.own && !(d.title_missing || []).length ? `<button class="btn" data-act="recipe-keep" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("book-plus-outline")}${esc(t.keepRecipe)}</button>` : ""}</div>
        ${d.meal_cost != null ? `<p class="mealcost">💰 ${esc(t.mealCost.replace("{cost}", this._fmtPrice(d.meal_cost)).replace("{pp}", this._fmtPrice(d.meal_per_portion)))}</p>` : ""}
        ${this._outButtons(d)}
        ${this._voteBox(d)}
        ${this._alternatives(d)}
        ${!d.cooked && d.date >= this._todayIso() ? this._changeBox(d) : ""}
      </div>`;
  }

  _cooks() {
    return this._prefs().cooks || { on: false };
  }

  _cookLine(d) {
    const t = this.t;
    const cooks = this._cooks();
    if (!cooks.on || d.cooked || d.date < this._todayIso()) return "";
    const opts = [`<option value="" ${d.cook ? "" : "selected"}>${esc(t.cookNone)}</option>`]
      .concat((cooks.people || []).map((p) => `<option value="${esc(p.name)}" ${p.name === d.cook ? "selected" : ""}>${esc(p.name)}</option>`))
      .join("");
    const day = this._fmtDate(d.date).weekday;
    return `<div class="cookline"><span>👩‍🍳 ${esc(t.cookTitle)}</span>
        <select data-select="cook" data-date="${esc(d.date)}" aria-label="${esc(t.cookTitle)}" ${this._busy ? "disabled" : ""}>${opts}</select>
        ${d.cook ? `<button class="btn" data-act="cook-weekly" data-date="${esc(d.date)}" data-name="${esc(d.cook)}" ${this._busy ? "disabled" : ""}>🔁 ${esc(t.cookWeekly.replace("{day}", day))}</button>` : ""}</div>`;
  }

  // Nederst på indkøbslisten og foldet sammen, så den ikke fylder.
  _storePrefs() {
    const t = this.t;
    const s = this._prefs().store_notice;
    if (!s) return "";
    const off = this._busy ? "disabled" : "";
    const phones = this._prefs().phones || [];
    const people = s.people || [];
    const label = (v) => (phones.find((o) => o.value === v) || { label: v.replace(/^notify\.(mobile_app_)?/, "") }).label;
    const chosen = [...new Set(people.flatMap((p) => p.phones))];
    const open = !!this._storeOpen;
    const state = !s.on ? t.storeOff : chosen.length ? `${t.storeOn} · ${chosen.map(label).join(", ")}` : `${t.storeOn} · ${t.storePickFirst}`;
    const head = `<button class="morebtn" data-act="store-fold" aria-expanded="${open}"><b>🛒 ${esc(t.storeTitle)}</b>${this._icon(open ? "chevron-up" : "chevron-down")}<small>${esc(state)}</small></button>`;
    if (!open) return `<div class="storebox">${head}</div>`;
    const toggle = `<button class="btn ${s.on ? "" : "primary"}" data-act="store-toggle" ${off}>${esc(s.on ? t.cookOff : t.cookOn)}</button>`;
    if (!s.on) return `<div class="storebox">${head}<div class="line">${toggle}</div><small class="sub">${esc(t.storeOffHint)}</small></div>`;
    const rows = people
      .map((p) => {
        const chips = p.phones
          .map((v) => `<span class="staple"><span>${esc(label(v))}</span><button class="x" data-act="store-phone-remove" data-id="${esc(p.id)}" data-name="${esc(v)}" aria-label="${esc(t.pantryRemove)}" ${off}>×</button></span>`)
          .join("");
        const rest = phones.filter((o) => !p.phones.includes(o.value));
        const select = rest.length
          ? `<select data-select="store-phone" data-name="${esc(p.id)}" aria-label="${esc(p.name)}" ${off}><option value="" selected>${esc(p.phones.length ? t.storeMore : t.tellPick)}</option>${rest.map((o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join("")}</select>`
          : "";
        return `<div class="line"><span>${esc(t.storeWhen.replace("{name}", p.name))}</span>${chips}${select}</div>`;
      })
      .join("");
    const hint = !people.length ? t.storeNoPerson : !chosen.length ? "" : s.shops ? t.storeHint.replace("{n}", s.shops) : t.storeNoHint;
    return `<div class="storebox">${head}${rows}
        <div class="line">${chosen.length ? `<button class="btn" data-act="store-try" ${off}>${this._icon("send")}${esc(t.storeTry)}</button>` : ""}${toggle}</div>
        ${hint ? `<small class="sub">${esc(hint)}</small>` : ""}</div>`;
  }

  _storePhones(id) {
    const s = this._prefs().store_notice || {};
    return ((s.people || []).find((p) => p.id === id) || { phones: [] }).phones;
  }

  _cooksPrefs() {
    const t = this.t;
    const cooks = this._cooks();
    const toggle = `<button class="btn" data-act="cooks-toggle" ${this._busy ? "disabled" : ""}>${esc(cooks.on ? t.cookOff : t.cookOn)}</button>`;
    if (!cooks.on) return `<div class="line"><span>👩‍🍳 ${esc(t.cookTitle)}</span>${toggle}<small class="sub">${esc(t.cookOffHint)}</small></div>`;
    const phones = (cooks.people || [])
      .map((p) => {
        const opts = [`<option value="" ${p.phone ? "" : "selected"}>${esc(t.cookPhoneUsual)}</option>`]
          .concat((cooks.phones || []).map((o) => `<option value="${esc(o.value)}" ${o.value === p.phone ? "selected" : ""}>${esc(o.label)}</option>`))
          .join("");
        return `<div class="cookline"><span>${esc(t.cookPhone.replace("{name}", p.name))}</span><select data-select="cook-phone" data-name="${esc(p.name)}" ${this._busy ? "disabled" : ""}>${opts}</select></div>`;
      })
      .join("");
    return `<div class="line"><span>👩‍🍳 ${esc(t.cookTitle)}</span>${toggle}</div>${phones}`;
  }

  _thawTime(hours) {
    const t = this.t;
    return hours <= 24 ? t.thawTime.replace("{n}", hours) : t.thawDaysTime.replace("{n}", Math.round(hours / 24));
  }

  // Den første dag, maden er tøet op til spisetid, hvis den tages op nu (samme regel som i motoren).
  _readyOn(hours, now = new Date()) {
    const ready = new Date(now.getTime() + (hours - 3) * 3600000);
    const [h, m] = String(this._prefs().dinner_time || "18:00").split(":").map(Number);
    if (ready.getHours() * 60 + ready.getMinutes() > h * 60 + (m || 0)) ready.setDate(ready.getDate() + 1);
    const p = (v) => String(v).padStart(2, "0");
    return `${ready.getFullYear()}-${p(ready.getMonth() + 1)}-${p(ready.getDate())}`;
  }

  _dayName(iso) {
    const today = this._todayIso();
    if (iso === today) return this.t.dayToday;
    if (iso === this._addDay(today)) return this.t.dayTomorrow;
    const d = this._fmtDate(iso);
    return `${d.weekday} ${d.day}. ${d.month}`;
  }

  _thawItems(rows) {
    return rows.map((r) => `${r.text} (${this._thawTime(r.hours)})`).join(", ");
  }

  _fridgeThawBox(rows) {
    const t = this.t;
    if (!rows.length) return "";
    const day = this._dayName(this._readyOn(Math.max(...rows.map((r) => r.hours))));
    return `<div class="milkbox">🧊 ${esc(t.fridgeThaw.replace("{items}", this._thawItems(rows)))}<br><b>${esc(t.readyOn.replace("{day}", day))}</b><br><small>${esc(t.thawQuick)}</small></div>`;
  }

  _thawBox(d) {
    const t = this.t;
    const rows = d.thaw_info || [];
    if (!rows.length || d.cooked || d.date < this._todayIso()) return "";
    const hours = Math.max(...rows.map((r) => r.hours));
    if (this._readyOn(hours) > d.date) {
      return `<div class="milkbox warnbox">🧊 ${esc(this._thawItems(rows))}<br><b>${esc(t.thawLate.replace("{day}", this._dayName(this._readyOn(hours))))}</b></div>`;
    }
    // Er dagen gået, og kan det stadig nås (fx brød om morgenen), så er det i dag
    const out = [rows.map((r) => r.take_out).sort()[0], this._todayIso()].sort()[1];
    return `<div class="milkbox">🧊 ${esc(t.thawText.replace("{day}", this._dayName(out)).replace("{items}", this._thawItems(rows)))}</div>`;
  }

  // --- allergier, fryseren, madpakker og gæster ---
  get m() {
    return MORE[this._lang()];
  }

  get h() {
    return HOME[this._lang()];
  }

  _hmBtn(act, label, on, data = {}) {
    const extra = Object.entries(data).map(([k, v]) => `data-${k}="${esc(v)}"`).join(" ");
    return `<button class="btn ${on ? "on" : ""}" data-act="${act}" ${extra} aria-pressed="${!!on}" ${this._busy ? "disabled" : ""}>${esc(label)}</button>`;
  }

  _hmDay(iso) {
    const d = this._fmtDate(iso);
    return `${d.weekday} ${d.day}. ${d.month}`;
  }

  _allergyLine(prefs) {
    const h = this.h;
    const all = prefs.allergies;
    if (!all || !all.people.length) return "";
    const off = this._busy ? "disabled" : "";
    const chips = all.people
      .flatMap((p) => p.items.map((i) => `<span class="staple"><span>${esc(p.name)}: ${esc(i.name)}</span><button class="x" data-act="hm-allergy-off" data-name="${esc(p.name)}" data-key="${esc(i.key)}" aria-label="${esc(this.t.pantryRemove)}: ${esc(p.name)} ${esc(i.name)}">×</button></span>`))
      .join("");
    const who = this._in.hmWho || all.people[0].name;
    const people = all.people.map((p) => `<option ${p.name === who ? "selected" : ""}>${esc(p.name)}</option>`).join("");
    const known = `<option value="">${esc(h.allergyWhat)}…</option>${all.known.map((k) => `<option value="${esc(k.key)}">${esc(k.name)}</option>`).join("")}`;
    return `<div class="line"><span>⛔ ${esc(h.allergy)}</span>${chips}
          <select data-select="hm-who" aria-label="${esc(h.allergyWho)}" ${off}>${people}</select>
          <select data-select="hm-known" aria-label="${esc(h.allergyWhat)}" ${off}>${known}</select>
          ${this._input("hmAllergy", h.allergyOwn, 'data-enter="hm-allergy-add" maxlength="40"')}
          <button class="btn" data-act="hm-allergy-add" ${off}>${esc(h.allergyAdd)}</button>
          <small class="sub">${esc(h.allergyHint)}</small></div>`;
  }

  _partyOn(date) {
    const menu = this._hass.states[this._ids().menu];
    return !!((menu && menu.attributes.parties) || {})[date];
  }

  _allergySave(name, change) {
    const person = ((this._prefs().allergies || {}).people || []).find((p) => p.name === name);
    if (!person) return Promise.resolve(false);
    const items = change(person.items.map((i) => i.key));
    return this._call("menumate", "set_allergies", { person: name, items }, items.length > person.items.length ? this.h.allergyAdded : null);
  }

  _allergyBox(hits, date) {
    if (!(hits || []).length) return "";
    const h = this.h;
    const rows = hits.map((x) => `<div>⛔ ${esc(h.allergyRow.replace("{who}", x.who.join(", ")).replace("{item}", x.item).replace("{word}", x.word))}</div>`).join("");
    const swap = date ? `<div class="acts"><button class="btn orange" data-act="swap" data-date="${esc(date)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(h.allergySwap)}</button></div>` : "";
    return `<div class="milkbox warnbox">${rows}${swap}</div>`;
  }

  _batchLine(prefs, names) {
    const h = this.h;
    const off = this._busy ? "disabled" : "";
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    const day = prefs.freezer_day || "off";
    const meals = Number(prefs.freezer_meals) || 2;
    const days = [["off", h.batchOff], ...keys.map((k, i) => [k, names[i]])].map(([v, n]) => `<option value="${v}" ${v === day ? "selected" : ""}>${esc(n)}</option>`).join("");
    const many = [1, 2, 3, 4].map((n) => `<option value="${n}" ${n === meals ? "selected" : ""}>${esc(n === 1 ? h.batchOne : h.batchMeals.replace("{n}", n))}</option>`).join("");
    return `<div class="line"><span>🧊 ${esc(h.batch)}</span><select data-select="hm-batch" aria-label="${esc(h.batch)}" ${off}>${days}</select>
          ${day === "off" ? "" : `<select data-select="hm-batch-meals" aria-label="${esc(h.freeze)}" ${off}>${many}</select>`}</div>`;
  }

  _freezeBox(d) {
    if (d.cooked || d.skipped || d.leftovers_from || d.freeze === undefined || d.date < this._todayIso()) return "";
    const h = this.h;
    const buttons = [0, 1, 2, 3, 4].map((n) => this._hmBtn("hm-freeze", n ? `+${n}` : h.freezeNone, d.freeze === n, { date: d.date, n })).join("");
    return `<h4>🧊 ${esc(h.freeze)}</h4><p class="althint">${esc(h.freezeHint)}</p><div class="acts">${buttons}</div>`;
  }

  _mealsBox() {
    const h = this.h;
    const menu = this._hass.states[this._ids().menu];
    const meals = (menu && menu.attributes.freezer_meals) || [];
    if (!meals.length) return "";
    const today = this._todayIso();
    const rows = meals
      .map((m) => {
        const info = [h.mealsLeft.replace("{n}", m.left), h.mealsMade.replace("{day}", this._hmDay(m.made))];
        if (m.old) info.push(h.mealsOld);
        if (m.planned.length) info.push(h.mealsPlanned.replace("{days}", m.planned.map((x) => this._hmDay(x)).join(", ")));
        const key = `hmMeal${m.id}`;
        const min = m.made >= today ? this._addDay(today) : today;
        const put = m.left
          ? `<div class="mini"><input type="date" min="${min}" data-input="${esc(key)}" aria-label="${esc(h.mealsPut)}: ${esc(m.dish)}" value="${esc(this._in[key] || min)}">
              <button class="btn primary" data-act="hm-meal-put" data-key="${esc(m.id)}" data-min="${min}" ${this._busy ? "disabled" : ""}>${esc(h.mealsPut)}</button>
              <button class="btn" data-act="hm-meal-gone" data-key="${esc(m.id)}" ${this._busy ? "disabled" : ""}>${esc(h.mealsGone)}</button></div>`
          : "";
        return `<div class="hm-meal"><b>${esc(m.dish)}</b><small>${esc(info.join(" · "))}</small>${put}</div>`;
      })
      .join("");
    return `<div class="hm-meals"><b>🧊 ${esc(h.meals)}</b><p>${esc(h.mealsHint)}</p>${rows}</div>`;
  }

  _nextDays(n) {
    const days = [];
    for (let iso = this._todayIso(), i = 0; i < n; i++, iso = this._addDay(iso)) days.push(iso);
    return days;
  }

  _lunchPanel(prefs, generating) {
    const h = this.h;
    const off = this._busy || generating ? "disabled" : "";
    const menu = this._hass.states[this._ids().menu].attributes;
    const people = menu.household || [];
    const L = (this._lunch = this._lunch || {
      // Uden et valg fra sidst: børnene, og ellers alle. Dagene er de kommende hverdage.
      people: new Set((prefs.lunch_people || []).length ? prefs.lunch_people : (people.some((p) => !p.adult) ? people.filter((p) => !p.adult) : people).map((p) => p.name)),
      days: new Set(this._nextDays(8).slice(1).filter((iso) => ![0, 6].includes(new Date(`${iso}T12:00:00`).getDay()))),
    });
    // Står panelet åbent i dagevis, er nogle af de valgte dage gået. De tæller ikke med.
    for (const iso of [...L.days]) if (iso < this._todayIso()) L.days.delete(iso);
    const names = people.map((p) => this._hmBtn("hm-lunch-who", p.name, L.people.has(p.name), { name: p.name })).join("");
    const days = this._nextDays(8).map((iso) => this._hmBtn("hm-lunch-day", this._hmDay(iso), L.days.has(iso), { date: iso })).join("");
    const ready = L.days.size && L.days.size <= 7 && L.people.size;
    return `<div class="fridge"><h3><span>🥪 ${esc(h.lunch)}</span><button class="link" data-act="hm-open" data-key="lunch">${esc(h.close)}</button></h3>
        <p>${esc(h.lunchHint)}</p>
        <div class="frow"><small>${esc(h.lunchWho)}</small></div><div class="acts">${names}</div>
        <div class="frow"><small>${esc(h.lunchDays)}</small></div><div class="acts">${days}</div>
        <div class="form" style="margin-top:10px">${this._input("hmLunch", h.lunchWish, 'maxlength="300"')}</div>
        <button class="btn primary" style="margin-top:10px" data-act="hm-lunch-go" ${ready ? off : "disabled"}>${generating ? `<span class="spin"></span>` : this._icon("auto-fix")}${esc(h.lunchGo)}</button></div>`;
  }

  /** Retterne fra menuen, man kan gemme. Rester følger med den ret, de er fra. */
  _weekDays(a) {
    return (a.dinners || []).filter((d) => !d.leftovers_from && !d.skipped);
  }

  _weeksPanel(a, generating) {
    const h = this.h;
    const off = this._busy || generating ? "disabled" : "";
    const rows = this._weekDays(a);
    // Fra start er den sidste uge på menuen valgt. Resten kan slås til.
    const last = rows.length ? this._shiftDays(rows[rows.length - 1].date, -6) : "";
    const W = (this._weekOff = this._weekOff || { off: new Set(rows.filter((d) => d.date < last).map((d) => d.date)) });
    const chosen = rows.filter((d) => !W.off.has(d.date));
    const name = (n) => h.foodWeek.replace("{n}", n);
    const save = rows.length
      ? `<div class="frow"><small>${esc(h.weeksPick)}</small></div>
        <div class="acts">${rows.map((d) => this._hmBtn("hm-week-day", `${this._hmDay(d.date)}: ${d.dish}`, !W.off.has(d.date), { date: d.date })).join("")}</div>
        <div class="form" style="margin-top:10px">${this._input("hmWeek", h.weeksName.replace("{n}", name(this._weekNumber(rows[rows.length - 1].date))), 'maxlength="60"')}</div>
        <button class="btn primary" style="margin-top:10px" data-act="hm-week-save" ${chosen.length ? off : "disabled"}>⭐ ${esc(chosen.length === 1 ? h.weeksSave1 : h.weeksSave.replace("{n}", chosen.length))}</button>`
      : `<p>${esc(h.weeksNone)}</p>`;
    const monday = this._monday(this._todayIso());
    const deals = (w) => {
      const rows = w.offers || [];
      if (!rows.length) return "";
      const line = (o) => `${o.name} −${o.percent} % (${o.store}${o.until ? `, ${h.weeksTill.replace("{day}", this._hmDay(o.until))}` : ""})`;
      return `<div style="margin-top:6px"><small>🏷️ <b>${esc(rows.length === 1 ? h.weeksOffer1 : h.weeksOffer.replace("{n}", rows.length))}:</b> ${esc(rows.map(line).join(" · "))}</small></div>`;
    };
    const list = [...(a.saved_weeks || [])].sort((x, y) => Number(!!y.tip) - Number(!!x.tip)).map((w) => `<div class="got"><b>${esc(w.name)}</b>${w.tip ? ` <span class="pill">🏷️ ${esc(h.weeksTip)}</span>` : ""}${w.used ? ` <span class="pill">${esc(h.weeksUsed.replace("{day}", this._hmDay(w.used)))}</span>` : ""}
        ${w.dishes.map((d) => `<div>${esc(this._fmtDate(this._shiftDays(monday, d.weekday)).weekday)}: ${esc(d.dish)}</div>`).join("")}${deals(w)}
        <div class="acts" style="margin-top:8px"><button class="btn primary" data-act="hm-week-use" data-key="${esc(w.id)}" data-name="rest_of_week" ${off}>${esc(h.weeksThis)}</button>
          <button class="btn primary" data-act="hm-week-use" data-key="${esc(w.id)}" data-name="next_week" ${off}>${esc(h.weeksNext)}</button>
          <button class="btn" data-act="hm-week-gone" data-key="${esc(w.id)}" title="${esc(h.weeksDrop)}" aria-label="${esc(`${h.weeksDrop}: ${w.name}`)}" ${off}>🗑️</button></div></div>`).join("");
    return `<div class="fridge"><h3><span>⭐ ${esc(h.weeks)}</span><button class="link" data-act="hm-open" data-key="weeks">${esc(h.close)}</button></h3>
        <p>${esc(h.weeksHint)}</p>${save}${list}${list ? `<div class="acts"><button class="btn" data-act="hm-week-look" ${off}>🏷️ ${esc(h.weeksLook)}</button></div>` : ""}${list ? `<p><small>${esc(h.weeksKeep)}</small></p>` : ""}</div>`;
  }

  _foodPanel(a) {
    const h = this.h;
    const t = this.t;
    const weeks = a.week_nutrition || [];
    const num = (x) => Number(x).toLocaleString(this._lang() === "da" ? "da-DK" : "en-GB");
    const part = (w) => `<div class="got"><b>${esc(h.foodWeek.replace("{n}", this._weekNumber(w.monday)))}</b>
        ${w.known ? `<p><small>${esc(h.foodAvg)}</small></p><div class="nutri">
          <div><b>${num(w.kcal)}</b><span>${esc(t.kcal)}</span></div>
          <div><b>${num(w.protein)} g</b><span>${esc(t.protein)}</span></div>
          <div><b>${num(w.fat)} g</b><span>${esc(t.fat)}</span></div>
          <div><b>${num(w.carbs)} g</b><span>${esc(t.carbs)}</span></div></div>` : `<p>${esc(h.foodUnknown)}</p>`}
        ${w.known && w.known < w.dinners ? `<div class="nutri-sub">${esc(h.foodKnown.replace("{n}", w.known).replace("{of}", w.dinners))}</div>` : ""}
        <div>🐟 ${esc(`${h.foodFish}: ${w.fish_days === 1 ? h.foodFishDay : h.foodFishDays.replace("{n}", w.fish_days)}`)} · <small>${esc(h.foodFishG.replace("{g}", num(w.fish_g)))}</small></div>
        <div>🥦 ${esc(h.foodGreens)}: <small>${esc(h.foodGreensG.replace("{g}", num(w.greens_g)))}</small></div></div>`;
    return `<div class="fridge"><h3><span>🥗 ${esc(h.food)}</span><button class="link" data-act="hm-open" data-key="food">${esc(h.close)}</button></h3>
        ${weeks.map(part).join("")}<p><small>${esc(h.foodNote)}</small></p></div>`;
  }

  _useUpPanel(dinners, prefs, today, generating) {
    const h = this.h;
    const pantry = this._hass.states[this._ids().pantry];
    const n = ((pantry && pantry.attributes.items) || []).length;
    const rows = !n ? `<p><b>${esc(h.useUpNone)}</b></p>` : generating ? "" : `<p><small>${esc(n === 1 ? h.useUpHome1 : h.useUpHome.replace("{n}", n))}</small></p>${this._startRows(dinners, prefs, today, true)}`;
    return `<div class="fridge"><h3><span>♻️ ${esc(h.useUp)}</span><button class="link" data-act="hm-open" data-key="useup">${esc(h.close)}</button></h3>
        <p>${esc(h.useUpHint)}</p>${rows}</div>`;
  }

  _guestStep(act, values, field, label, max) {
    return `<div class="step"><span>${esc(label)}</span><span class="n">
        <button class="round" data-act="${act}" data-field="${field}" data-delta="-1" data-max="${max}" ${values[field] <= 0 ? "disabled" : ""} aria-label="${esc(label)}: −">−</button><b>${values[field]}</b>
        <button class="round" data-act="${act}" data-field="${field}" data-delta="1" data-max="${max}" ${values[field] >= max ? "disabled" : ""} aria-label="${esc(label)}: +">+</button></span></div>`;
  }

  /** Gæstekortene: vælg, hvem der kommer, og skriv, hvad de ikke tåler. */
  _guestBox(a, P) {
    const h = this.h;
    if (!a.guest_cards) return "";
    const cards = a.guest_cards;
    const off = this._busy ? "disabled" : "";
    for (const id of [...P.cards]) if (!cards.some((c) => c.id === id)) P.cards.delete(id);
    const E = this._guestForm;
    const chips = cards.map((c) => this._hmBtn("hm-guest", c.name, P.cards.has(c.id), { key: c.id })).join("");
    const info = cards.filter((c) => P.cards.has(c.id)).map((c) => {
      const rows = [];
      if (c.allergies.length) rows.push(`⛔ ${c.allergies.join(", ")}`);
      if (c.avoid.length) rows.push(`👎 ${c.avoid.join(", ")}`);
      if (c.note) rows.push(`📝 ${c.note}`);
      for (const v of c.visits) rows.push(`🍽️ ${h.guestLast.replace("{day}", this._hmDay(v.date)).replace("{dishes}", v.dishes.join(", "))}`);
      if (!c.visits.length) rows.push(`🍽️ ${h.guestFirst}`);
      return `<div class="got"><b>${esc(c.name)}</b> <button class="link" data-act="hm-guest-edit" data-key="${esc(c.id)}" aria-label="${esc(`${h.guestEdit}: ${c.name}`)}" title="${esc(h.guestEdit)}">✏️</button>${rows.map((x) => `<div>${esc(x)}</div>`).join("")}</div>`;
    }).join("");
    const step = (field, label) => this._guestStep("hm-guest-step", E, field, label, 20);
    const form = E
      ? `<div class="got"><b>${esc(E.id ? h.guestEdit : h.guestNew)}</b>
        <div class="form" style="margin-top:8px">${this._input("hmGuest", h.guestName, 'maxlength="40"')}</div>
        <div class="eat">${step("adults", h.guestAdults)}${step("children", h.guestKids)}</div>
        <div class="form">${this._input("hmGuestCannot", h.guestCannot, 'maxlength="300"')}${this._input("hmGuestAvoid", h.guestAvoid, 'maxlength="300"')}${this._input("hmGuestNote", h.guestNote, 'maxlength="200"')}</div>
        <div class="acts" style="margin-top:8px"><button class="btn primary" data-act="hm-guest-save" ${off}>${esc(h.guestSave)}</button>
          <button class="btn" data-act="hm-guest-close">${esc(this.t.cancel)}</button>${E.id ? `<button class="btn" data-act="hm-guest-drop" data-key="${esc(E.id)}" ${off}>🗑️ ${esc(h.guestDrop)}</button>` : ""}</div></div>`
      : `<button class="btn" data-act="hm-guest-new" ${off}>+ ${esc(h.guestNew)}</button>`;
    return `<div class="frow"><small>👥 ${esc(h.guest)}</small></div><p><small>${esc(h.guestHint)}</small></p>
        ${chips ? `<div class="acts" style="margin-bottom:8px">${chips}</div>` : ""}${info}${form}`;
  }

  _guestOpen(card) {
    this._guestForm = card ? { id: card.id, adults: card.adults, children: card.children } : { id: "", adults: 1, children: 0 };
    this._in.hmGuest = card ? card.name : "";
    this._in.hmGuestCannot = card ? card.allergies.join(", ") : "";
    this._in.hmGuestAvoid = card ? card.avoid.join(", ") : "";
    this._in.hmGuestNote = card ? card.note : "";
  }

  _guestAct(act, el) {
    const h = this.h;
    const { key, field, delta } = el.dataset;
    const cards = this._hass.states[this._ids().menu].attributes.guest_cards || [];
    const card = cards.find((c) => c.id === key);
    const P = this._party;
    if (act === "hm-guest" && card) {
      // Det første kort bestemmer antallet. De næste bliver lagt til.
      const first = !P.cards.size;
      const sign = P.cards.has(key) ? -1 : 1;
      if (sign > 0) P.cards.add(key);
      else P.cards.delete(key);
      for (const f of ["adults", "children"]) P[f] = Math.max(0, Math.min(20, (first ? 0 : P[f]) + sign * card[f]));
    } else if (act === "hm-guest-new") this._guestOpen(null);
    else if (act === "hm-guest-edit" && card) this._guestOpen(card);
    else if (act === "hm-guest-close") this._guestForm = null;
    else if (act === "hm-guest-step") {
      const E = this._guestForm;
      E[field] = Math.max(0, Math.min(Number(el.dataset.max), E[field] + Number(delta)));
    } else if (act === "hm-guest-save") {
      const E = this._guestForm;
      const text = (k) => (this._in[k] || "").trim();
      if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
      const data = { name: text("hmGuest"), adults: E.adults, children: E.children, allergies: text("hmGuestCannot"), avoid: text("hmGuestAvoid"), note: text("hmGuestNote") };
      this._call("menumate", "save_guest", E.id ? { id: E.id, ...data } : data, h.guestSaved).then((ok) => {
        if (!ok) return;
        this._guestForm = null;
        this._render();
      });
    } else if (act === "hm-guest-drop") {
      this._guestForm = null;
      this._call("menumate", "remove_guest", { id: key }, h.guestGone);
    }
  }

  _partyPanel(a, generating) {
    const h = this.h;
    const off = this._busy || generating ? "disabled" : "";
    const helpers = (a.preferences || {}).helpers || {};
    const today = this._todayIso();
    const P = (this._party = this._party || { adults: 2, children: 0, drinks: 2, starter: false, dessert: true, keep: false, lights: true, cards: new Set() });
    // Den første lørdag fra i dag, til man vælger en anden dag
    const saturday = this._nextDays(7).find((iso) => new Date(`${iso}T12:00:00`).getDay() === 6);
    if (this._in.hmDate < today) delete this._in.hmDate; // valgt for dage siden
    const date = this._in.hmDate || saturday;
    const step = (field, label, max) => this._guestStep("hm-step", P, field, label, max);
    const toggle = (field, label) => this._hmBtn("hm-toggle", label, P[field], { field });
    const dinner = (a.dinners || []).find((d) => d.date === date);
    const planned = Object.values(a.parties || {}).map((p) => this._partyCard(p)).join("");
    return `<div class="fridge"><h3><span>🎉 ${esc(h.party)}</span><button class="link" data-act="hm-open" data-key="party">${esc(h.close)}</button></h3>
        ${helpers.guests && !(a.parties || {})[today] && !(dinner && dinner.date === today && dinner.cooked) ? `<button class="btn primary wide" data-act="hm-tonight" ${off}>🎉 ${esc(h.partyTonight.replace("{who}", this._people(helpers.guests[0], helpers.guests[1])))}</button><p><small>${esc(h.partyTonightHint)}</small></p>` : ""}
        <p>${esc(h.partyHint)}${helpers.barmate ? "" : ` ${esc(h.partyNoBar)}`}</p>${planned}${this._guestBox(a, P)}
        <div class="hm-two" style="margin-top:10px"><label>${esc(h.partyDate)}<input type="date" min="${today}" data-input="hmDate" value="${esc(date)}"></label>
          <label>${esc(h.partyTime)}<input type="time" data-input="hmTime" value="${esc(this._in.hmTime || "18:00")}"></label></div>
        <div class="eat">${step("adults", h.partyAdults, 20)}${step("children", h.partyKids, 20)}${helpers.barmate ? step("drinks", h.partyDrinks, 8) : ""}</div>
        <div class="acts" style="margin:8px 0">${toggle("starter", h.partyStarter)}${toggle("dessert", h.partyDessert)}${helpers.roommate ? toggle("lights", h.partyLights) : ""}${dinner && !dinner.leftovers_from ? toggle("keep", `${h.partyKeep}: ${dinner.dish}`) : ""}</div>
        <div class="form">${this._input("hmParty", h.partyWish, 'maxlength="300"')}${this._input("hmCannot", h.partyAllergy, 'maxlength="300"')}</div>
        <button class="btn primary" style="margin-top:10px" data-act="hm-party-go" ${off}>${generating ? `<span class="spin"></span>` : this._icon("auto-fix")}${esc(h.partyGo)}</button></div>`;
  }

  _partyCard(p) {
    const h = this.h;
    const armed = this._partyArm === p.date;
    const rows = [p.dish, ...p.sides].filter(Boolean).map((x) => `<div>🍽️ ${esc(x)}</div>`);
    for (const d of p.drinks) rows.push(`<div>🍹 ${esc(`${d.count} ${d.name}`)}</div>`);
    if (p.ice) rows.push(`<div>🧊 ${esc(h.partyIce.replace("{n}", this._num(p.ice)))}</div>`);
    if ((p.who || []).length) rows.unshift(`<div>👥 ${esc(p.who.join(", "))}</div>`);
    if (p.allergies.length) rows.push(`<div>⛔ ${esc(p.allergies.join(", "))}</div>`);
    if (p.lights && p.time && (this._prefs().helpers || {}).roommate) rows.push(`<div>💡 ${esc(h.partyLit.replace("{time}", p.time))}</div>`);
    for (const n of p.notes || []) rows.push(`<div>⚠️ ${esc(n)}</div>`);
    const who = [p.adults ? `${p.adults} ${p.adults === 1 ? this.t.adult : this.t.adults}` : "", p.children ? `${p.children} ${p.children === 1 ? this.t.child : this.t.children}` : ""].filter(Boolean).join(` ${h.and} `);
    return `<div class="got"><b>${esc(this._hmDay(p.date))}</b> <span class="pill">${esc(who)}</span>${rows.join("")}
        <div class="acts" style="margin-top:8px"><button class="btn ${armed ? "red" : ""}" data-act="hm-party-off" data-date="${esc(p.date)}" ${this._busy ? "disabled" : ""}>${esc(armed ? h.partySure : h.partyCancel)}</button></div></div>`;
  }

  /** AI'en kan være længe om det, så kortet følger med via statusteksten og venter ikke. */
  _hmStart(service, data) {
    if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
    this._say(this.t.started);
    return this._menu(service, data).then(() => true).catch((err) => {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
      return false;
    });
  }

  _hmAct(act, el) {
    const h = this.h;
    const { date, name, key, field, delta, n } = el.dataset;
    const flip = (set, x) => (set.has(x) ? set.delete(x) : set.add(x));
    if (act.startsWith("hm-guest")) this._guestAct(act, el);
    else if (act === "hm-open") {
      this._homeOpen = this._homeOpen === key ? "" : key;
      this._weekOff = null; // menuen kan være en anden, næste gang der skal gemmes
    }
    else if (act === "hm-allergy-add") {
      const who = this._in.hmWho || ((this._prefs().allergies || {}).people || [{}])[0].name;
      const text = this._take("hmAllergy");
      if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
      if (text) this._allergySave(who, (now) => [...now, ...text.split(",").map((x) => x.trim()).filter(Boolean)]).then((ok) => {
        if (!ok) this._in.hmAllergy = text;
      });
    } else if (act === "hm-allergy-off") this._allergySave(name, (now) => now.filter((x) => x !== key));
    else if (act === "hm-freeze") this._call("menumate", "set_freezer_meals", { date, meals: Number(n) }, h.freezeSaved);
    else if (act === "hm-meal-put") {
      const day = this._in[`hmMeal${key}`] || el.dataset.min;
      delete this._in[`hmMeal${key}`];
      this._call("menumate", "eat_from_freezer", { meal: key, date: day }, h.mealsDone);
    } else if (act === "hm-meal-gone") this._call("menumate", "remove_freezer_meal", { meal: key }, null);
    else if (act === "hm-week-day") flip(this._weekOff.off, date);
    else if (act === "hm-week-save") {
      const menu = this._hass.states[this._ids().menu].attributes;
      const dates = this._weekDays(menu).map((d) => d.date).filter((iso) => !this._weekOff.off.has(iso));
      const text = this._take("hmWeek");
      if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
      this._callKeep("save_week", { name: text, dates }, h.weeksSaved, { hmWeek: text });
    } else if (act === "hm-week-use") {
      this._call("menumate", "use_week", { id: key, period: name }, h.weeksDone).then((ok) => {
        if (!ok) return;
        this._homeOpen = "";
        this._weekOff = null;
        this._render();
      });
    } else if (act === "hm-week-look") this._call("menumate", "check_weeks", {}, h.weeksLooked);
    else if (act === "hm-week-gone") this._call("menumate", "remove_week", { id: key }, h.weeksGone);
    else if (act === "hm-lunch-who") flip(this._lunch.people, name);
    else if (act === "hm-lunch-day") flip(this._lunch.days, date);
    else if (act === "hm-lunch-go") {
      const L = this._lunch;
      this._hmStart("make_lunches", { dates: [...L.days].filter((iso) => iso >= this._todayIso()).sort(), people: [...L.people], wishes: (this._in.hmLunch || "").trim() }).then((ok) => {
        if (!ok) return;
        this._homeOpen = "";
        this._lunch = null;
        delete this._in.hmLunch;
        this._render();
      });
    } else if (act === "hm-step") {
      this._party[field] = Math.max(0, Math.min(Number(el.dataset.max), this._party[field] + Number(delta)));
    } else if (act === "hm-toggle") this._party[field] = !this._party[field];
    else if (act === "hm-tonight") this._hmStart("guests_tonight", {});
    else if (act === "hm-party-go") {
      const P = this._party;
      if (!(P.adults + P.children)) return this._say(h.partyNone, true);
      const input = (k) => (this.shadowRoot.querySelector(`[data-input="${k}"]`) || {}).value || "";
      const on = input("hmDate");
      const dinner = (this._hass.states[this._ids().menu].attributes.dinners || []).find((d) => d.date === on);
      const data = {
        date: on, adults: P.adults, children: P.children, drinks_per_guest: P.drinks, starter: P.starter, dessert: P.dessert, lights: P.lights,
        keep_dish: P.keep && !!dinner && !dinner.leftovers_from, wishes: (this._in.hmParty || "").trim(), allergies: (this._in.hmCannot || "").trim(),
      };
      if (P.cards.size) data.guests = [...P.cards];
      if (input("hmTime")) data.time = input("hmTime");
      if (!on) return undefined;
      this._hmStart("plan_party", data).then((ok) => {
        if (!ok) return;
        this._party = null;
        for (const k of ["hmParty", "hmCannot", "hmDate", "hmTime"]) delete this._in[k];
        this._render();
      });
    } else if (act === "hm-party-off") {
      if (this._partyArm === date) {
        this._partyArm = null;
        this._call("menumate", "cancel_party", { date }, h.partyCancelled);
      } else this._partyArm = date;
    }
    this._render();
    return undefined;
  }

  _hmSelect(key, value) {
    const prefs = this._prefs();
    if (key === "hm-who") this._in.hmWho = value;
    else if (key === "hm-known" && value) this._allergySave(this._in.hmWho || prefs.allergies.people[0].name, (now) => [...now, value]);
    else if (key === "hm-batch") this._call("menumate", "set_freezer_day", { day: value, meals: Number(prefs.freezer_meals) || 2 }, null);
    else if (key === "hm-batch-meals") this._call("menumate", "set_freezer_day", { day: prefs.freezer_day, meals: Number(value) }, null);
  }

  _fridgePanel(f, generating) {
    const t = this.t;
    const off = this._busy || generating ? "disabled" : "";
    const source = this._fridgeSource || (f && f.source) || "both";
    const sources = ["both", "fridge", "freezer", "typed"]
      .map((k) => `<button class="btn ${k === source ? "on" : ""}" data-act="fridge-source" data-key="${k}" aria-pressed="${k === source}">${esc(t.fridgeSources[k])}</button>`)
      .join("");
    if (this._in.fridge === undefined && f && f.have) this._in.fridge = f.have;
    let got = "";
    if (f) {
      const rows = (f.ingredients || [])
        .map((i) => `<li class="${i.missing ? "" : "pan"}">${esc(i.text)}${i.missing ? `<small>${esc(t.toBuy)}</small>` : ""}</li>`)
        .join("");
      const missing = (f.missing || []).length
        ? `<h4>${esc(t.fridgeMissing)}</h4><div class="rlist">${f.missing.map((m) => `<div class="rrow"><span>${esc(m.text)}</span>${m.price != null ? `<b>~${esc(this._fmtPrice(m.price))}</b>` : ""}</div>`).join("")}</div>`
        : `<p>✅ ${esc(t.fridgeAll)}</p>`;
      got = `<div class="got"><b>${esc(f.dish)}</b> <span class="pill">${this._icon("clock-outline")}${f.minutes} ${esc(t.minutes)}</span>
          ${f.description ? `<p style="margin-top:6px">${esc(f.description)}</p>` : ""}${this._allergyBox(f.allergy)}${this._fridgeThawBox(f.thaw || [])}${missing}
          <h4>${esc(t.ingredients)}</h4><ul class="ing">${rows}</ul>
          ${(f.steps || []).length ? `<h4>${esc(t.steps)}</h4><ol class="steps">${f.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
          <div class="acts" style="margin-top:10px">
            ${(f.missing || []).length ? `<button class="btn primary" data-act="fridge-shop" ${off}>${this._icon("cart-plus")}${esc(t.fridgeShop)}</button>` : ""}
            <button class="btn" data-act="fridge-done" ${off}>${this._icon("pot-steam-outline")}${esc(t.fridgeCooked)}</button>
            <button class="btn" data-act="fridge-save" ${off}>${this._icon("book-plus-outline")}${esc(t.fridgeSave)}</button>
            <button class="btn" data-act="fridge-clear" ${off}>${this._icon("close")}${esc(t.fridgeAway)}</button></div></div>`;
    }
    return `<div class="fridge">
        <h3><span>🧊 ${esc(t.fridge)}</span><button class="link" data-act="fridge-close">${esc(t.fridgeClose)}</button></h3>
        <p>${esc(t.fridgeHint)}</p>
        <div class="form">${this._input("fridge", t.fridgePlaceholder, 'data-enter="fridge-go"')}${this._input("fridgeWish", t.fridgeWish, 'data-enter="fridge-go"')}</div>
        <div class="frow"><small>${esc(t.fridgeSource)}</small></div><div class="acts" style="margin:6px 0 10px">${sources}</div>
        <button class="btn ${f ? "" : "primary"}" data-act="fridge-go" ${off}>${generating ? `<span class="spin"></span>` : this._icon("auto-fix")}${esc(f ? t.fridgeAgain : t.fridgeGo)}</button>
        ${got}</div>`;
  }

  _outDay(o) {
    const t = this.t;
    const date = this._fmtDate(o.date);
    return `<div class="day out"><div class="row static">
        <span class="date"><b>${esc(date.weekday)}</b><span>${date.day}</span></span>
        <span class="main"><span class="dish">🍽️ ${esc(t.eatingOut)}</span>${o.dish ? `<span class="meta"><span class="pill skipped">${esc(o.dish)}</span></span>` : ""}</span>
        <button class="link" data-act="eat-in" data-date="${esc(o.date)}" ${this._busy ? "disabled" : ""}>${esc(t.eatInUndo)}</button></div></div>`;
  }

  _outButtons(d) {
    const t = this.t;
    const armed = this._dropArm === d.date;
    const drop = `<button class="btn ${armed ? "red" : ""}" data-act="dish-drop" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>🗑️ ${esc(armed ? t.dropSure : t.dropDish)}</button>`;
    const hint = armed ? `<p><small>${esc(t.dropHint)}</small></p>` : "";
    if (d.cooked || d.date < this._todayIso()) return `<div class="acts outacts">${drop}</div>${hint}`;
    const weekday = this._fmtDate(d.date).weekday;
    return `<div class="acts outacts">
        <button class="btn" data-act="eat-out" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>🍽️ ${esc(t.eatOut)}</button>
        <button class="btn" data-act="eat-out-week" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>🔁 ${esc(t.eatOutWeek.replace("{day}", weekday))}</button>
        ${drop}</div>${hint}`;
  }

  _alternatives(d) {
    const t = this.t;
    const alts = d.alternatives || [];
    if (!alts.length || d.cooked) return "";
    const rows = alts
      .map((x) => {
        const info = [`${x.minutes} ${t.minutes}`];
        if (x.estimated_cost != null) info.push(`${t.cost} ${this._fmtPrice(x.estimated_cost)}`);
        if ((x.on_offer || []).length) info.push(`${x.on_offer.length} ${t.onOffer.toLowerCase()}`);
        return `<div class="alt"><span><b>${esc(x.dish)}</b><small>${esc(info.join(" · "))}</small></span>
          <button class="btn" data-act="alt-use" data-date="${esc(d.date)}" data-name="${esc(x.dish)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(t.altUse)}</button></div>`;
      })
      .join("");
    return `<h4>${esc(t.altTitle)}</h4><p class="althint">${esc(t.altHint)}</p><div class="alts">${rows}</div>`;
  }

  _approveBar(a) {
    const t = this.t;
    if (!a.approve_first || !(a.dinners || []).length) return "";
    if (a.waiting_for_approval) {
      return `<div class="milkbox approve"><span>✋ ${esc(t.approveWait)}</span>
        <button class="btn primary" data-act="approve" ${this._busy ? "disabled" : ""}>${this._icon("check")}${esc(t.approveBtn)}</button></div>`;
    }
    return `<div class="note approve"><span>✅ ${esc(t.approved)}</span><button class="link" data-act="approve-undo" ${this._busy ? "disabled" : ""}>${esc(t.approveUndo)}</button></div>`;
  }

  _learnedLine(prefs) {
    const t = this.t;
    const learned = prefs.learned_dislikes || [];
    if (!learned.length) return "";
    const items = learned
      .map((x) => {
        const who = (x.who || []).length ? x.who.join(", ") : t.learnedAll;
        const tip = `${t.learnedHint.replace("{who}", who)}\n${(x.dishes || []).join(", ")}`;
        return `<span class="staple" title="${esc(tip)}"><span>${esc(x.item)}${(x.who || []).length ? ` <small>(${esc(x.who.join(", "))})</small>` : ""}</span><button class="x" data-act="learned-avoid" data-name="${esc(x.item)}" aria-label="${esc(t.avoidAdd)}">+</button></span>`;
      })
      .join("");
    return `<div class="line"><span>🧠 ${esc(t.learnedTitle)}</span>${items}</div>`;
  }

  _todayView(dinners, today) {
    const t = this.t;
    const d = dinners.find((x) => x.date === today);
    if (d) {
      if (this._todayOpened !== today) {
        this._open.add(d.date);
        this._todayOpened = today;
      }
      return this._day(d, today);
    }
    const next = dinners.filter((x) => x.date > today).sort((x, y) => (x.date < y.date ? -1 : 1))[0];
    const tail = next ? ` ${t.todayNext.replace("{dish}", next.dish).replace("{day}", this._fmtDate(next.date).weekday)}` : "";
    return `<div class="empty">${esc(t.todayNone + tail)}</div>`;
  }

  async _loadLines(id) {
    this._linesOpen = id;
    this._lines = null;
    this._lineEdit = null;
    this._render();
    let got;
    try {
      const res = await this._menu("get_receipt", { id }, true);
      got = (res && res.response) || {};
    } catch (err) {
      got = { error: (err && err.message) || String(err) };
    }
    if (this._linesOpen !== id) return;
    this._lines = got;
    this._render();
  }

  _bonLines(id) {
    const t = this.t;
    const d = this._lines;
    if (!d) return `<p>${esc(t.loading)}…</p>`;
    if (d.error) return `<div class="error">${esc(d.error)}</div>`;
    const off = this._busy ? "disabled" : "";
    const rows = d.lines
      .map((x, i) => {
        if (this._lineEdit === i) return this._lineForm(d, x);
        const what = x.name ? `${esc(x.name)} <small>${esc(x.amount)}</small>` : `<b class="nodate">⚠️ ${esc(t.lineWhat)}</b>`;
        return `<button class="rrow line" data-act="line-edit" data-i="${i}" title="${esc(t.lineFix)}"><span>${what}<br><small>${esc(x.text)}${x.food && !x.here ? ` · <b class="nodate">${esc(t.notHere)}</b>` : ""}</small></span><b>${esc(this._fmtPrice(x.price))}</b><i>✏️</i></button>`;
      })
      .join("");
    const again = d.can_recheck ? `<button class="btn" data-act="bon-recheck" data-id="${esc(id)}" ${off}>${esc(t.lineRecheck)}</button>` : "";
    const add = this._lineEdit === "new"
      ? this._lineForm(d, { text: "", price: "", name: "", amount: "", category: "" })
      : `<button class="btn" data-act="line-edit" data-i="new" ${off}>＋ ${esc(t.lineAdd)}</button>`;
    return `<div class="bonlines"><small>${esc(t.lineHint)}</small>${rows}${add}${again}</div>`;
  }

  _lineForm(d, x) {
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const fresh = this._lineEdit === "new";
    const val = (k, v) => esc(this._in[k] ?? v);
    const chosen = this._lineCat || x.category;
    const opts = `${chosen ? "" : `<option value="">${esc(t.lineCat)}</option>`}${Object.entries(d.categories).map(([k, v]) => `<option value="${esc(k)}" ${k === chosen ? "selected" : ""}>${esc(v)}</option>`).join("")}`;
    const input = (key, label, v, more = "") => `<label><small>${esc(label)}</small><input data-input="${key}" data-enter="line-save" value="${val(key, v)}" ${more}></label>`;
    const back = !fresh && x.food ? `<button class="btn orange" data-act="line-store" ${off}>${this._icon("fridge-outline")}${esc(t.putBack)}</button>` : "";
    const fix = !fresh && !x.food && (this._prefs().helpers || {}).fixmate ? `<button class="btn" data-act="line-fixmate" ${off}>🧰 ${esc(t.toFixmate)}</button>` : "";
    return `<div class="lineform">${x.text ? `<small>${esc(t.lineSays)}: ${esc(x.text)}</small>` : ""}
        ${input("line-name", t.lineName, x.name)}
        <div class="two">${input("line-amount", t.lineAmount, x.amount)}${input("line-price", t.linePrice, x.price === "" ? "" : this._num(x.price), 'inputmode="decimal"')}</div>
        <select data-select="line-cat" aria-label="${esc(t.lineCat)}">${opts}</select>
        <div class="acts"><button class="btn primary" data-act="line-save" ${off}>${esc(t.save)}</button><button class="btn" data-act="line-cancel">${esc(t.lineCancel)}</button>${fresh ? "" : `<button class="btn" data-act="line-remove" ${off}>${esc(this._lineArm ? t.lineSure : t.lineRemove)}</button>`}${back}${fix}</div></div>`;
  }

  _lineReset(edit) {
    this._lineEdit = edit;
    this._lineCat = null;
    this._lineArm = false;
    for (const k of ["line-name", "line-amount", "line-price"]) delete this._in[k];
  }

  async _bonChange(service, data) {
    const t = this.t;
    if (this._busy) return;
    this._busy = true;
    this._render();
    try {
      const res = await this._menu(service, data, true);
      const out = (res && res.response) || {};
      if (service === "recheck_receipt") this._say(out.changed.length === 1 ? t.lineChangedOne : out.changed.length ? t.lineChanged.replace("{n}", out.changed.length) : t.lineSame);
      else if (service === "store_receipt_line") this._say(`${t.putBackDone}: ${out.item || ""}`);
      else if (service === "save_to_fixmate") this._say(t.inFixmate);
      else if (service !== "remove_receipt_line" || !this._undoable(res)) this._say(out.pantry ? t.lineSaved : t.lineSavedOnly);
      this._lineReset(null);
      this._busy = false;
      await this._loadLines(data.id);
    } catch (err) {
      this._say(`${t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _fileButton(icon, text, attrs) {
    const off = this._busy ? "disabled" : "";
    return `<label class="btn filebtn ${off}">${this._icon(icon)}${esc(text)}<input type="file" accept="image/*" ${attrs} data-receipt-file ${off}></label>`;
  }

  // Billeder, der venter på at blive læst. De er kun i kortets hukommelse, ikke på telefonen.
  _bonAdd(files) {
    const room = MAX_BON - this._bon.length;
    for (const file of files.slice(0, room)) this._bon.push({ file, url: URL.createObjectURL(file), id: "" });
    if (files.length > room) this._say(this.t.receiptFull.replace("{max}", MAX_BON), true);
    this._render();
  }

  _bonDrop(index) {
    const gone = index == null ? this._bon.splice(0) : this._bon.splice(index, 1);
    for (const x of gone) URL.revokeObjectURL(x.url);
  }

  _bonTray() {
    const n = this._bon.length;
    if (!n) return "";
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const pics = this._bon
      .map((x, i) => `<span class="bon"><img src="${esc(x.url)}" alt="${i + 1}"><b>${i + 1}</b><button data-act="bon-drop" data-i="${i}" aria-label="${esc(t.receiptDrop)}" title="${esc(t.receiptDrop)}" ${off}>×</button></span>`)
      .join("");
    const go = n === 1
      ? `<button class="btn primary" data-act="bon-one" ${off}>${this._icon("text-recognition")}${esc(t.receiptGo)}</button>`
      : `<button class="btn primary" data-act="bon-one" ${off}>${esc(t.receiptGoOne)}</button><button class="btn" data-act="bon-many" ${off}>${esc(t.receiptGoMany.replace("{n}", n))}</button>`;
    return `<div class="bontray"><small>${esc(t.receiptTray.replace("{n}", n).replace("{max}", MAX_BON))}</small><div class="bons">${pics}</div>
        ${n > 1 ? `<small>${esc(t.receiptTrayMany)}</small>` : ""}<div class="acts">${go}<button class="link" data-act="bon-clear" ${off}>${esc(t.receiptClear)}</button></div></div>`;
  }

  // iPhone kan sende HEIC, som AI'en ikke kan læse, og store fotos er langsomme. Begge dele bliver
  // til en almindelig JPEG. Lange skærmbilleder beholder skarpheden: det er arealet, der begrænses.
  async _bonFile(file) {
    const plain = /^image\/(jpe?g|png)$/i.test(file.type);
    if (plain && file.size < 2.5e6) return file;
    let url;
    try {
      url = URL.createObjectURL(file);
      const img = new Image();
      img.src = url;
      await img.decode();
      const k = Math.min(1, Math.sqrt(8e6 / (img.naturalWidth * img.naturalHeight)));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(img.naturalWidth * k);
      canvas.height = Math.round(img.naturalHeight * k);
      canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.9));
      if (blob && blob.size) return blob;
    } catch (err) {
      if (!plain) throw new Error(this.t.receiptBadImage);
    } finally {
      if (url) URL.revokeObjectURL(url);
    }
    return file;
  }

  /** Læg billeder op i Home Assistant. MenuMate sletter dem igen, når de er læst. */
  async _upload(items) {
    for (const [i, x] of items.entries()) {
      if (x.id) continue; // lagt op før en fejl: skal ikke ligge der to gange
      const file = await this._bonFile(x.file);
      const ext = /png$/i.test(file.type) ? "png" : "jpg";
      const form = new FormData();
      form.append("media_content_id", "media-source://media_source/local/.");
      form.append("file", file, `menumate-receipt-${Date.now()}-${i}.${ext}`);
      const res = await this._hass.fetchWithAuth("/api/media_source/local_source/upload", { method: "POST", body: form });
      if (res.status === 401 || res.status === 403) throw new Error(this.t.receiptNoAdmin);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      x.id = (await res.json()).media_content_id;
    }
  }

  async _readReceipt(separate) {
    const t = this.t;
    if (!this._bon.length || this._busy) return;
    this._busy = true;
    this._render();
    try {
      await this._upload(this._bon);
      const picked = this._receiptStore && this._receiptStore !== "__other" ? this._receiptStore : "";
      const ids = this._bon.map((x) => x.id);
      // AI'en kan være minutter om det. Kortet venter ikke: sensoren viser, hvor langt den er.
      // Flere kvitteringer læses én ad gangen; Home Assistant holder selv rækkefølgen.
      for (const image of separate ? ids.map((id) => [id]) : [ids]) {
        const data = picked && !separate ? { image, store: picked } : { image };
        this._menu("read_receipt", data, true).catch((err) => {
          if (err && err.code === 3) return; // forbindelsen røg, men Home Assistant læser videre
          this._say(`${t.failed}: ${(err && err.message) || err}`, true);
        });
      }
      this._bonDrop();
      this._say(t.receiptSent);
    } catch (err) {
      this._say(`${t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  // --- ure, stemmer, stregkoder, prisvagt, opgørelse og vægskærm ---

  _clock() {
    return new Date().toLocaleTimeString(this._lang() === "da" ? "da-DK" : "en-GB", { hour: "2-digit", minute: "2-digit" });
  }

  _timersBar(timers) {
    const t = this.t;
    if (!(timers || []).length) return "";
    return `<div class="timers">${timers.map((x) => `<div class="tim">⏲️ <span>${esc(x.name || t.timers)}</span><b data-until="${esc(x.ends)}" data-over="${esc(t.timerRing)}">${esc(untilText(x.ends) || t.timerRing)}</b><button data-act="timer-stop" data-id="${esc(x.id)}" title="${esc(t.timerStop)}" aria-label="${esc(t.timerStop)}: ${esc(x.name || "")}">×</button></div>`).join("")}</div>`;
  }

  _openCook(date) {
    if (!cookScreen) {
      cookScreen = document.createElement("menumate-cook");
      document.body.appendChild(cookScreen);
    }
    cookScreen.open(this, date);
  }

  _votes() {
    const menu = this._hass && this._hass.states[this._ids().menu];
    return (menu && menu.attributes.votes) || { days: {} };
  }

  _voteOpen() {
    const v = this._votes();
    return !v.closed && Object.keys(v.days || {}).length > 0;
  }

  _voteCount(date) {
    const day = (this._votes().days || {})[date];
    return day ? new Set(day.rows.flatMap((x) => [...x.up, ...x.down])).size : 0;
  }

  /** Hvem stemmer på denne telefon? Det, der er valgt, ellers den, der er logget ind. */
  _me() {
    const menu = this._hass.states[this._ids().menu];
    const names = ((menu && menu.attributes.household) || []).map((p) => p.name);
    let saved = "";
    try {
      saved = localStorage.getItem("menumate-me") || "";
    } catch (_e) {
      /* så vælges navnet hver gang */
    }
    if (names.includes(this._meNow || saved)) return this._meNow || saved;
    const user = String((this._hass.user && this._hass.user.name) || "").toLowerCase().split(/\s+/)[0];
    return names.find((n) => n.toLowerCase().split(/\s+/)[0] === user) || "";
  }

  _voteBox(d) {
    const t = this.t;
    const v = this._votes();
    const day = (v.days || {})[d.date];
    if (!day) return "";
    const menu = this._hass.states[this._ids().menu];
    const me = this._me();
    const off = this._busy || v.closed || !me ? "disabled" : "";
    const opts = [`<option value="">${esc(t.votePick)}</option>`]
      .concat((menu.attributes.household || []).map((p) => `<option value="${esc(p.name)}" ${p.name === me ? "selected" : ""}>${esc(p.name)}</option>`))
      .join("");
    const rows = day.rows
      .map((x, i) => {
        const btn = (key, icon, label, list) => `<button class="btn ${list.includes(me) ? "on" : ""}" data-act="vote" data-date="${esc(d.date)}" data-name="${esc(x.dish)}" data-vote="${list.includes(me) ? "none" : key}" aria-pressed="${list.includes(me)}" aria-label="${esc(label.replace("{dish}", x.dish))}" ${off}>${icon} ${list.length}</button>`;
        const who = [x.up.length ? `👍 ${x.up.join(", ")}` : "", x.down.length ? `👎 ${x.down.join(", ")}` : ""].filter(Boolean).join(" · ");
        return `<div class="alt"><span><b>${esc(x.dish)}</b><small>${esc([i ? "" : t.voteToday, who].filter(Boolean).join(" · "))}</small></span>${btn("up", "👍", t.voteFor, x.up)}${btn("down", "👎", t.voteAgainst, x.down)}</div>`;
      })
      .join("");
    const win = day.winner && !v.closed
      ? `<div class="note approve"><span>🏆 ${esc(t.voteWin.replace("{dish}", day.winner))}</span><button class="btn primary" data-act="alt-use" data-date="${esc(d.date)}" data-name="${esc(day.winner)}" ${this._busy ? "disabled" : ""}>${esc(t.voteUse)}</button></div>`
      : "";
    return `<h4>🗳️ ${esc(t.voteTitle)}</h4>
        ${v.closed ? `<p class="althint">🔒 ${esc(t.voteClosed)}</p>` : `<div class="cookline"><span>${esc(t.voteMe)}</span><select data-select="me" aria-label="${esc(t.voteMe)}">${opts}</select></div>`}
        <div class="alts">${rows}</div>${win}`;
  }

  _bargainBox(list) {
    const t = this.t;
    if (!list.length) return "";
    const rows = list
      .map((b) => {
        const until = b.until ? this._fmtDate(b.until) : null;
        const info = [b.store, t.bargainOff.replace("{percent}", b.percent), until ? `${t.bargainTo} ${until.day}. ${until.month}` : ""].filter(Boolean).join(" · ");
        return `<div class="rrow"><span>${esc(b.product)}<br><small>${esc(info)}</small></span><b>${esc(this._fmtPrice(b.price))}</b><button data-act="waste-add" data-name="${esc(b.name)}" data-store="${esc(b.store)}" title="${esc(t.wasteAdd)}" aria-label="${esc(t.wasteAdd)}: ${esc(b.name)}" ${this._busy ? "disabled" : ""}>+</button></div>`;
      })
      .join("");
    return `<div class="waste-box"><h4 style="margin-top:0">🔥 ${esc(t.bargains)}</h4><div class="rlist">${rows}</div></div>`;
  }

  _reportBox(r) {
    const t = this.t;
    if (!r || !(r.spent || r.meals || r.rescued.length)) return "";
    const kpi = (value, label, good) => `<div class="${good ? "good" : ""}"><b>${esc(value)}</b><span>${esc(label)}</span></div>`;
    return `<div class="mbox"><h3><span>📊 ${esc(t.reportTitle)}</span><small>${esc(`${t.week} ${this._weekNumber(r.from)}`)}</small></h3>
        <div class="kpis two">${kpi(this._fmtPrice(r.spent), t.reportSpent)}${kpi(this._fmtPrice(r.saved), t.reportSaved, r.saved > 0)}${kpi(String(r.meals), t.reportMeals)}${kpi(this._fmtPrice(r.rescued_value), t.reportRescued, r.rescued_value > 0)}</div>
        ${r.rescued.length ? `<p>♻️ ${esc(t.reportItems.replace("{items}", r.rescued.join(", ")))}</p>` : ""}
        ${r.before ? `<p>${esc(t.reportBefore.replace("{amount}", this._fmtPrice(r.before)))}</p>` : ""}</div>`;
  }

  _wall(a, today) {
    const t = this.t;
    const dinners = a.dinners || [];
    const d = dinners.find((x) => x.date === today);
    const next = dinners.find((x) => x.date === this._addDay(today));
    const eat = this._prefs().dinner_time;
    const start = d && d.start_at && !d.cooked ? new Date(`${today}T${d.start_at}:00`) : null;
    const count = !d
      ? ""
      : d.cooked
        ? `<div class="wcount done">✓ ${esc(t.wallDone)}</div>`
        : start && start > new Date()
          ? `<div class="wcount"><small>${esc(t.wallStart)}</small><b data-until="${start.toISOString()}" data-over="${esc(t.wallNow)}">${esc(untilText(start.toISOString()))}</b></div>`
          : start
            ? `<div class="wcount now">${esc(t.wallNow)}</div>`
            : "";
    const facts = d ? [`${d.minutes} ${t.minutes}`, d.cook ? `👩‍🍳 ${d.cook}` : "", eat ? t.wallEat.replace("{time}", eat) : ""].filter(Boolean).join(" · ") : "";
    return `<div class="wall"><div class="wtop"><span>${esc(t.wallTonight)}</span><span data-clock>${esc(this._clock())}</span></div>
        <h2>${esc(d ? d.dish : t.wallNone)}</h2>${facts ? `<p>${esc(facts)}</p>` : ""}${count}
        ${d && !d.cooked && (d.steps || []).length ? `<button class="btn wgo" data-act="cook-open" data-date="${esc(d.date)}">${this._icon("chef-hat")}${esc(t.cookOpen)}</button>` : ""}
        ${this._timersBar(a.timers)}
        ${next ? `<div class="wnext"><small>${esc(t.wallTomorrow)}</small><b>${esc(next.dish)}</b>${(next.thaw || []).length ? `<span>🧊 ${esc(t.thaw)}: ${esc(next.thaw.join(", "))}</span>` : ""}</div>` : ""}</div>`;
  }

  /** Det samme, som man kan sige til Assist, skrevet på kortet. */
  _sayBox() {
    const t = this.t;
    const open = !!this._sayOpen;
    const head = `<button class="morebtn" data-act="say-fold" aria-expanded="${open}"><b>🎙️ ${esc(t.sayTitle)}</b>${this._icon(open ? "chevron-up" : "chevron-down")}</button>`;
    if (!open) return `<div class="saybox">${head}</div>`;
    const off = this._busy ? "disabled" : "";
    return `<div class="saybox">${head}<div class="mini">${this._input("say", t.sayPlaceholder, `data-enter="say" maxlength="500" aria-label="${esc(t.sayTitle)}"`)}<button class="btn primary" data-act="say" ${off}>${esc(t.sayGo)}</button></div>
        ${this._said ? `<div class="note" role="status" style="margin-top:8px">${esc(this._said)}</div>` : `<small class="sub" style="display:block;margin-top:6px">${esc(t.sayHint)}</small>`}</div>`;
  }

  async _saySend() {
    const text = (this._in.say || "").trim();
    this._blur();
    if (!text || this._busy) return;
    this._busy = true;
    this._said = "";
    this._render();
    try {
      this._said = (await this._service("voice_command", { text })).reply || "";
      delete this._in.say;
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _scanBox() {
    const t = this.t;
    const s = this._scan;
    const off = this._busy ? "disabled" : "";
    if (!s) return `<div class="acts" style="margin:0 0 10px"><button class="btn" data-act="scan" ${off}>${this._icon("barcode-scan")}${esc(t.scan)}</button></div>`;
    const cancel = `<button class="btn" data-act="scan-close">${esc(t.cancel)}</button>`;
    let body;
    if (s.view === "camera") body = `<p>${esc(t.scanHint)}</p><div data-video></div><div class="acts"><button class="btn" data-act="scan-type">${esc(t.scanType)}</button>${cancel}</div>`;
    else if (s.view === "type")
      body = `${s.note ? `<p>${esc(s.note)}</p>` : ""}<div class="mini">${this._input("scancode", t.scanType, 'inputmode="numeric" data-enter="scan-find"')}<button class="btn primary" data-act="scan-find" ${off}>${esc(t.scanFind)}</button></div><div class="acts" style="margin-top:8px">${cancel}</div>`;
    else if (s.view === "wait") body = `<p>${esc(t.scanHint)}</p><div class="acts">${cancel}</div>`;
    else
      body = `<p>${esc(s.name ? t.scanKnown : t.scanUnknown)}</p><div class="form">${this._input("scanname", t.scanName, 'data-enter="scan-save"')}${this._input("scanamount", t.scanAmount, 'data-enter="scan-save"')}</div>
          <div class="acts" style="margin-top:8px"><button class="btn ${s.frozen ? "on" : ""}" data-act="scan-frozen" aria-pressed="${!!s.frozen}">❄️ ${esc(t.scanFrozen)}</button><button class="btn primary" data-act="scan-save" ${off}>${esc(t.scanSave)}</button>${cancel}</div>`;
    return `<div class="milkbox"><b>${this._icon("barcode-scan")} ${esc(t.scanTitle)}</b>${body}</div>`;
  }

  /** Home Assistants app har sin egen scanner. Ellers kameraet i browseren, ellers tallene. */
  async _scanStart() {
    this._scanStop();
    const app = this._hass.auth && this._hass.auth.external;
    if (app && app.config && app.config.hasBarCodeScanner) return this._scanApp(app);
    if (!("BarcodeDetector" in window) || !navigator.mediaDevices) {
      this._scan = { view: "type", note: this.t.scanNoCamera };
      return this._render();
    }
    this._scan = { view: "camera" };
    this._render();
    const mine = this._scan;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      if (this._scan !== mine) return stream.getTracks().forEach((x) => x.stop());
      const video = document.createElement("video");
      Object.assign(video, { srcObject: stream, muted: true, playsInline: true });
      this._camera = { stream, video };
      this._render();
      await video.play();
      const detector = new window.BarcodeDetector({ formats: ["ean_13", "ean_8", "upc_a"] });
      while (this._camera && this._camera.stream === stream) {
        const hits = video.readyState > 1 ? await detector.detect(video) : [];
        if (hits.length) return this._scanCode(hits[0].rawValue);
        await new Promise((done) => setTimeout(done, 180));
      }
    } catch (_e) {
      if (this._scan !== mine) return undefined;
      this._scanStop();
      this._scan = { view: "type", note: this.t.scanNoCamera };
      this._render();
    }
    return undefined;
  }

  _scanApp(app) {
    // Appen svarer gennem window.externalBus. Kun svar om stregkoder tages her; resten går videre.
    const usual = window.externalBus;
    const back = () => {
      if (window.externalBus === listen) window.externalBus = usual;
      this._scanBack = null;
    };
    const listen = (msg) => {
      const about = msg && msg.type === "command" ? msg.command : "";
      if (about !== "bar_code/scan_result" && about !== "bar_code/aborted") return usual && usual(msg);
      app.fireMessage({ id: msg.id, type: "result", success: true, result: null });
      back();
      if (about === "bar_code/scan_result") {
        app.fireMessage({ type: "bar_code/close" });
        this._scanCode(msg.payload.rawValue);
      } else {
        this._scan = msg.payload && msg.payload.reason === "alternative_options" ? { view: "type" } : null;
        this._render();
      }
      return undefined;
    };
    window.externalBus = listen;
    this._scanBack = back;
    this._scan = { view: "wait" };
    this._render();
    app.fireMessage({ type: "bar_code/scan", payload: { title: this.t.scanTitle, description: this.t.scanHint, alternative_option_label: this.t.scanType } });
  }

  _scanStop() {
    if (this._scanBack) this._scanBack();
    if (this._camera) this._camera.stream.getTracks().forEach((x) => x.stop());
    this._camera = null;
    this._scan = null;
  }

  async _scanCode(code) {
    this._scanStop();
    this._busy = true;
    this._render();
    try {
      const found = await this._service("find_barcode", { code });
      this._scan = { view: "form", ...found };
      this._in.scanname = found.name || "";
      this._in.scanamount = found.amount || "";
      delete this._in.scancode;
    } catch (err) {
      this._scan = { view: "type" };
      this._in.scancode = code;
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _scanSave() {
    const s = this._scan;
    this._blur();
    const name = (this._in.scanname || "").trim();
    if (!s || !name) return this._say(this.t.scanUnknown, true);
    const data = { code: s.code, name, amount: (this._in.scanamount || "").trim(), frozen: !!s.frozen };
    if (!(await this._call("menumate", "add_scanned_item", data, this.t.scanSaved))) return undefined;
    delete this._in.scanname;
    delete this._in.scanamount;
    this._scan = null;
    return this._render();
  }

  /** BarMate er sat op og kan trække en flaske fra. Ellers vises knappen slet ikke. */
  _hasBar() {
    const bar = (this._hass && this._hass.services && this._hass.services.barmate) || {};
    return !!(bar.pair_food && bar.use_bottle);
  }

  _barBox(d) {
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const cl = (n) => String(Math.round(n * 10) / 10).replace(".", this._lang() === "da" ? "," : ".");
    if (d.bottle) {
      const b = d.bottle;
      const fill = { name: b.name, cl: cl(Number(b.cl) || 0), dish: b.dish || d.dish };
      const undo = this._hasBar() ? `<div class="acts"><button class="btn" data-act="bar-undo" data-date="${esc(d.date)}" ${off}>${this._icon("undo")}${esc(t.undo)}</button></div>` : "";
      return `<div class="milkbox">🍷 ${esc(t.barChosen.replace(/\{(name|cl|dish)\}/g, (_, k) => fill[k]))}${undo}</div>`;
    }
    if (!this._hasBar()) return "";
    const bar = this._bar && this._bar.date === d.date && this._bar.dish === d.dish ? this._bar : null;
    const ask = `<div class="acts"><button class="btn ${bar ? "on" : ""}" data-act="bar-ask" data-date="${esc(d.date)}" aria-expanded="${!!bar}" ${off}>${this._icon("glass-wine")}${esc(t.barAsk)}</button></div>`;
    if (!bar) return ask;
    if (!bar.fit) return `${ask}<div class="milkbox">${esc(t.barLooking)}</div>`;
    const rows = (bar.fit.bottles || [])
      .map((b) => {
        const use = (amount, text, cls = "") => `<button class="btn ${cls}" data-act="bar-use" data-date="${esc(d.date)}" data-id="${esc(b.id)}" data-cl="${amount}" ${off}>${esc(text)}</button>`;
        const some = [[1, t.barGlass], [2, t.barGlasses]]
          .filter(([n]) => b.glass * n < b.open)
          .map(([n, text]) => use(b.glass * n, text.replace("{cl}", cl(b.glass * n))));
        const all = b.open >= b.size ? t.barWhole : t.barRest.replace("{cl}", cl(b.open));
        return `<p><b>🍷 ${esc(b.name)}</b></p><div class="acts">${use(b.open, all, "primary")}${some.join("")}</div>`;
      })
      .join("");
    const drinks = (bar.fit.drinks || []).length ? `<p><small>🍸 ${esc(t.barDrinks.replace("{drinks}", () => bar.fit.drinks.join(", ")))}</small></p>` : "";
    return `${ask}<div class="milkbox">${rows ? `<small>${esc(t.barFits)}</small>${rows}<small>${esc(t.barHint)}</small>` : esc(t.barNone)}${drinks}</div>`;
  }

  async _barAsk(date) {
    const dish = this._dishOn(date);
    if (!dish || (this._bar && this._bar.date === date && this._bar.dish === dish)) {
      this._bar = null;
      this._render();
      return;
    }
    const asked = { date, dish, fit: null };
    this._bar = asked;
    this._render();
    try {
      const answer = await this._hass.callWS({ type: "call_service", domain: "barmate", service: "pair_food", service_data: { dish }, return_response: true });
      asked.fit = (answer && answer.response) || {};
    } catch (err) {
      if (this._bar === asked) this._bar = null;
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    }
    this._render();
  }

  _milkNotice(d) {
    const t = this.t;
    return (d.milk_notice || [])
      .map((m) => {
        const fill = (text) => text.replace("{recipe}", m.recipe).replace("{usual}", m.usual);
        return `<div class="milkbox">🥛 ${esc(fill(t.milkNotice))}<div class="acts">
          <button class="btn primary" data-act="milk-use" data-date="${esc(d.date)}" data-name="${esc(m.recipe)}" ${this._busy ? "disabled" : ""}>${esc(fill(t.milkUse))}</button>
          <button class="btn" data-act="milk-keep" data-date="${esc(d.date)}" data-name="${esc(m.recipe)}" ${this._busy ? "disabled" : ""}>${esc(fill(t.milkKeep))}</button></div></div>`;
      })
      .join("");
  }

  _nutrition(d) {
    const n = d.nutrition;
    if (!n || !n.per_100g) return "";
    const t = this.t;
    const v = n.per_100g;
    const p = n.per_portion || {};
    const num = (x) => (x === null || x === undefined ? "–" : Number(x).toLocaleString(this._lang() === "da" ? "da-DK" : "en-GB", { maximumFractionDigits: 1 }));
    return `<h4>${esc(t.nutrition)} · ${esc(t.per100)}</h4>
      <div class="nutri">
        <div><b>${num(v.kcal)}</b><span>${esc(t.kcal)}</span></div>
        <div><b>${num(v.protein)} g</b><span>${esc(t.protein)}</span></div>
        <div><b>${num(v.fat)} g</b><span>${esc(t.fat)}</span></div>
        <div><b>${num(v.carbs)} g</b><span>${esc(t.carbs)}</span></div>
      </div>
      <div class="nutri-sub">${esc(d.makes ? t.bk.ofMakes.replace("{n}", this._forN(d.servings, d.makes)) : t.perPortion)}: ${num(p.kcal)} ${esc(t.kcal)} · ${num(p.protein)} g ${esc(t.protein.toLowerCase())} · ${num(p.fat)} g ${esc(t.fat.toLowerCase())} · ${num(p.carbs)} g ${esc(t.carbs.toLowerCase())}${n.portion_g ? ` (ca. ${n.portion_g} g)` : ""} · ${esc(t.nutritionNote)}</div>`;
  }

  _eatPanel(d) {
    const t = this.t;
    const open = this._eatFor === d.date;
    const changed = d.extra_adults || d.extra_children || (d.absent || []).length;
    const toggle = `<div class="acts"><button class="btn ${changed ? "on" : ""}" data-act="eat-open" data-date="${esc(d.date)}">${this._icon("account-multiple-plus-outline")}${esc(t.eating)}</button></div>`;
    if (!open) return toggle;
    const people = (this._hass.states[this._ids().menu].attributes.household || []).map((p) => p.name);
    const step = (field, label, value) => `<div class="step"><span>${esc(label)}</span><span class="n">
        <button class="round" data-act="eat-step" data-field="${field}" data-delta="-1" ${value <= 0 ? "disabled" : ""} aria-label="-">−</button>
        <b>${value}</b>
        <button class="round" data-act="eat-step" data-field="${field}" data-delta="1" ${value >= 20 ? "disabled" : ""} aria-label="+">+</button></span></div>`;
    const away = people.length
      ? `<div class="who">${esc(t.notEating)}<div class="acts" style="margin-top:6px">${people
          .map((n) => `<button class="btn ${this._eat.absent.has(n) ? "on warn" : ""}" data-act="eat-away" data-name="${esc(n)}">${esc(n)}</button>`)
          .join("")}</div></div>`
      : "";
    return `${toggle}<div class="eat"><p>${esc(t.eatingHint)}</p>
        ${step("adults", t.extraAdults, this._eat.adults)}${step("children", t.extraChildren, this._eat.children)}${away}
        <div class="acts" style="margin-top:10px">
          <button class="btn primary" data-act="eat-save" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${esc(t.save)}</button>
          <button class="btn" data-act="eat-reset" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${esc(t.reset)}</button></div></div>`;
  }

  _eatSave(date) {
    const data = {
      date,
      extra_adults: this._eat.adults,
      extra_children: this._eat.children,
      absent: [...this._eat.absent],
    };
    this._eatFor = null;
    this._call("menumate", "set_day_guests", data, this.t.guestsSaved);
  }

  _milk(state) {
    const t = this.t;
    const current = state.attributes.milk || "none";
    const options = Object.entries(t.milkNames)
      .map(([key, label]) => `<option value="${key}" ${key === current ? "selected" : ""}>${esc(label)}</option>`)
      .join("");
    return `<div class="sub-h"><span>🥛 ${esc(t.milk)}</span></div><p>${esc(t.milkHint)}</p>
      <div class="mini"><select data-select="milk" ${this._busy ? "disabled" : ""}>${options}</select></div>`;
  }

  _staples(state) {
    const t = this.t;
    const list = state.attributes.staples || [];
    const chips = list.length
      ? `<div class="staples">${list
          .map((x) => `<span class="staple ${x.missing ? "missing" : ""}"><button data-act="staple-toggle" data-name="${esc(x.name)}" data-missing="${x.missing ? "1" : ""}">${esc(x.name)}${x.missing ? ` · ${esc(t.stapleMissing)}` : ""}</button><button class="x" data-act="staple-remove" data-name="${esc(x.name)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
          .join("")}</div>`
      : `<span class="sub">${esc(t.staplesEmpty)}</span>`;
    return `<div class="sub-h"><span>${esc(t.staples)} · ${list.length}</span></div>
      <p>${esc(t.staplesHint)}</p>${chips}
      <div class="mini">${this._input("staple", t.staplePlaceholder, 'data-enter="staple-add"')}<button class="btn" data-act="staple-add" ${this._busy ? "disabled" : ""}>${esc(t.stapleAdd)}</button></div>`;
  }

  _preferred(state) {
    const t = this.t;
    const list = state.attributes.preferred || [];
    const rows = list.length
      ? list.map((x) => `<div class="pref"><span>${esc(x.item)} → <b>${esc(x.preferred)}</b></span><button data-act="pref-remove" data-name="${esc(x.item)}" aria-label="${esc(t.pantryRemove)}">×</button></div>`).join("")
      : `<span class="sub">${esc(t.preferredEmpty)}</span>`;
    return `<div class="sub-h"><span>${esc(t.preferred)}</span></div><p>${esc(t.preferredHint)}</p>${rows}
      <div class="mini">${this._input("prefItem", t.preferredItem)}${this._input("prefBuy", t.preferredBuy, 'data-enter="pref-add"')}<button class="btn" data-act="pref-add" ${this._busy ? "disabled" : ""}>${esc(t.preferredAdd)}</button></div>`;
  }

  _pantry(state) {
    const t = this.t;
    const staples = new Set((state.attributes.staples || []).map((x) => String(x.name).toLowerCase()));
    const today = this._todayIso();
    const soon = this._addDay(this._addDay(today));
    const items = [...(state.attributes.items || [])].sort(
      (a, b) => (a.expires || "9999").localeCompare(b.expires || "9999") || String(a.name).localeCompare(String(b.name))
    );
    const rows = items.length
      ? `<div class="plist">${items
          .map((i) => {
            const info = [];
            if (i.expires) {
              const d = this._fmtDate(i.expires);
              info.push(`${i.expires <= soon ? t.expiresSoon + " · " : ""}${t.expires} ${d.day}. ${d.month}`);
            }
            if (i.frozen) info.push(`❄️ ${t.frozen}`);
            if (i.thaw_hours) info.push(t.thawPantry.replace("{time}", this._thawTime(i.thaw_hours)).replace("{day}", this._dayName(this._readyOn(i.thaw_hours))));
            if (i.use_first) info.push(t.useFirst);
            if (i.pack) info.push(`± ${i.pack}`);
            if (i.check_own && i.check) {
              const d = this._fmtDate(i.check);
              info.push(`🔔 ${t.checkOn} ${d.day}. ${d.month}`);
            }
            const cls = i.expires && i.expires <= soon ? "soon" : "";
            const editing = this._edit === i.name;
            const label = editing
              ? `<span class="editing"><b>${esc((i.more || []).length ? i.text : i.name)}</b><span><input class="edit" inputmode="decimal" autocomplete="off" data-input="edit" data-enter="edit-save" data-name="${esc(i.name)}" aria-label="${esc(t.editAmount)}: ${esc(i.name)}" placeholder="${esc(t.editAmount)}" value="${esc(this._in.edit ?? (i.amount != null ? this._num(i.amount) : ""))}">
                  <select data-input="editunit" aria-label="${esc(t.unit)}">${this._unitOptions(this._in.editunit ?? (i.unit || "stk"))}</select>
                  <button class="btn primary ok" data-act="edit-save" data-name="${esc(i.name)}">OK</button><button class="link" data-act="edit-cancel">${esc(t.cancel)}</button><button class="link" data-act="pantry-throw" data-name="${esc(i.name)}" title="${esc(t.thrownAsk)}">🗑 ${esc(t.thrownGo)}</button></span>
                  <small>🔔 ${esc(t.checkWhen)}${i.check_own ? "" : ` ${esc(t.checkAuto)}`}</small><span><input type="date" class="chk" min="${today}" data-input="editcheck" data-enter="check-date" data-name="${esc(i.name)}" aria-label="${esc(t.checkWhen)}: ${esc(i.name)}" value="${esc(this._in.editcheck ?? (i.check || ""))}">
                  <button class="btn" data-act="check-date" data-name="${esc(i.name)}" ${this._busy ? "disabled" : ""}>${esc(t.dateSave)}</button>${i.check_own ? `<button class="link" data-act="check-date" data-clear="1" data-name="${esc(i.name)}">${esc(t.checkReset)}</button>` : ""}</span></span>`
              : `<span class="pn"><span class="tap" data-act="edit" data-name="${esc(i.name)}" title="${esc(t.editAmount)}">${esc(i.text || i.name)}</span>${info.length ? `<small class="${cls}">${esc(info.join(" · "))}</small>` : ""}</span>`;
            // − og + åbner feltet, hvor man skriver det tal, der skal stå.
            const steps = !editing
              ? `<span class="amt"><button data-act="edit" data-name="${esc(i.name)}" title="${esc(t.less)}" aria-label="${esc(t.less)}: ${esc(i.name)}">−</button>
                 <button data-act="edit" data-name="${esc(i.name)}" title="${esc(t.more)}" aria-label="${esc(t.more)}: ${esc(i.name)}">+</button></span>`
              : "";
            const star = staples.has(String(i.name).toLowerCase())
              ? ""
              : `<button data-act="make-staple" data-name="${esc(i.name)}" title="${esc(t.makeStaple)}" aria-label="${esc(t.makeStaple)}">☆</button>`;
            const cold = `<button class="cold ${i.frozen ? "on" : ""}" data-act="freeze" data-name="${esc(i.name)}" data-on="${i.frozen ? "" : "1"}" aria-pressed="${!!i.frozen}" title="${esc(i.frozen ? t.frozenOff : t.frozenOn)}" aria-label="${esc(i.frozen ? t.frozenOff : t.frozenOn)}">❄️</button>`;
            return `<div class="prow">${label}${steps}${editing ? "" : `${cold + star}${i.expires && i.expires < today ? `<button data-act="pantry-throw" data-name="${esc(i.name)}" title="${esc(t.thrownAsk)}" aria-label="${esc(t.thrownAsk)}: ${esc(i.name)}">🗑</button>` : ""}
              <button data-act="pantry-remove" data-name="${esc(i.name)}" title="${esc(t.pantryRemove)}" aria-label="${esc(t.pantryRemove)}">×</button>`}</div>`;
          })
          .join("")}</div>`
      : `<span class="sub">${esc(t.pantryEmpty)}</span>`;
    const stale = state.attributes.list_stale
      ? `<div class="stale"><span>${esc(t.pantryStale)}</span><button class="btn orange" data-act="recalc" ${this._busy ? "disabled" : ""}>${esc(t.recalc)}</button></div>`
      : "";
    const expiring = (state.attributes.expiring || [])
      .map((x) => {
        const d = x.expires ? this._fmtDate(x.expires) : null;
        return `<div>• ${esc(x.text || x.name)}${d ? ` <small>· ${esc(t.expires)} ${d.day}. ${esc(d.month)}</small>` : ""}</div>`;
      })
      .join("");
    return `<div class="pantry">
        ${this._stockBox(state.attributes.stock_due || [])}
        ${expiring ? `<div class="expiring"><b>⏰ ${esc(t.expiringTitle)}</b>${expiring}</div>` : ""}
        ${this._mealsBox()}
        <h3><span>${esc(t.pantry)} · ${items.length}</span></h3>
        <p>${esc(t.pantryHint)}</p>
        <div class="add"><textarea class="lines" rows="1" enterkeyhint="done" data-pantry placeholder="${esc(t.pantryPlaceholder)}" aria-label="${esc(t.pantryPlaceholder)}">${esc(this._pantryText || "")}</textarea>
          <button class="btn primary" data-act="pantry-add" ${this._busy ? "disabled" : ""}>${esc(t.pantryAdd)}</button></div>
        ${this._scanBox()}
        ${rows}${stale}
        ${this._milk(state)}
        ${this._staples(state)}
        ${this._preferred(state)}
      </div>`;
  }

  // «Har I stadig det her?»: ét tryk pr. vare, eller det hele på én gang.
  _stockBox(due) {
    if (!due.length) return "";
    const t = this.t;
    const off = this._busy ? "disabled" : "";
    const btn = (answer, name, label, cls = "") => `<button class="btn ${cls}" data-act="stock" data-answer="${answer}" data-name="${esc(name)}" aria-label="${esc(`${label}: ${name}`)}" ${off}>${esc(label)}</button>`;
    const rows = due.slice(0, 12)
      .map((x) => `<div class="stockrow"><b>${esc(x.text || x.name)}</b><span>${btn("yes", x.name, t.stockYes, "primary")}${btn("gone", x.name, t.stockGone)}${btn("later", x.name, t.stockLater)}</span></div>`)
      .join("");
    const more = due.length > 12 ? `<p>${esc(t.stockMore.replace("{n}", due.length - 12))}</p>` : "";
    return `<div class="stockbox"><h3><span>🔔 ${esc(t.stockTitle)}</span>${due.length > 1 ? `<button class="link" data-act="stock-all" ${off}>${esc(t.stockAll)}</button>` : ""}</h3>${rows}${more}</div>`;
  }

  // De første trin, til den første menu er lavet.
  _firstSteps(prefs, pantryCount) {
    const t = this.t;
    const step = (ok, title, text, action) => `<li class="${ok ? "ok" : ""}"><i>${ok ? "✓" : ""}</i><div><b>${esc(title)}</b>${ok ? "" : `<p>${esc(text)}</p>${action || ""}`}</div></li>`;
    const pantryOn = this._config.show_pantry !== false && !this._config.view;
    return `<div class="first"><h3><span>👋 ${esc(t.firstTitle)}</span></h3><ol>
      ${step(true, t.firstCard, "", "")}
      ${step(!!prefs.ai_ready, t.firstAi, t.firstAiText, "")}
      ${step(pantryCount > 0, t.firstPantry, t.firstPantryText, pantryOn ? `<button class="btn" data-act="tab" data-tab="pantry">${esc(t.firstPantryGo)}</button>` : "")}
      ${step(false, t.firstMenu, t.firstMenuText, prefs.ai_ready ? `<button class="btn primary" data-act="make">${esc(t.makeMenu)}</button>` : "")}
    </ol></div>`;
  }

  _pantryAdd() {
    const text = (this._pantryText || "").trim();
    if (!text) return;
    this._pantryText = "";
    this._call("menumate", "add_pantry_item", { name: text }, this.t.pantryAdded).then((ok) => {
      if (ok || this._pantryText) return;
      this._pantryText = text;
      this._render();
    });
  }

  // Den første dag fra i dag, som «Nem aften» kan skifte (ikke lavet og ikke rester).
  _easyTarget(dinners, today) {
    const d = dinners.find((x) => x.date >= today && !x.cooked && !x.leftovers_from);
    return d ? d.date : null;
  }

  // Ét felt til egne varer: MenuMate vælger butikken.
  _quickAdd() {
    const t = this.t;
    return `<div class="mini">${this._listInput("add:", t.addAutoPlaceholder, 'data-enter="shop-add" data-store=""')}<button class="btn primary" data-act="shop-add" data-store="" ${this._busy ? "disabled" : ""}>${esc(t.addItem)}</button></div>`;
  }

  _shop(price, todo, pantryState) {
    const t = this.t;
    const stale = !!(pantryState && pantryState.attributes.list_stale);
    const byStore = (price && price.attributes.by_store) || {};
    const entries = Object.entries(byStore).filter(([, v]) => v > 0);
    const sum = entries.reduce((s, [, v]) => s + v, 0) || 1;
    const bar = entries.map(([, v], i) => `<i style="width:${(v / sum) * 100}%;background:${STORE_COLORS[i % STORE_COLORS.length]}"></i>`).join("");
    const legend = entries
      .map(([name, v], i) => `<span style="--c:${STORE_COLORS[i % STORE_COLORS.length]}">${esc(name)} ${esc(this._fmtPrice(v))}</span>`)
      .join("");
    const missing = price && price.attributes.items_without_price;
    const all = this._lists(price);
    const simple = this._simple();
    const ticked = all.reduce((n, l) => n + l.items.filter((i) => i.done).length, 0);
    const waiting = all.filter((l) => l.pending).map((l) => this._storeList(l, "#9e9e9e")).join("");
    const lists = all
      .filter((l) => !l.pending)
      .map((list, i) => this._storeList(list, STORE_COLORS[i % STORE_COLORS.length]))
      .join("");
    const open = todo ? Number(todo.state) : null;
    return `<div class="shop">
        <h3><span>${esc(t.shopping)}${open !== null && !Number.isNaN(open) ? ` · ${open}` : ""}</span><b>${esc(this._fmtPrice(price ? price.state : null))}</b></h3>
        ${this._offBar()}
        ${entries.length && !simple ? `<div class="split">${bar}</div><div class="legend">${legend}</div>` : ""}
        ${price && price.attributes.own_total && !simple ? `<div class="legend"><span style="--c:#8e6bbf">+ ${esc(this._fmtPrice(price.attributes.own_total))} ${esc(t.ownItems)}</span></div>` : ""}
        ${missing && !simple ? `<div class="legend"><span style="--c:#9e9e9e">${missing} ${esc(t.noPrice)}</span></div>` : ""}
        ${stale ? `<div class="stale"><span>${esc(t.listStale)}</span></div>` : ""}
        ${simple ? "" : this._reviewBox((price && price.attributes.review) || {})}
        ${this._quickAdd()}
        ${waiting}
        <div class="stores">${lists}</div>
        ${simple ? (ticked ? `<div class="shopbar"><button class="btn" data-act="clear-ticked" ${this._busy ? "disabled" : ""}>${this._icon("check-all")}${esc(t.clearTicked.replace("{n}", ticked))}</button></div>` : "") : `${this._remaBox()}
        ${this._tellBox()}
        ${this._bargainBox((price && price.attributes.bargains) || [])}
        ${this._wasteBox((price && price.attributes.food_waste) || [])}
        <div class="shopbar">
          <button class="btn ${stale ? "orange" : ""}" data-act="recalc" title="${esc(t.recalcHint)}" ${this._busy ? "disabled" : ""}>${this._icon("cart-arrow-down")}${esc(t.recalc)}</button>
          ${(price && price.attributes.lists || []).some((l) => l.items.some((i) => i.own)) ? `<button class="btn" data-act="own-prices" ${this._busy ? "disabled" : ""}>${this._icon("tag-outline")}${esc(t.ownUpdate)}</button>` : ""}
          <button class="btn" data-act="review" title="${esc(t.reviewHint)}" ${this._busy || this._generating() ? "disabled" : ""}>${this._generating() ? `<span class="spin"></span>` : this._icon("auto-fix")}${esc(t.review)}</button>
          ${todo ? `<button class="btn" data-act="list">${this._icon("cart-outline")}${esc(t.openList)}</button>` : ""}
          ${ticked ? `<button class="btn" data-act="clear-ticked" ${this._busy ? "disabled" : ""}>${this._icon("check-all")}${esc(t.clearTicked.replace("{n}", ticked))}</button>` : ""}
          <button class="btn ${this._armClear ? "red" : ""}" data-act="clear-list" ${this._busy ? "disabled" : ""}>${this._icon("broom")}${esc(this._armClear ? t.clearConfirm : t.clearList)}</button>
        </div>
        ${this._storePrefs()}`}
      </div>`;
  }

  _generating() {
    const menu = this._hass.states[this._ids().menu];
    return !!(menu && menu.attributes.generating);
  }

  _reviewBox(review) {
    const t = this.t;
    if (!review.reviewed_at) return "";
    const list = review.suggestions || [];
    if (!list.length) return `<div class="review"><b>${esc(t.reviewTitle)}</b><p class="sub">${esc(t.reviewNone)}</p></div>`;
    const cost = (v) => (v != null ? esc(this._fmtPrice(v)) : "");
    const rows = list
      .map((s) => {
        const saved = s.kind === "cheaper" && s.price != null && s.new_price != null ? s.price - s.new_price : 0;
        const body = s.kind === "wrong"
          ? `<div>${esc(t.reviewWrong.replace("{product}", s.product))}</div>`
          : `<div class="two"><span>${esc(t.reviewFirst)}</span><b>${esc(s.item)}</b><span>${s.kind === "same" ? "" : cost(s.price)}</span>
              <span>${esc(t.reviewInstead)}</span><b>${esc(s.to)}${s.product ? ` <small>${esc(s.product)}${s.store ? ` · ${esc(s.store)}` : ""}</small>` : ""}</b><span>${cost(s.new_price)}</span></div>`;
        return `<div class="sug"><span class="pill ${s.kind === "wrong" ? "warn" : ""}">${esc(t.reviewKinds[s.kind] || "")}</span>${s.kind === "wrong" ? ` <b>${esc(s.item)}</b>` : ""}${saved > 0 ? ` <span class="pill price">${esc(t.reviewSaves.replace("{amount}", this._fmtPrice(saved)))}</span>` : ""}
            ${body}${s.reason ? `<small>${esc(s.reason)}</small><br>` : ""}${(s.dishes || []).length ? `<small>${esc(t.reviewFor.replace("{dishes}", s.dishes.join(", ")))}</small>` : ""}
            <div class="acts"><button class="btn primary" data-act="sug-yes" data-key="${esc(s.id)}" ${this._busy ? "disabled" : ""}>${esc(s.kind === "wrong" ? t.reviewFind : t.reviewUse)}</button>
            <button class="btn" data-act="sug-no" data-key="${esc(s.id)}" ${this._busy ? "disabled" : ""}>${esc(t.reviewNo)}</button></div></div>`;
      })
      .join("");
    return `<div class="review"><b>✨ ${esc(t.reviewTitle)} · ${list.length}</b>${rows}</div>`;
  }

  _wasteBox(stores) {
    const t = this.t;
    const count = stores.reduce((s, x) => s + (x.count || 0), 0);
    if (!count) return "";
    const head = `<button data-act="waste-toggle" aria-expanded="${!!this._wasteOpen}">♻️ ${esc(t.waste)} · ${count} ${this._wasteOpen ? "▴" : "▾"}</button>`;
    if (!this._wasteOpen) return `<div class="waste-box">${head}</div>`;
    const kr = (v) => `${Number(v).toLocaleString(this._lang() === "da" ? "da-DK" : "en-GB", { maximumFractionDigits: 2 })} kr.`;
    const body = stores
      .map((store) => {
        const rows = store.items
          .map((w) => {
            const info = [];
            if (w.before) info.push(t.wasteBefore.replace("{price}", kr(w.before)));
            if (w.percent) info.push(`−${w.percent} %`);
            if (w.stock != null) info.push(t.wasteLeft.replace("{n}", w.stock));
            if (w.ends) {
              const d = this._fmtDate(w.ends);
              info.push(`${t.wasteEnds} ${d.day}. ${d.month}`);
            }
            return `<div class="rrow"><span>${esc(w.name)}<br><small>${esc(info.join(" · "))}</small></span><b>${esc(kr(w.price))}${w.per_kg ? "/kg" : ""}</b>
              <button data-act="waste-add" data-name="${esc(w.name)}" data-store="${esc(store.chain)}" title="${esc(t.wasteAdd)}" aria-label="${esc(t.wasteAdd)}" ${this._busy ? "disabled" : ""}>+</button></div>`;
          })
          .join("");
        return `<h4>${esc(store.store)}</h4><div class="rlist">${rows}</div>`;
      })
      .join("");
    return `<div class="waste-box">${head}<p>${esc(t.wasteHint)}</p>${body}</div>`;
  }

  _storeList(list, color) {
    const t = this.t;
    const left = list.items.filter((i) => !i.done).length;
    const rows = list.items
      .map((item, n) => {
        let cost = item.price != null
          ? `<span class="price ${item.offer ? "deal" : ""}">${esc(this._fmtPrice(item.price))}</span>`
          : item.guess != null
            ? `<span class="price guess" title="${esc(t.guess)}">~${esc(this._fmtPrice(item.guess))}</span>`
            : "";
        if (item.paid != null) {
          cost = `<button class="price paid" data-act="paid-open" data-key="${esc(item.key)}" title="${esc(t.paidEdit)}">${esc(t.paidShort)} ${esc(this._fmtPrice(item.paid))}</button>`;
        } else if (item.done && item.can_pay) {
          cost = `<button class="price pay" data-act="paid-open" data-key="${esc(item.key)}" title="${esc(t.paidEdit)}">${cost ? `${cost} · ` : ""}${esc(t.paidAsk)}</button>`;
        }
        if (this._payKey === item.key) {
          const k = `paid:${item.key}`;
          cost = `<span class="payin"><input type="number" inputmode="decimal" min="0" step="0.5" data-input="${esc(k)}" data-enter="paid-save" data-key="${esc(item.key)}" placeholder="${esc(t.paidPlaceholder)}" value="${esc(this._in[k] ?? (item.paid ?? ""))}">
            <button class="btn primary" data-act="paid-save" data-key="${esc(item.key)}" ${this._busy ? "disabled" : ""}>${esc(t.save)}</button>
            ${item.paid != null ? `<button class="link" data-act="paid-clear" data-key="${esc(item.key)}">${esc(t.paidForget)}</button>` : ""}</span>`;
        }
        const endsSoon = item.offer_ends && item.offer_ends <= this._addDay(this._todayIso());
        const ends = item.offer_ends_text && !item.done ? `<span class="ends ${endsSoon ? "soon" : ""}">${esc(item.offer_ends_text)}</span>` : "";
        const aisle = item.aisle ? `<small>${esc(item.aisle)}</small>` : "";
        return `<div class="li ${item.done ? "done" : ""}" data-act="tick" data-key="${esc(item.key)}" data-done="${item.done ? "1" : ""}">
            <span class="n">${n + 1}</span><span class="box">${item.done ? "✓" : ""}</span>
            <span class="txt">${esc(item.text)}${aisle}${item.waiting ? `<span class="ptxt">📴 ${esc(this.m.waits)}</span>` : ""}${item.uses ? `<span class="ptxt">${esc(item.uses)}</span>` : ""}${item.price_text ? `<span class="ptxt">${esc(item.price_text)}</span>` : ""}${item.wrote ? `<span class="ptxt">${esc(t.youWrote.replace("{name}", item.wrote))}</span>` : ""}${item.check && !item.done ? `<span class="chk ${esc(item.check)}">${esc(t.checks[item.check] || "")}</span>` : ""}${!item.done ? (item.alerts || []).map((x) => `<span class="alertline">⚠️ ${esc(x)}</span>`).join("") : ""}${item.was ? `<span class="wasline">💭 ${esc(t.firstThought.replace("{item}", item.was))}<button class="link" data-act="undo-swap" data-name="${esc(item.name)}" ${this._busy ? "disabled" : ""}>${esc(t.undoSwap)}</button></span>` : ""}${item.waste ? `<span class="waste">♻️ ${esc(item.waste)}</span>` : ""}${ends}</span>${cost}</div>`;
      })
      .join("");
    const total = list.total ? `${esc(this._fmtPrice(list.total))} · ` : "";
    return `<div class="store" style="--c:${color}">
        <h4><span>${esc(list.store)}</span><small>${total}${left} ${esc(t.itemsLeft)}</small></h4>
        <div class="hint">${esc(list.pending ? t.placeHint : t.walk)}</div>${rows}
        ${list.pending ? `<button class="btn primary" data-act="place" ${this._busy ? "disabled" : ""}>${this._icon("store-search-outline")}${esc(this._placing ? t.placeBusy : t.placeAll)}</button></div>` : list.generic ? "</div>" : `<div class="mini">${this._listInput(`add:${list.store}`, t.addItemPlaceholder.replace("{store}", list.store), `data-enter="shop-add" data-store="${esc(list.store)}"`)}<button class="btn" data-act="shop-add" data-store="${esc(list.store)}" ${this._busy ? "disabled" : ""}>${esc(t.addItem)}</button></div></div>`}`;
  }

  _timeLine(prefs) {
    const t = this.t;
    const std = Number(prefs.max_minutes) || 45;
    const per = prefs.day_minutes || {};
    const values = [...new Set([10, 15, 20, 25, 30, 40, 45, 60, 75, 90, 120, 150, 180, std, ...Object.values(per).map(Number)])].sort((a, b) => a - b);
    const opts = (cur, extra = "") =>
      extra + values.map((v) => `<option value="${v}" ${v === cur ? "selected" : ""}>${v} min</option>`).join("");
    const hasPer = Object.keys(per).length > 0;
    const open = this._timeOpen || hasPer;
    let days = "";
    if (open) {
      days = `<div class="timedays">${t.weekdaysShort
        .map((n, i) => {
          const cur = per[String(i)] !== undefined ? Number(per[String(i)]) : 0;
          return `<label class="${cur ? "own" : ""}"><b>${esc(n)}</b><select data-select="time-day" data-day="${i}" ${this._busy ? "disabled" : ""}>${opts(cur, `<option value="0" ${cur ? "" : "selected"}>${esc(t.timeStandard)}</option>`)}</select></label>`;
        })
        .join("")}</div>`;
    }
    const toggle = hasPer
      ? `<button class="link" data-act="time-same">${esc(t.timeSame)}</button>`
      : `<button class="link" data-act="time-open">${esc(open ? t.cancel : t.timePerDay)}</button>`;
    return `<div class="line"><span>⏱️ ${esc(t.time)}</span><select data-select="time-std" ${this._busy ? "disabled" : ""}>${opts(std)}</select>${toggle}</div>${days}`;
  }

  _favoritesLine(prefs) {
    const t = this.t;
    const chips = (prefs.favorites || [])
      .map((f) => `<span class="staple fav ${f.always ? "always" : ""}"><button class="favname" data-act="fav-toggle" data-name="${esc(f.name)}" data-always="${f.always ? "" : "1"}" title="${esc(t.favoriteToggle)}">${f.always ? "⭐ " : ""}${esc(f.name)}${f.always ? ` · ${esc(t.favoriteAlways.toLowerCase())}` : ""}</button><button class="x" data-act="fav-remove" data-name="${esc(f.name)}" aria-label="${esc(t.pantryRemove)}">×</button></span>`)
      .join("");
    return `<div class="line"><span>💚 ${esc(t.favorites)}</span>${chips}
          <input data-input="fav" data-enter="fav-add" placeholder="${esc(t.favoritesPlaceholder)}" value="${esc(this._in.fav || "")}">
          <button class="dayb wide ${this._favAlways ? "on" : ""}" data-act="fav-always">⭐ ${esc(t.favoriteAlways)}</button>
          <button class="btn" data-act="fav-add" ${this._busy ? "disabled" : ""}>${esc(t.avoidAdd)}</button></div>`;
  }

  _loadSteps() {
    try {
      return JSON.parse(localStorage.getItem("menumate-steps") || "{}") || {};
    } catch (_e) {
      return {};
    }
  }

  _saveSteps() {
    // Kun de seneste retter gemmes, så det ikke vokser for evigt.
    const keys = Object.keys(this._steps).sort().slice(-30);
    const keep = {};
    for (const k of keys) if ((this._steps[k] || []).length) keep[k] = this._steps[k];
    this._steps = keep;
    try {
      localStorage.setItem("menumate-steps", JSON.stringify(keep));
    } catch (_e) {
      /* privat vindue eller fuld: så huskes det bare ikke */
    }
  }

  _confirmBar(dinners) {
    const t = this.t;
    const confirm = this._confirmMove;
    const named = (iso) => {
      const x = dinners.find((d) => d.date === iso);
      const f = this._fmtDate(iso);
      return { dish: x ? x.dish : "?", day: `${f.weekday} ${f.day}.` };
    };
    if (confirm) {
      const a1 = named(confirm.from);
      const b1 = named(confirm.to);
      const text = t.moveConfirm.replace("{a}", a1.dish).replace("{da}", a1.day).replace("{b}", b1.dish).replace("{db}", b1.day);
      return `<div class="movebar confirm">${this._icon("swap-vertical")}<span>${esc(text)}</span>
        <button class="btn primary" data-act="move-yes" ${this._busy ? "disabled" : ""}>${esc(t.moveYes)}</button>
        <button class="btn" data-act="move-cancel">${esc(t.cancel)}</button></div>`;
    }
    return "";
  }

  /** Datoerne, en ny menu kommer til at dække. Samme regler som menu_days og rest_of_week. */
  _span(period, prefs, today) {
    const week = (prefs.weekdays || []).map(Number);
    const on = week.length && week.length < 7 ? new Set(week) : null;
    const nr = (iso) => (new Date(`${iso}T12:00:00`).getDay() + 6) % 7;
    const start = period === "next_week" ? this._shiftDays(this._monday(today), 7) : today;
    const count = on ? on.size : Number(prefs.dinners) || 7;
    const days = [];
    for (let i = 0; i < 28 && days.length < count; i++) {
      const iso = this._shiftDays(start, i);
      if (period === "rest_of_week" && i && nr(iso) === 0) break;
      if (!on || on.has(nr(iso))) days.push(iso);
    }
    return days;
  }

  _startPanel(dinners, prefs, today) {
    const t = this.t;
    return `<div class="startbox"><div class="starthead"><b>${esc(t.startAsk)}</b><button class="link" data-act="make">${esc(t.cancel)}</button></div>${this._startRows(dinners, prefs, today)}</div>`;
  }

  /** Resten af ugen eller næste uge. Med ``up`` bliver menuen lavet af det, der er hjemme. */
  _startRows(dinners, prefs, today, up = false) {
    const t = this.t;
    const day = (iso) => { const f = this._fmtDate(iso); return `${f.weekday} ${f.day}. ${f.month}`; };
    const monday = this._shiftDays(this._monday(today), 7);
    const weekend = this._shiftDays(monday, -2) <= today;
    const all = { rest_of_week: this._shiftDays(monday, -1) === today ? t.startOnly : t.startRest, next_week: t.startNext };
    // I weekenden er næste uge det normale valg, ellers er det resten af denne uge.
    const order = weekend ? ["next_week", "rest_of_week"] : ["rest_of_week", "next_week"];
    return order.map((key, i) => {
      const days = this._span(key, prefs, today);
      const text = !days.length ? t.startNone : days.length === 1 ? day(days[0]) : `${day(days[0])} – ${day(days[days.length - 1])}`;
      const now = dinners.some((d) => d.date >= today && d.date < monday);
      const later = dinners.some((d) => d.date >= monday);
      const hint = (key === "next_week"
        ? [later && t.startRedo, now && t.startKeeps]
        : days.length ? [now && t.startReplaces, later && t.startLater] : []).filter(Boolean).join(" · ");
      return `<button class="startopt ${i ? "" : "main"}" data-act="make-from" data-up="${up ? 1 : ""}" data-period="${key}" ${days.length ? "" : "disabled"}>
          <b>${esc(all[key])}</b><span>${esc(text)}${days.length ? ` · ${days.length} ${esc(this._dinnerWord(days.length))}` : ""}</span>${hint ? `<small>${esc(hint)}</small>` : ""}</button>`;
    }).join("");
  }

  _movable(d, today) {
    // Restedage følger dagen før, og det, der er lavet eller er gået, flyttes ikke.
    return !d.leftovers_from && !d.cooked && d.date >= today;
  }

  _moveTo(date) {
    const from = this._moveFrom;
    this._moveFrom = null;
    if (!from || from === date) {
      this._render();
      return;
    }
    // Spørg først, så man ikke bytter ved en fejl.
    this._confirmMove = { from, to: date };
    this._render();
  }

  _moveYes() {
    const c = this._confirmMove;
    this._confirmMove = null;
    if (!c) return;
    this._open.delete(c.from);
    this._open.delete(c.to);
    this._call("menumate", "swap_dishes", { date: c.from, other_date: c.to }, this.t.moved);
  }

  _dropTarget(x, y, source) {
    // Den løftede ret ligger øverst, så se under den efter dagen, den slippes på.
    for (const el of this.shadowRoot.elementsFromPoint(x, y)) {
      const day = el.closest && el.closest(".day[data-day]");
      if (day && day !== source) return day.dataset.movable ? day : null;
    }
    return null;
  }

  _bindGrip(el) {
    // Træk med mus eller finger. Et kort tryk uden at trække virker som "Byt dag".
    const date = el.dataset.grip;
    const clear = () => this.shadowRoot.querySelectorAll(".day.over, .day.lifted").forEach((d) => d.classList.remove("over", "lifted"));
    el.addEventListener("pointerdown", (ev) => {
      if (this._busy || (ev.button !== undefined && ev.button !== 0)) return;
      ev.preventDefault();
      try { el.setPointerCapture(ev.pointerId); } catch (_e) { /* ikke alle browsere */ }
      this._drag = { date, x: ev.clientX, y: ev.clientY, moving: false, over: null };
    });
    el.addEventListener("pointermove", (ev) => {
      const drag = this._drag;
      if (!drag || drag.date !== date) return;
      if (!drag.moving && Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) < 6) return;
      drag.moving = true;
      const source = el.closest(".day");
      clear();
      source.classList.add("lifted");
      source.style.transform = `translate(${ev.clientX - drag.x}px, ${ev.clientY - drag.y}px)`;
      const target = this._dropTarget(ev.clientX, ev.clientY, source);
      drag.over = target && target !== source ? target.dataset.day : null;
      if (drag.over) target.classList.add("over");
    });
    const end = (ev, cancelled) => {
      const drag = this._drag;
      if (!drag || drag.date !== date) return;
      this._drag = null;
      const source = el.closest(".day");
      if (source) source.style.transform = "";
      clear();
      if (cancelled) {
        if (this._pendingRender) this._render();
        return;
      }
      if (drag.moving) {
        if (drag.over) {
          this._moveFrom = date;
          this._moveTo(drag.over);
        } else if (this._pendingRender) this._render();
        return;
      }
      // Bare et tryk: vælg retten, og tryk så på den dag, den skal byttes med.
      if (this._moveFrom === date) this._moveFrom = null;
      else if (this._moveFrom) return this._moveTo(date);
      else this._moveFrom = date;
      this._render();
    };
    el.addEventListener("pointerup", (ev) => end(ev, false));
    el.addEventListener("pointercancel", (ev) => end(ev, true));
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        if (this._moveFrom && this._moveFrom !== date) this._moveTo(date);
        else {
          this._moveFrom = this._moveFrom === date ? null : date;
          this._render();
        }
      }
      if (ev.key === "Escape" && this._moveFrom) {
        this._moveFrom = null;
        this._render();
      }
    });
  }

  _bind() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-receipt-file]").forEach((input) =>
      input.addEventListener("change", () => {
        const files = [...(input.files || [])];
        input.value = "";
        if (files.length) this._bonAdd(files);
      })
    );
    root.querySelectorAll("[data-recipe-file]").forEach((input) =>
      input.addEventListener("change", () => {
        const files = [...(input.files || [])];
        input.value = "";
        if (files.length) this._pageAdd(files);
      })
    );
    root.querySelectorAll("[data-recipe-picture]").forEach((input) =>
      input.addEventListener("change", () => {
        const file = (input.files || [])[0];
        input.value = "";
        if (file) this._photoPick(file);
      })
    );
    root.querySelectorAll("[data-load-recipes]").forEach((input) =>
      input.addEventListener("change", () => {
        const file = (input.files || [])[0];
        input.value = "";
        if (file) this._loadFile(file);
      })
    );
    this._wireSpot(root);
    root.querySelectorAll("[data-booksearch]").forEach((input) =>
      input.addEventListener("input", () => {
        this._in.rbq = input.value;
        this._bookFilter();
      })
    );
    root.querySelectorAll("[data-mix]").forEach((box) =>
      box.addEventListener("change", () => this._mixTick(box))
    );
    root.querySelectorAll("[data-wish]").forEach((input) => {
      input.addEventListener("input", () => (this._wish[input.dataset.wish] = input.value));
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          const key = input.dataset.wish;
          // Ret kan fortrydes, byt kan ikke, så Enter retter.
          input.blur();
          if (key === "__many") this._swap([...this._picked], this._wish[key]);
          else this._adjust(key);
        }
      });
    });
    root.querySelectorAll("[data-pantry]").forEach((input) => {
      input.addEventListener("input", () => (this._pantryText = input.value));
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
          ev.preventDefault();
          input.blur(); // et felt, der skrives i, tegnes ikke om, så teksten ville blive stående
          this._pantryAdd();
        }
      });
    });
    root.querySelectorAll("[data-input]").forEach((input) => {
      input.addEventListener("input", () => (this._in[input.dataset.input] = input.value));
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && input.dataset.enter && !ev.shiftKey && !ev.isComposing) {
          ev.preventDefault();
          input.blur();
          this._act({ dataset: { ...input.dataset, act: input.dataset.enter } });
        }
        if (ev.key === "Escape" && input.dataset.input === "edit") {
          this._edit = null;
          delete this._in.edit;
          input.blur();
        }
      });
    });
    root.querySelectorAll("[data-select]").forEach((sel) =>
      sel.addEventListener("change", () => {
        sel.blur(); // valget er truffet; kortet må gerne tegnes om igen
        if (["rb-day", "rb-as", "rb-other"].includes(sel.dataset.select)) {
          this._bookSelect(sel);
          return;
        }
        if (sel.dataset.select.startsWith("hm-")) {
          this._hmSelect(sel.dataset.select, sel.value);
          return;
        }
        if (sel.dataset.select === "history-days") {
          this._histCache = {};
          this._call("menumate", "set_history_days", { days: Number(sel.value) }, this.t.keepSaved).then(() =>
            this._loadHistory(this._histWeek || this._monday(this._todayIso()), true)
          );
          return;
        }
        if (sel.dataset.select === "receipt-store") {
          this._receiptStore = sel.value;
          if (sel.value !== "__other") delete this._in["receipt-store"];
          this._render();
          if (sel.value === "__other") {
            const box = this.shadowRoot.querySelector('input[data-input="receipt-store"]');
            if (box) box.focus();
          }
          return;
        }
        if (sel.dataset.select === "theme") {
          this._themeOwn = sel.value === "__own";
          if (this._themeOwn) this._render();
          else this._call("menumate", "set_theme", { theme: sel.value }, this.t.themeSaved);
          return;
        }
        if (sel.dataset.select === "me") {
          this._meNow = sel.value;
          try {
            localStorage.setItem("menumate-me", sel.value);
          } catch (_e) {
            /* privat vindue: gælder så kun nu */
          }
          this._render();
          return;
        }
        if (sel.dataset.select === "tell") {
          if (sel.value) this._phones.push(sel.value);
          this._render();
          return;
        }
        if (sel.dataset.select === "line-cat") this._lineCat = sel.value;
        if (sel.dataset.select === "rema-account") this._remaAccount = sel.value;
        if (sel.dataset.select === "rema-all") this._remaAll = !!sel.value;
        if (sel.dataset.select === "weekly") this._call("menumate", "set_weekly_dish", { name: sel.dataset.name, times: Number(sel.value) }, this.t.weeklySaved);
        if (sel.dataset.select === "cook") this._call("menumate", "set_cook", { date: sel.dataset.date, person: sel.value }, this.t.cookSaved);
        if (sel.dataset.select === "store-phone" && sel.value) this._call("menumate", "set_store_notice", { person: sel.dataset.name, phone: [...this._storePhones(sel.dataset.name), sel.value].join(",") }, this.t.saved);
        if (sel.dataset.select === "cook-phone") this._call("menumate", "set_cook_options", { person: sel.dataset.name, phone: sel.value }, this.t.cookSaved);
        if (sel.dataset.select === "milk") this._call("menumate", "set_milk", { milk: sel.value }, this.t.milkSaved);
        if (sel.dataset.select === "time-std") this._call("menumate", "set_cooking_time", { minutes: Number(sel.value) }, this.t.timeSaved);
        if (sel.dataset.select === "time-day") {
          const day = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][Number(sel.dataset.day)];
          this._call("menumate", "set_cooking_time", { minutes: Number(sel.value), days: [day] }, this.t.timeSaved);
        }
        if (sel.dataset.select === "own-count") this._call("menumate", "set_own_recipe_count", { count: Number(sel.value) }, this.t.saved);
        if (sel.dataset.select === "start-lead") {
          const time = this._in.dinner !== undefined ? this._in.dinner : (this._prefs().dinner_time || "");
          this._call("menumate", "set_dinner_time", { time, lead: Number(sel.value) }, this.t.saved);
        }
        if (sel.dataset.select === "leftovers") this._call("menumate", "set_menu_days", { leftovers: this._leftoverKey(sel.value) }, this.t.daysSaved);
      })
    );
    const editing = root.querySelector('input[data-input="edit"]');
    if (editing && this._focusEdit) {
      this._focusEdit = false;
      editing.focus();
      editing.select();
    }
    root.querySelectorAll("input[data-color]").forEach((box) => {
      // Live forhåndsvisning, mens man trækker i farvevælgeren; gemmes, når man slipper.
      box.addEventListener("input", () => {
        const card = root.querySelector("ha-card");
        const role = box.dataset.color;
        if (!card) return;
        if (role === "text") card.style.setProperty("--mm-on", box.value);
        else if (role === "title") card.style.setProperty("--mm-title", box.value);
        else if (role === "title2") card.style.setProperty("--mm-title-2", box.value);
        else {
          card.style.setProperty(role === "a" ? "--mm-a" : "--mm-b", box.value);
          const hero = root.querySelector(".hero");
          if (hero) hero.classList.remove("mono");
        }
      });
      box.addEventListener("change", () => {
        box.blur();
        this._setColor(box.dataset.color, box.value);
      });
    });
    root.querySelectorAll("[data-reset]").forEach((box) =>
      box.addEventListener("change", () => {
        if (box.checked) this._resetParts.add(box.dataset.reset);
        else this._resetParts.delete(box.dataset.reset);
        this._armReset = false;
        this._render();
      })
    );
    this._bindActions(root);
    // En anden dag har en anden ret at beholde til gæsterne
    const guests = root.querySelector('input[data-input="hmDate"]');
    if (guests) guests.addEventListener("change", () => {
      if (this._party) this._party.keep = false;
      this._render();
    });
    root.querySelectorAll("[data-grip]").forEach((el) => this._bindGrip(el));
    const video = root.querySelector("[data-video]");
    if (video && this._camera) {
      video.appendChild(this._camera.video);
      this._camera.video.play().catch(() => {});
    }
    root.querySelectorAll('li[data-act="step"]').forEach((el) =>
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          this._act(el);
        }
      })
    );
  }

  _act(el) {
    if (String(el.dataset.act).startsWith("rb-")) return this._bookAct(el);
    if (String(el.dataset.act).startsWith("hm-")) return this._hmAct(el.dataset.act, el);
    const { act, date, verdict, name, field, delta } = el.dataset;
    const ids = this._ids();
    switch (act) {
      case "chili":
        if ((this._hass.states[ids.menu].attributes.preferences || {}).spice !== el.dataset.level) {
          this._call("menumate", "set_spice", { spice: el.dataset.level }, this.t.chiliSaved);
        }
        break;
      case "tab":
        if (this._camera) this._scanStop(); // kameraet må ikke stå tændt bag en anden fane
        this._tab = el.dataset.tab || "menu";
        if (LOST.size) this._keepTab();
        this._bookFailed = null; // prøv igen, hvis opskrifterne ikke kunne hentes
        this._armClear = false;
        this._armReset = false;
        this._render();
        break;
      case "simple":
        if (this._camera) this._scanStop();
        this._simpleOn = !this._simpleOn;
        this._tab = "";
        try {
          window.localStorage.setItem(SIMPLE_KEY, this._simpleOn ? "1" : "0");
        } catch (err) {
          /* fx privat vindue: valget gælder så kun, til siden genindlæses */
        }
        this._render();
        break;
      case "planner":
        PLANNER.openPlanner(this);
        break;
      case "hub":
        HUB.openHub(this._hass);
        break;
      case "tab-move":
        this._moveTab(el.dataset.tab, Number(el.dataset.step));
        break;
      case "tab-reset":
        this._saveOrder(null);
        this._render();
        break;
      case "text-auto": {
        const now = this._colors();
        const stored = this._theme && this._theme.key === "custom" ? this._theme : null;
        this._saveTheme({ key: "custom", a: stored ? stored.a : HEX_RE.test(now.a) ? now.a : "#1fae6a", b: stored ? stored.b : HEX_RE.test(now.b) ? now.b : "#ff8a1f", text: "auto", title: "auto", title2: "auto" });
        this._render();
        break;
      }
      case "history-open":
        this._historyOpen = true;
        this._histWeek = this._histWeek || this._monday(this._todayIso());
        this._loadHistory(this._histWeek, true);
        break;
      case "history-close":
        this._historyOpen = false;
        this._render();
        break;
      case "history-prev":
      case "history-next": {
        const step = act === "history-prev" ? -7 : 7;
        this._histWeek = this._shiftDays(this._histWeek || this._monday(this._todayIso()), step);
        this._histOpenDay = null;
        this._loadHistory(this._histWeek);
        break;
      }
      case "history-day":
        this._histOpenDay = this._histOpenDay === date ? null : date;
        this._render();
        break;
      case "again": {
        const prefs = this._hass.states[ids.menu].attributes.preferences || {};
        const wish = this.t.againWish.replace("{dish}", name);
        const current = String(prefs.next_wishes || "").trim();
        if (current.toLowerCase().includes(String(name).toLowerCase())) {
          this._say(this.t.againAlready);
          this._render();
          break;
        }
        const next = current ? `${current}, ${wish}` : wish;
        this._call("menumate", "set_wishes", { next_menu: next.slice(0, 255) }, this.t.againSaved);
        break;
      }
      case "look":
        LOOK.openLook(this._hass, "menumate", { accent: this._colors().a, use: ["style", "tone", "size"] });
        break;
      case "palette":
        this._paletteOpen = !this._paletteOpen;
        this._render();
        break;
      case "theme":
        if (THEMES[el.dataset.theme]) {
          this._saveTheme({ key: el.dataset.theme });
          this._paletteOpen = false;
          this._say(this.t.colorsSaved);
          this._render();
        }
        break;
      case "receipt-add": {
        const amount = this._amount(this._in.receipt);
        if (!(amount > 0)) {
          this._say(this.t.receiptBad, true);
          this._render();
          break;
        }
        const picked = this._receiptStore || "";
        const store = (picked === "__other" ? this._in["receipt-store"] || "" : picked).trim();
        const typed = this._in.receipt;
        delete this._in.receipt;
        delete this._in["receipt-store"];
        if (picked === "__other") this._receiptStore = store; // næste kvittering: samme butik
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._callKeep("add_receipt", store ? { amount, store } : { amount }, this.t.receiptSaved, { receipt: typed });
        break;
      }
      case "receipt-remove":
        this._call("menumate", "remove_receipt", { id: el.dataset.id }, null);
        break;
      case "budget-save": {
        // Et tomt felt må ikke slå budgettet fra. Det gør man ved at skrive 0.
        const typed = String(this._in.budget || "").trim();
        const amount = this._amount(typed);
        if (!typed || !(amount >= 0)) {
          this._say(this.t.budgetBad, true);
          this._render();
          break;
        }
        delete this._in.budget;
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._call("menumate", "set_budget", { amount: Math.round(amount) }, this.t.budgetSaved);
        break;
      }
      case "reset":
        if (!this._resetParts.size) break;
        if (!this._armReset) {
          this._armReset = true;
          this._render();
          setTimeout(() => {
            if (this._armReset) {
              this._armReset = false;
              this._render();
            }
          }, 5000);
          break;
        }
        this._armReset = false;
        {
          const what = [...this._resetParts];
          this._resetParts = new Set();
          this._call("menumate", "reset_memory", { what }, this.t.resetDone);
        }
        break;
      case "clear-ticked":
        this._call("menumate", "clear_shopping_list", { only_checked: true }, this.t.clearedTicked);
        break;
      case "receipt-date-open":
        this._dateOpen = el.dataset.id;
        this._render();
        break;
      case "receipt-date": {
        const day = (this._in[`date:${el.dataset.id}`] || "").trim();
        this._dateOpen = null;
        if (!day) this._render();
        else this._call("menumate", "update_receipt", { id: el.dataset.id, date: day }, this.t.dateSaved);
        break;
      }
      case "reload":
        window.location.reload();
        break;
      case "bon-lines":
        if (this._linesOpen === el.dataset.id) {
          this._linesOpen = null;
          this._render();
        } else this._loadLines(el.dataset.id);
        break;
      case "bon-recheck":
        this._bonChange("recheck_receipt", { id: el.dataset.id });
        break;
      case "line-edit":
      case "line-cancel":
        this._lineReset(act !== "line-edit" ? null : el.dataset.i === "new" ? "new" : Number(el.dataset.i));
        this._render();
        break;
      case "line-remove": {
        const x = this._lines && this._lines.lines[this._lineEdit];
        if (!x) break;
        if (this._lineArm) this._bonChange("remove_receipt_line", { id: this._linesOpen, line: this._lineEdit, text: x.text });
        else {
          this._lineArm = true;
          this._render();
        }
        break;
      }
      case "line-store": {
        const x = this._lines && this._lines.lines[this._lineEdit];
        if (x) this._bonChange("store_receipt_line", { id: this._linesOpen, line: this._lineEdit, text: x.text });
        break;
      }
      case "line-fixmate":
        this._bonChange("save_to_fixmate", { id: this._linesOpen, line: this._lineEdit });
        break;
      case "check-run":
        this._checkCall("check_economy").then(() => {
          const box = this.shadowRoot.querySelector("[data-check]");
          if (box && box.scrollIntoView) box.scrollIntoView({ block: "nearest" });
        });
        break;
      case "check-fix": {
        const all = el.dataset.id === "estimate";
        if (all && !this._checkArm) {
          this._checkArm = true;
          this._render();
          break;
        }
        const data = { id: el.dataset.id };
        if (el.dataset.do) data.action = el.dataset.do;
        this._checkCall("fix_economy", data);
        break;
      }
      case "dish-drop":
        if (this._dropArm === date) this._dropDish(date, true);
        else {
          this._dropArm = date;
          this._render();
        }
        break;
      case "dish-undo":
        this._dropDish(date, false);
        break;
      case "line-save": {
        const fresh = this._lineEdit === "new";
        const x = fresh ? { name: "", amount: "", price: "" } : this._lines && this._lines.lines[this._lineEdit];
        if (!x) break;
        const raw = this._in["line-price"];
        const price = raw === undefined ? Number(x.price) || 0 : raw.trim() === "" ? 0 : this._amount(raw);
        if (!(price >= 0) && (fresh || this._in["line-price"] !== undefined)) {
          this._say(this.t.lineBadPrice, true);
          break;
        }
        const data = { id: this._linesOpen, name: this._in["line-name"] ?? x.name, amount: this._in["line-amount"] ?? x.amount, price };
        // En rabat er et minusbeløb. Er prisen ikke rørt, sendes den ikke med.
        if (!fresh && this._in["line-price"] === undefined) delete data.price;
        const cat = this._lineCat || x.category;
        if (cat) data.category = cat;
        if (fresh) this._bonChange("add_receipt_line", data);
        else this._bonChange("update_receipt_line", { ...data, line: this._lineEdit, text: x.text });
        break;
      }
      case "bon-drop":
        this._bonDrop(Number(el.dataset.i));
        this._render();
        break;
      case "bon-clear":
        this._bonDrop();
        this._render();
        break;
      case "bon-one":
        this._readReceipt(false);
        break;
      case "bon-many":
        this._readReceipt(true);
        break;
      case "bought-mode": {
        // Er i dag i den periode, man så på, så vis ugen eller måneden med i dag.
        const [from, to] = this._boughtRange();
        const now = this._todayIso();
        this._boughtAt = from <= now && now <= to ? now : to;
        this._boughtMode = el.dataset.key;
        this._boughtOpen = null;
        this._render();
        break;
      }
      case "bought-prev":
      case "bought-next": {
        const [first, last] = this._boughtRange();
        this._boughtAt = act === "bought-prev" ? this._shiftDays(first, -1) : this._shiftDays(last, 1);
        this._render();
        break;
      }
      case "bought-open":
        this._boughtOpen = this._boughtOpen === el.dataset.key ? null : el.dataset.key;
        delete this._in.catlimit; // det skrevne hørte til en anden slags varer
        this._render();
        break;
      case "limit-save": {
        const typed = String(this._in.catlimit ?? "").trim();
        const amount = this._amount(typed);
        if (!typed && this._in.catlimit === undefined) break; // intet er ændret
        if (!typed || !(amount >= 0)) {
          this._say(this.t.limitBad, true);
          this._render();
          break;
        }
        delete this._in.catlimit;
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._call("menumate", "set_category_limit", { category: el.dataset.key, amount }, amount ? this.t.limitSaved : this.t.limitGone).then((ok) => {
          if (!ok) this._in.catlimit = typed;
          this._boughtData = null;
          this._render();
        });
        break;
      }
      case "clear-list":
        if (!this._armClear) {
          this._armClear = true;
          this._render();
          setTimeout(() => {
            if (this._armClear) {
              this._armClear = false;
              this._render();
            }
          }, 5000);
          break;
        }
        this._armClear = false;
        this._call("menumate", "clear_shopping_list", {}, this.t.cleared);
        break;
      case "paid-open":
        this._payKey = this._payKey === el.dataset.key ? null : el.dataset.key;
        this._render();
        {
          const box = this.shadowRoot.querySelector(`input[data-input="paid:${CSS.escape(el.dataset.key)}"]`);
          if (box) box.focus();
        }
        break;
      case "paid-save": {
        const k = `paid:${el.dataset.key}`;
        // Er der ikke skrevet noget nyt, gælder det tal, der står i feltet.
        const box = this.shadowRoot.querySelector(`input[data-input="${CSS.escape(k)}"]`);
        const price = this._amount(this._in[k] ?? (box ? box.value : ""));
        if (!(price > 0)) {
          this._say(this.t.paidBad, true);
          this._render();
          break;
        }
        delete this._in[k];
        this._payKey = null;
        this._call("menumate", "set_paid_price", { key: el.dataset.key, price }, this.t.paidSaved);
        break;
      }
      case "paid-clear":
        delete this._in[`paid:${el.dataset.key}`];
        this._payKey = null;
        this._call("menumate", "set_paid_price", { key: el.dataset.key }, this.t.paidForgotten);
        break;
      case "dinner-save":
        this._call("menumate", "set_dinner_time", { time: this._in.dinner ?? (this._prefs().dinner_time || "") }, this.t.saved);
        delete this._in.dinner;
        break;
      case "dinner-off":
        delete this._in.dinner;
        this._call("menumate", "set_dinner_time", { time: "" }, this.t.saved);
        break;
      case "recipe-keep":
        this._call("menumate", "save_as_recipe", { date }, this.t.recipeSaved);
        break;
      case "easy":
        this._call("menumate", "easy_evening", { date }, this.t.easyStarted);
        break;
      case "move-start":
        this._moveFrom = date;
        this._render();
        break;
      case "seasoning":
        if (((this._hass.states[ids.menu].attributes.preferences || {}).seasoning || "normal") !== el.dataset.level) {
          this._call("menumate", "set_seasoning", { level: el.dataset.level }, this.t.chiliSaved);
        }
        break;
      case "time-open":
        this._timeOpen = !this._timeOpen;
        this._render();
        break;
      case "time-same": {
        this._timeOpen = false;
        const prefs = this._hass.states[ids.menu].attributes.preferences || {};
        const days = Object.keys(prefs.day_minutes || {}).map((d) => ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][Number(d)]);
        if (days.length) this._call("menumate", "set_cooking_time", { minutes: 0, days }, this.t.timeSaved);
        else this._render();
        break;
      }
      case "fav-always":
        this._favAlways = !this._favAlways;
        this._render();
        break;
      case "fav-add": {
        const text = this._take("fav");
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        if (text) this._callKeep("add_favorite_item", { name: text, always: this._favAlways }, this.t.favoriteAdded, { fav: text });
        break;
      }
      case "fav-toggle":
        this._call("menumate", "add_favorite_item", { name, always: !!el.dataset.always }, null);
        break;
      case "fav-remove":
        this._call("menumate", "remove_favorite_item", { name }, null);
        break;
      case "step": {
        const key = el.dataset.key;
        const i = Number(el.dataset.step);
        const set = new Set(this._steps[key] || []);
        if (set.has(i)) set.delete(i);
        else set.add(i);
        this._steps[key] = [...set].sort((a, b) => a - b);
        this._saveSteps();
        this._render();
        break;
      }
      case "steps-reset":
        delete this._steps[el.dataset.key];
        this._saveSteps();
        this._render();
        break;
      case "move-yes":
        this._moveYes();
        break;
      case "move-cancel":
        this._confirmMove = null;
        this._moveFrom = null;
        this._render();
        break;
      case "move-to":
        this._moveTo(date);
        break;
      case "noop":
        break;
      case "toggle":
        if (this._open.has(date)) this._open.delete(date);
        else this._open.add(date);
        this._render();
        break;
      case "select":
        this._selecting = !this._selecting;
        this._picked.clear();
        this._render();
        break;
      case "pick":
        if (this._picked.has(date)) this._picked.delete(date);
        else this._picked.add(date);
        this._render();
        break;
      case "make":
        this._askStart = !this._askStart;
        this._render();
        break;
      case "make-from":
        this._askStart = false;
        if (el.dataset.up) this._homeOpen = "";
        this._say(this.t.started);
        this._menu("generate_plan", { period: el.dataset.period, ...(el.dataset.up ? { use_up: true } : {}) }).catch((err) => {
          this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
          this._render();
        });
        this._render();
        break;
      case "tick": {
        const todoId = ids.todo;
        if (OUT && (todoId || this._offline())) {
          // Krydset vises med det samme og bliver sendt nu, eller når der er forbindelse igen
          OUT.tick(el.dataset.key, !el.dataset.done);
          if (this._offline()) this._waited = true;
          this._render();
          this._flush();
          return;
        }
        if (!todoId) return;
        const done = !el.dataset.done;
        this._hass
          .callService("todo", "update_item", {
            entity_id: todoId,
            item: el.dataset.key,
            status: done ? "completed" : "needs_action",
          })
          .catch((err) => {
            this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
            this._render();
          });
        break;
      }
      case "rate": {
        if (verdict === "dislike") {
          this._whoFor = this._whoFor === date ? null : date;
          this._whoPicked.clear();
          this._render();
          return;
        }
        this._rate(date, verdict, null);
        break;
      }
      case "who":
        if (this._whoPicked.has(name)) this._whoPicked.delete(name);
        else this._whoPicked.add(name);
        this._render();
        break;
      case "who-all":
        this._whoPicked.clear();
        this._render();
        break;
      case "dislike-save":
        this._rate(date, "dislike", [...this._whoPicked]);
        this._whoFor = null;
        break;
      case "eat-open": {
        if (this._eatFor === date) {
          this._eatFor = null;
        } else {
          const dinner = (this._hass.states[ids.menu].attributes.dinners || []).find((x) => x.date === date) || {};
          this._eatFor = date;
          this._eat = {
            adults: dinner.extra_adults || 0,
            children: dinner.extra_children || 0,
            absent: new Set(dinner.absent || []),
          };
        }
        this._render();
        break;
      }
      case "eat-step":
        this._eat[field] = Math.max(0, Math.min(20, this._eat[field] + Number(delta)));
        this._render();
        break;
      case "eat-away":
        if (this._eat.absent.has(name)) this._eat.absent.delete(name);
        else this._eat.absent.add(name);
        this._render();
        break;
      case "eat-save":
        this._eatSave(date);
        break;
      case "eat-reset":
        this._eat = { adults: 0, children: 0, absent: new Set() };
        this._eatSave(date);
        break;
      case "pantry-add":
        this._pantryAdd();
        break;
      case "pantry-remove":
        this._call("menumate", "remove_pantry_item", { name }, null);
        break;
      case "pantry-throw":
        this._edit = null;
        delete this._in.edit;
        delete this._in.editunit;
        this._blur();
        this._call("menumate", "throw_out", { name }, this.t.thrownSaved);
        break;
      case "recalc":
        this._call("menumate", "recalculate_shopping_list", {}, this.t.recalculated);
        break;
      case "place":
        this._placing = true;
        this._call("menumate", "place_own_items", {}, this.t.placed).finally(() => {
          this._placing = false;
          this._render();
        });
        break;
      case "own-prices":
        this._call("menumate", "update_own_prices", {}, this.t.ownUpdated);
        break;
      case "tell-remove":
        this._phones = this._phones.filter((v) => v !== name);
        this._render();
        break;
      case "tell-send": {
        const phones = this._phones;
        this._phones = [];
        this._call("menumate", "send_to_phones", { phones }, this.t.tellSent).then((ok) => {
          if (ok || this._phones.length) return;
          this._phones = phones; // gik det galt, skal man ikke vælge igen
          this._render();
        });
        break;
      }
      case "fb-tag":
      case "fb-comment": {
        const dinner = (this._hass.states[ids.menu].attributes.dinners || []).find((x) => x.date === date);
        if (!dinner) break;
        const old = dinner.feedback || { tags: [], comment: "" };
        const k = el.dataset.act === "fb-tag" ? el.dataset.key : "";
        // Det sidst trykkede står til sidst: det vinder over sin modsætning.
        const tags = k && old.tags.includes(k) ? old.tags.filter((x) => x !== k) : [...old.tags, ...(k ? [k] : [])];
        const typed = this._in[`fb:${date}`];
        delete this._in[`fb:${date}`];
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._callKeep("dish_feedback", { dish: dinner.dish, feedback: tags, comment: (typed !== undefined ? typed : old.comment).trim() }, this.t.fbSaved, typed ? { [`fb:${date}`]: typed } : {});
        break;
      }
      case "fb-forget":
        this._call("menumate", "dish_feedback", { dish: name, feedback: [], comment: "" }, null);
        break;
      case "cook-open":
        this._openCook(date);
        break;
      case "timer-stop":
        this._call("menumate", "stop_timer", { id: el.dataset.id }, null);
        break;
      case "vote":
        this._call("menumate", "vote", { date, dish: name, person: this._me(), vote: el.dataset.vote }, null);
        break;
      case "bar-ask":
        this._barAsk(date);
        break;
      case "bar-use":
        this._call("menumate", "use_bottle", { date, bottle: el.dataset.id, cl: Number(el.dataset.cl) }, this.t.barUsed).then((ok) => {
          if (ok) this._bar = null;
          this._render();
        });
        break;
      case "bar-undo":
        this._call("menumate", "undo_bottle", { date }, this.t.barBack);
        break;
      case "vote-ask":
        this._call("menumate", "ask_for_votes", { phones: this._phones, path: window.location.pathname }, this.t.voteAsked).then((ok) => {
          if (!ok) return;
          this._phones = [];
          this._render();
        });
        break;
      case "say":
        this._saySend();
        break;
      case "say-fold":
        this._sayOpen = !this._sayOpen;
        this._said = "";
        this._render();
        break;
      case "scan":
        this._scanStart();
        break;
      case "scan-close":
        this._scanStop();
        this._render();
        break;
      case "scan-type":
        this._scanStop();
        this._scan = { view: "type" };
        this._render();
        break;
      case "scan-find": {
        const code = (this._in.scancode || "").trim();
        this._blur();
        if (code) this._scanCode(code);
        break;
      }
      case "scan-frozen":
        this._scan.frozen = !this._scan.frozen;
        this._render();
        break;
      case "scan-save":
        this._scanSave();
        break;
      case "miss-have":
        this._missing(date, name, true);
        break;
      case "miss-buy":
        this._missing(date, name, false);
        break;
      case "adjust":
        this._adjust(date);
        break;
      case "adjust-undo":
        this._call("menumate", "undo_adjustment", { date }, this.t.adjustUndone);
        break;
      case "swap":
        this._swap([date], this._wish[date]);
        break;
      case "leftovers-on":
        this._call("menumate", "set_leftovers", { date, leftovers: true }, this.t.leftoversSaved);
        break;
      case "leftovers-off":
        this._call("menumate", "set_leftovers", { date, leftovers: false }, this.t.leftoversOff);
        break;
      case "swap-selected":
        this._swap([...this._picked], this._wish.__many);
        break;
      case "stop":
        if (!this._armStop) {
          this._armStop = true;
          clearTimeout(this._armStopTimer);
          this._armStopTimer = setTimeout(() => {
            this._armStop = false;
            this._render();
          }, 4000);
          this._render();
          return;
        }
        this._armStop = false;
        this._call("menumate", "stop_generation", {}, this.t.stopped);
        break;
      case "day": {
        const prefs = this._hass.states[ids.menu].attributes.preferences || {};
        const on = new Set((prefs.weekdays || [0, 1, 2, 3, 4, 5, 6]).map(Number));
        const d = Number(el.dataset.day);
        if (on.has(d)) on.delete(d);
        else on.add(d);
        this._saveDays([...on]);
        break;
      }
      case "days-preset":
        this._saveDays(el.dataset.days.split(",").map(Number));
        break;
      case "wishes-save": {
        // Er der ikke skrevet noget nyt, gemmes det, der står: et tryk på Gem må ikke slette ønsket.
        const text = (this._in.wishes ?? this._prefs().next_wishes ?? "").trim();
        delete this._in.wishes;
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._callKeep("set_wishes", { next_menu: text }, this.t.wishesSaved, { wishes: text });
        break;
      }
      case "cooked": {
        const dinner = (this._hass.states[ids.menu].attributes.dinners || []).find((x) => x.date === date) || {};
        this._call("menumate", "mark_cooked", { date, cooked: !dinner.cooked }, dinner.cooked ? this.t.cookedUndo : this.t.cookedSaved);
        break;
      }
      case "skip": {
        const dinner = (this._hass.states[ids.menu].attributes.dinners || []).find((x) => x.date === date) || {};
        this._call("menumate", "skip_dish", { date, skipped: !dinner.skipped }, dinner.skipped ? this.t.skipUndo : this.t.skipSaved);
        break;
      }
      case "edit":
        this._edit = name;
        delete this._in.edit;
        delete this._in.editcheck;
        delete this._in.editunit;
        this._focusEdit = true;
        this._render();
        break;
      case "check-date": {
        const box = this.shadowRoot.querySelector('input[data-input="editcheck"]');
        const day = el.dataset.clear ? "" : (box && box.value) || "";
        if (!day && !el.dataset.clear) break;
        delete this._in.editcheck;
        delete this._in.edit;
        delete this._in.editunit;
        this._edit = null;
        this._blur();
        this._call("menumate", "set_check_date", day ? { name, date: day } : { name }, this.t.checkSaved);
        break;
      }
      case "stock":
        this._call("menumate", "answer_stock_check", { answer: el.dataset.answer, names: [name] }, null);
        break;
      case "stock-all":
        this._call("menumate", "answer_stock_check", { answer: "yes" }, null);
        break;
      case "edit-cancel":
        this._edit = null;
        delete this._in.edit;
        delete this._in.editunit;
        this._blur();
        this._render();
        break;
      case "edit-save": {
        const box = this.shadowRoot.querySelector('input[data-input="edit"]');
        const pick = this.shadowRoot.querySelector('select[data-input="editunit"]');
        const raw = String((box && box.value) || this._in.edit || "");
        const unit = pick ? pick.value : "";
        delete this._in.edit;
        delete this._in.editunit;
        this._edit = null;
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        // "2 l" sætter mængden, "+0,25 l" og "-100 g" lægger til eller trækker fra.
        // "1.000 g" (og "1,000 g" på engelsk) er et kilo, ikke et gram.
        const whole = /^(?:g|gram|ml)\.?$/i.test((raw.match(/[a-zæøå]+\.?\s*$/i) || [unit])[0].trim());
        const typed = whole ? raw.replace(/\b([1-9]\d{0,2})[.,](\d{3})\b/, "$1$2") : raw;
        const m = typed.replace(",", ".").replace("−", "-").trim().match(/^([+-]?)\s*(\d+(?:\.\d+)?)\s*([a-zA-ZæøåÆØÅ.]*)$/);
        if (!m) {
          this._render();
          break;
        }
        const data = m[1]
          ? { name, change: Number(m[1] + m[2]) }
          : { name, amount: Number(m[2]) };
        if (m[3] || unit) data.unit = m[3] || unit;
        this._call("menumate", "update_pantry_item", data, null);
        break;
      }
      case "review":
        // AI'en kan være længe om det. Kortet følger med via sensoren og venter ikke her.
        this._say(this.t.started);
        this._menu("review_shopping_list", {}).then(() => {
          // Svaret står øverst på listen, og knappen nederst: vis det.
          this._render();
          const box = this.shadowRoot.querySelector(".review");
          if (box) box.scrollIntoView({ block: "center", behavior: "smooth" });
        }).catch((err) => {
          this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
          this._render();
        });
        this._render();
        break;
      case "sug-yes":
      case "sug-no":
        this._call("menumate", "answer_suggestion", { id: el.dataset.key, accept: act === "sug-yes" }, act === "sug-yes" ? this.t.reviewDone : null);
        break;
      case "undo-swap":
        this._call("menumate", "undo_swap", { item: name }, this.t.reviewDone);
        break;
      case "waste-toggle":
        this._wasteOpen = !this._wasteOpen;
        this._render();
        break;
      case "waste-add":
        this._call("menumate", "add_shopping_item", { item: name, store: el.dataset.store }, this.t.itemAdded);
        break;
      case "freeze":
        this._call("menumate", "update_pantry_item", { name, frozen: !!el.dataset.on }, null);
        break;
      case "cook-weekly":
        this._call("menumate", "set_cook", { date, person: name, every_week: true }, this.t.cookSaved);
        break;
      case "more-toggle":
        this._moreOpen = !this._moreOpen;
        this._render();
        break;
      case "theme-save": {
        const text = this._take("theme");
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._themeOwn = false;
        if (text) this._call("menumate", "set_theme", { theme: text }, this.t.themeSaved);
        else this._render();
        break;
      }
      case "fixed-toggle":
        this._call("menumate", "set_fixed_days", { enabled: !this._prefs().fixed_days_on }, null);
        break;
      case "fixed-save":
        this._saveFixed();
        break;
      case "weekly-add": {
        const text = this._take("weekly");
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        if (text) this._callKeep("set_weekly_dish", { name: text, times: 1 }, this.t.weeklySaved, { weekly: text });
        break;
      }
      case "weekly-remove":
        this._call("menumate", "set_weekly_dish", { name, times: 0 }, null);
        break;
      case "kitchen-add": {
        const text = this._take("kitchen");
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        if (text) this._callKeep("add_kitchen_item", { name: text }, this.t.kitchenSaved, { kitchen: text });
        break;
      }
      case "kitchen-remove":
        this._call("menumate", "remove_kitchen_item", { name }, null);
        break;
      case "rema-send":
        this._remaSend();
        break;
      case "store-toggle":
        this._call("menumate", "set_store_notice", { enabled: !(this._prefs().store_notice || {}).on }, null);
        break;
      case "store-fold":
        this._storeOpen = !this._storeOpen;
        this._render();
        break;
      case "store-phone-remove":
        this._call("menumate", "set_store_notice", { person: el.dataset.id, phone: this._storePhones(el.dataset.id).filter((v) => v !== name).join(",") }, this.t.saved);
        break;
      case "store-try":
        this._call("menumate", "test_store_notice", {}, this.t.storeTried);
        break;
      case "cooks-toggle":
        this._call("menumate", "set_cook_options", { enabled: !this._cooks().on }, null);
        break;
      case "fridge-open":
        this._fridgeOpen = !this._fridgeOpen;
        this._render();
        break;
      case "fridge-close":
        this._fridgeOpen = false;
        this._render();
        break;
      case "fridge-source":
        this._fridgeSource = el.dataset.key;
        this._render();
        break;
      case "fridge-go": {
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        const f = this._hass.states[ids.menu].attributes.fridge;
        const data = {
          items: (this._in.fridge || "").trim(),
          source: this._fridgeSource || (f && f.source) || "both",
          wishes: (this._in.fridgeWish || "").trim(),
        };
        // AI'en kan være længe om det. Kortet følger med via statusteksten og venter ikke her.
        this._say(this.t.started);
        this._menu("fridge_dish", data).catch((err) => {
          this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
          this._render();
        });
        this._render();
        break;
      }
      case "fridge-shop":
        this._call("menumate", "fridge_dish_to_list", {}, this.t.fridgeShopped);
        break;
      case "fridge-save":
        this._call("menumate", "fridge_dish_save", {}, this.t.recipeSaved);
        break;
      case "fridge-done":
      case "fridge-clear":
        this._in.fridge = ""; // tomt, ikke slettet: ellers fyldes feltet igen med det gamle
        delete this._in.fridgeWish;
        this._call("menumate", "fridge_dish_done", { cooked: act === "fridge-done" }, act === "fridge-done" ? this.t.fridgeCookedDone : null);
        break;
      case "make-staple":
        this._call("menumate", "add_staple", { name }, this.t.stapleAdded);
        break;
      case "staple-add": {
        const text = this._take("staple");
        if (text) this._callKeep("add_staple", { name: text }, this.t.stapleAdded, { staple: text });
        break;
      }
      case "staple-toggle":
        this._call("menumate", "staple_missing", { name, missing: !el.dataset.missing }, el.dataset.missing ? null : this.t.itemAdded);
        break;
      case "staple-remove":
        this._call("menumate", "remove_staple", { name }, null);
        break;
      case "pref-add": {
        const item = (this._in.prefItem || "").trim();
        const buy = (this._in.prefBuy || "").trim();
        if (!item || !buy) break;
        delete this._in.prefItem;
        delete this._in.prefBuy;
        this._callKeep("set_preferred_product", { item, preferred: buy }, this.t.preferredSaved, { prefItem: item, prefBuy: buy });
        break;
      }
      case "avoid-add": {
        const text = this._take("avoid");
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        if (text) this._callKeep("add_avoid_item", { name: text }, this.t.avoidAdded, { avoid: text });
        break;
      }
      case "eat-out":
        this._open.delete(date);
        this._call("menumate", "eat_out", { date }, this.t.eatOutSaved);
        break;
      case "eat-out-week":
        this._open.delete(date);
        this._call("menumate", "eat_out", { date, every_week: true }, this.t.eatOutWeekSaved.replace("{day}", this._fmtDate(date).weekday));
        break;
      case "eat-in":
        this._call("menumate", "eat_out", { date, eating_out: false }, null);
        break;
      case "learned-avoid":
        this._call("menumate", "add_avoid_item", { name }, this.t.avoidAdded);
        break;
      case "alt-use":
        this._call("menumate", "use_alternative", { date, dish: name }, this.t.altUsed);
        break;
      case "approve":
        this._call("menumate", "approve_menu", { approved: true }, this.t.approved);
        break;
      case "approve-undo":
        this._call("menumate", "approve_menu", { approved: false }, null);
        break;
      case "avoid-remove":
        this._call("menumate", "remove_avoid_item", { name }, null);
        break;
      case "chef-save": {
        const text = (this._in.chef ?? this._prefs().chef_name ?? "").trim();
        delete this._in.chef;
        if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
        this._call("menumate", "set_chef_name", { name: text }, this.t.chefSaved);
        break;
      }
      case "milk-use":
        this._call("menumate", "milk_choice", { date, item: name, use_usual: true }, this.t.milkSwapped);
        break;
      case "milk-keep":
        this._call("menumate", "milk_choice", { date, item: name, use_usual: false }, this.t.milkKept);
        break;
      case "pref-remove":
        this._call("menumate", "remove_preferred_product", { item: name }, null);
        break;
      case "shop-add": {
        const store = el.dataset.store;
        const text = this._take(`add:${store}`);
        this._anchor = { key: `add:${store}`, until: Date.now() + 8000 };
        if (text) this._addItem(text, store);
        break;
      }
      case "list":
        // Home Assistants eget vindue kan ikke vise en to-do-liste, så siden med lister åbnes.
        history.pushState(null, "", `/todo?entity_id=${encodeURIComponent(ids.todo)}`);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
        break;
    }
  }

  _leftoverKey(value) {
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    return /^[0-6]$/.test(value) ? keys[Number(value)] : value;
  }

  _saveDays(days) {
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    if (!days.length) return;
    this._call("menumate", "set_menu_days", { days: [...days].sort().map((d) => keys[d]) }, this.t.daysSaved);
  }

  _take(key) {
    const value = (this._in[key] || "").trim();
    delete this._in[key];
    return value;
  }

  _dishOn(date) {
    const ids = this._ids();
    const dinner = (this._hass.states[ids.menu].attributes.dinners || []).find((d) => d.date === date);
    return dinner && dinner.dish;
  }

  _rate(date, verdict, names) {
    const data = { dish: this._dishOn(date), verdict };
    if (names && names.length) data.disliked_by = names;
    this._call("menumate", "rate_dish", data, this.t.rated);
  }

  async _missing(date, item, have) {
    const t = this.t;
    if (this._busy) return;
    this._busy = true;
    this._render();
    try {
      const out = await this._menu("answer_missing_item", { date, item, have }, true);
      const x = (out && out.response) || {};
      this._say(have ? t.missOk : (x.guessed ? t.missGuessed : t.missAdded).replace("{text}", x.text || item));
    } catch (err) {
      this._say(`${t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _adjust(date) {
    const change = (this._wish[date] || "").trim();
    if (this.shadowRoot.activeElement) this.shadowRoot.activeElement.blur();
    if (!change) {
      this._say(this.t.adjustEmpty, true);
      this._render();
      return;
    }
    delete this._wish[date];
    this._call("menumate", "adjust_dish", { date, change }, this.t.adjustDone).then((ok) => {
      if (ok || this._wish[date]) return;
      this._wish[date] = change; // gik det galt, skal man ikke skrive det igen
      this._render();
    });
  }

  _swap(dates, wish) {
    if (!dates.length) return;
    const data = { dates };
    if (wish && wish.trim()) data.wishes = wish.trim();
    this._selecting = false;
    this._picked.clear();
    dates.forEach((d) => delete this._wish[d]);
    delete this._wish.__many;
    this._call("menumate", "replace_dish", data, this.t.swapped).then((ok) => {
      if (ok || !data.wishes || dates.length !== 1 || this._wish[dates[0]]) return;
      this._wish[dates[0]] = data.wishes; // gik det galt, skal man ikke skrive det igen
      this._render();
    });
  }
}

// --- kogetilstand: ét trin ad gangen i fuld skærm ------------------------------------------------
let cookScreen = null;
const COOK_STYLE = `
:host { position: fixed; inset: 0; z-index: 9999; display: none; }
:host([open]) { display: block; }
.c { box-sizing: border-box; height: 100%; display: flex; flex-direction: column; background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121); font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); padding: calc(14px + env(safe-area-inset-top)) 18px calc(14px + env(safe-area-inset-bottom)); }
button { font: inherit; font-weight: 650; min-height: 48px; padding: 10px 18px; border-radius: 999px; border: 1px solid var(--divider-color, #ddd); background: transparent; color: inherit; cursor: pointer; }
button.go { background: #1fae6a; border-color: #1fae6a; color: #fff; } button.tm { background: #ff8a1f; border-color: #ff8a1f; color: #1b1b1b; }
button:disabled { opacity: .4; }
header { display: flex; align-items: center; gap: 10px; } header div { flex: 1; min-width: 0; } header b { display: block; font-size: 1.05rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } header small { color: var(--secondary-text-color, #666); }
.x { width: 48px; padding: 0; font-size: 1.4rem; }
.bar { height: 6px; border-radius: 6px; margin: 12px 0; background: var(--divider-color, #ddd); overflow: hidden; } .bar i { display: block; height: 100%; background: #1fae6a; transition: width .2s; }
main { flex: 1; overflow: auto; display: flex; flex-direction: column; gap: 18px; }
.text { margin: auto 0; font-size: clamp(1.5rem, 5.4vw, 3.2rem); line-height: 1.35; font-weight: 500; overflow-wrap: anywhere; }
.row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.clk { display: flex; align-items: center; gap: 10px; padding: 6px 6px 6px 16px; border-radius: 16px; background: color-mix(in srgb, #ff8a1f 18%, transparent); } .clk span { flex: 1; min-width: 0; } .clk b { font-size: 1.6rem; font-variant-numeric: tabular-nums; } .clk.ring { animation: ring 1s infinite; }
@keyframes ring { 50% { background: #ff8a1f; } } @media (prefers-reduced-motion: reduce) { .clk.ring { animation: none; background: #ff8a1f; } }
input { font: inherit; font-size: 16px; width: 8.5em; min-height: 48px; box-sizing: border-box; padding: 8px 14px; border-radius: 999px; border: 1px solid var(--divider-color, #ddd); background: transparent; color: inherit; }
details ul { margin: 8px 0; padding-left: 20px; line-height: 1.6; } summary { cursor: pointer; min-height: 40px; font-weight: 650; }
footer { display: flex; gap: 10px; padding-top: 12px; } footer button { flex: 1; min-height: 60px; font-size: 1.1rem; }
.err { color: var(--error-color, #c62828); }
.hint { font-size: .8rem; color: var(--secondary-text-color, #666); }`;

class MenuMateCook extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._onKey = (ev) => {
      if (ev.key === "Escape") this.close();
      if (ev.target !== this || (this.shadowRoot.activeElement && this.shadowRoot.activeElement.tagName === "INPUT")) return;
      if (ev.key === "ArrowRight") this._go(1);
      if (ev.key === "ArrowLeft") this._go(-1);
    };
    this._onShow = () => document.visibilityState === "visible" && this.hasAttribute("open") && this._stayAwake();
    this._onBack = () => this.close();
  }

  open(card, date) {
    this._card = card;
    this._date = date;
    this._last = null;
    const d = this._dinner();
    if (!d) return;
    const done = new Set(card._steps[`${date}|${d.dish}`] || []);
    const first = d.steps.findIndex((_, i) => !done.has(i));
    this._i = first < 0 ? 0 : first; // fortsæt, hvor I slap
    this._error = "";
    this._ringing = new Map(); // ure, der er løbet ud, til man har set dem
    this._known = new Map();
    this._before = document.activeElement;
    this.setAttribute("open", "");
    this.setAttribute("role", "dialog");
    this.setAttribute("aria-modal", "true");
    this.setAttribute("aria-label", d.dish);
    try {
      // Lyd må kun spilles, når der er trykket først. Det er der lige nu.
      this._sound = this._sound || new (window.AudioContext || window.webkitAudioContext)();
      this._sound.resume();
    } catch (_e) {
      this._sound = null;
    }
    this._stayAwake();
    document.addEventListener("keydown", this._onKey);
    document.addEventListener("visibilitychange", this._onShow);
    window.addEventListener("popstate", this._onBack);
    clearInterval(this._clock);
    this._clock = setInterval(() => this._tick(), 500);
    this._draw();
    const next = this.shadowRoot.querySelector("[data-go='1']");
    if (next) next.focus();
  }

  close() {
    this.removeAttribute("open");
    clearInterval(this._clock);
    document.removeEventListener("keydown", this._onKey);
    document.removeEventListener("visibilitychange", this._onShow);
    window.removeEventListener("popstate", this._onBack);
    if (this._lock) this._lock.release().catch(() => {});
    this._lock = null;
    if (this._card) this._card._render();
    if (this._before && this._before.focus) this._before.focus();
  }

  async _stayAwake() {
    try {
      const lock = await navigator.wakeLock.request("screen");
      if (!this.hasAttribute("open")) return void lock.release().catch(() => {}); // lukket imens
      this._lock = lock;
      this._awake = true;
    } catch (_e) {
      this._awake = false;
    }
    if (this.hasAttribute("open")) this._draw();
  }

  _menu() {
    const card = this._card;
    const menu = card._hass && card._hass.states[card._ids().menu];
    return (menu && menu.attributes) || {};
  }

  /** Er Home Assistant eller MenuMate væk lige nu, fx midt i en genstart? */
  _away() {
    const card = this._card;
    const menu = card._hass && card._hass.states[card._ids().menu];
    return !menu || menu.state === "unavailable" || card._hass.connected === false;
  }

  /** Retten, der laves. Under en genstart huskes den, så opskriften bliver på skærmen. */
  _dinner() {
    const found = (this._menu().dinners || []).find((d) => d.date === this._date && (d.steps || []).length);
    if (found) this._last = found;
    else if (!this._away()) this._last = null;
    return this._last;
  }

  /** Urene på serveren og dem, der lige er løbet ud. */
  _timers() {
    const now = Date.now();
    for (const x of this._menu().timers || []) this._known.set(x.id, x);
    const away = this._away(); // så er listen tom, men urene går stadig
    const live = new Set((this._menu().timers || []).map((x) => x.id));
    for (const [id, x] of this._known) {
      if (Date.parse(x.ends) <= now) {
        if (!this._ringing.has(id) && now - Date.parse(x.ends) < 60000) this._ringing.set(id, x);
        this._known.delete(id);
      } else if (!away && !live.has(id) && Date.parse(x.ends) - now > 3000) this._known.delete(id); // stoppet et andet sted
    }
    return [...this._ringing.values(), ...[...this._known.values()].filter((x) => !this._ringing.has(x.id))];
  }

  _tick() {
    if (!this._dinner()) return this.close();
    const list = this._timers();
    const key = list.map((x) => `${x.id}${this._ringing.has(x.id)}`).join();
    if (key !== this._timerKey) this._draw();
    this.shadowRoot.querySelectorAll("[data-until]").forEach((el) => (el.textContent = untilText(el.dataset.until) || this._card.t.timerRing));
    if (this._ringing.size && Date.now() - (this._beeped || 0) > 1500) this._beep();
    return undefined;
  }

  _beep() {
    this._beeped = Date.now();
    if (navigator.vibrate) navigator.vibrate([300, 150, 300]);
    if (!this._sound) return;
    for (const at of [0, 0.25, 0.5]) {
      const tone = this._sound.createOscillator();
      const vol = this._sound.createGain();
      tone.frequency.value = 880;
      vol.gain.value = 0.25;
      tone.connect(vol).connect(this._sound.destination);
      tone.start(this._sound.currentTime + at);
      tone.stop(this._sound.currentTime + at + 0.15);
    }
  }

  _go(by) {
    const d = this._dinner();
    if (!d) return this.close();
    if (by > 0 && this._i < d.steps.length) {
      const key = `${d.date}|${d.dish}`;
      this._card._steps[key] = [...new Set([...(this._card._steps[key] || []), this._i])].sort((a, b) => a - b);
      this._card._saveSteps();
    }
    this._i = Math.max(0, Math.min(d.steps.length, this._i + by));
    return this._draw();
  }

  async _start(minutes) {
    const d = this._dinner();
    this._error = "";
    try {
      await this._card._menu("start_timer", { minutes, name: `${d.dish}: ${d.steps[Math.min(this._i, d.steps.length - 1)]}`.slice(0, 80) });
    } catch (err) {
      this._error = (err && err.message) || String(err);
    }
    this._draw();
  }

  async _stop(id) {
    if (this._ringing.delete(id)) return this._draw();
    this._known.delete(id);
    try {
      await this._card._menu("stop_timer", { id });
    } catch (err) {
      this._error = (err && err.message) || String(err);
    }
    return this._draw();
  }

  _draw() {
    const d = this._dinner();
    if (!d) return;
    const old = this.shadowRoot.activeElement;
    if (old && old.tagName === "INPUT" && old.value) return; // man er ved at skrive et antal minutter
    const focus = old && old.dataset.go;
    const t = this._card.t;
    const total = d.steps.length;
    const end = this._i >= total;
    const text = end ? "" : d.steps[this._i];
    const timers = this._timers();
    this._timerKey = timers.map((x) => `${x.id}${this._ringing.has(x.id)}`).join();
    const open = (this.shadowRoot.querySelector("details") || {}).open;
    const num = (m) => String(m).replace(".", this._card._lang() === "da" ? "," : ".");
    this.shadowRoot.innerHTML = `<style>${COOK_STYLE}</style><div class="c">
      <header><div><b>${esc(d.dish)}</b><small aria-live="polite">${esc(end ? t.cookDone : t.cookStep.replace("{n}", this._i + 1).replace("{total}", total))}</small></div><button class="x" data-close aria-label="${esc(t.fridgeClose)}">×</button></header>
      <div class="bar"><i style="width:${(this._i / total) * 100}%"></i></div>
      <main>
        ${timers.map((x) => `<div class="clk ${this._ringing.has(x.id) ? "ring" : ""}"><span>${esc(x.name)}</span><b data-until="${esc(x.ends)}">${esc(untilText(x.ends) || t.timerRing)}</b><button data-stop="${esc(x.id)}">Stop</button></div>`).join("")}
        ${this._error ? `<div class="err" role="alert">⚠️ ${esc(this._error)}</div>` : ""}
        <div class="text">${end ? `🎉 ${esc(t.cookDone)}` : esc(text)}</div>
        ${end ? (d.cooked ? "" : `<div class="row"><button class="go" data-cooked>${esc(t.cookMark)}</button></div>`) : `<div class="row">${stepTimers(text).map((m) => `<button class="tm" data-min="${m}">⏲️ ${esc(t.cookStart.replace("{n}", num(m)))}</button>`).join("")}<input type="number" inputmode="decimal" min="0.5" max="1440" step="0.5" placeholder="${esc(t.cookOwn)}" aria-label="${esc(t.cookOwn)}"></div>`}
        <details ${open ? "open" : ""}><summary>${esc(t.ingredients)}</summary><ul>${(d.ingredients || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>
        ${(d.core_temps || []).map((x) => `<div class="hint">🌡️ ${esc(x)}</div>`).join("")}
        <div class="hint">${esc(this._awake ? t.cookAwake : t.cookSleep)}</div>
      </main>
      <footer><button data-go="-1" ${this._i ? "" : "disabled"}>← ${esc(t.cookPrev)}</button><button class="go" data-go="1" ${end ? "disabled" : ""}>${esc(t.cookNext)} →</button></footer></div>`;
    const root = this.shadowRoot;
    root.querySelector("[data-close]").addEventListener("click", () => this.close());
    root.querySelectorAll("[data-go]").forEach((el) => el.addEventListener("click", () => this._go(Number(el.dataset.go))));
    root.querySelectorAll("[data-min]").forEach((el) => el.addEventListener("click", () => this._start(Number(el.dataset.min))));
    root.querySelectorAll("[data-stop]").forEach((el) => el.addEventListener("click", () => this._stop(el.dataset.stop)));
    const done = root.querySelector("[data-cooked]");
    if (done) done.addEventListener("click", () => {
      this._card._call("menumate", "mark_cooked", { date: d.date, cooked: true }, t.cookedSaved);
      this.close();
    });
    const own = root.querySelector("input");
    if (own) own.addEventListener("keydown", (ev) => {
      const m = Number(own.value);
      if (ev.key !== "Enter" || !(m >= 0.5)) return;
      own.value = "";
      this._start(m);
    });
    const again = focus && root.querySelector(`[data-go="${focus}"]:not([disabled])`);
    if (again) again.focus();
  }
}

// --- et kort for sig selv: følg kokken og samtalen med AI'en -----------------------------------
const LOG_STYLE = `
:host { --mm-g: #1fae6a; }
ha-card { padding: 16px; font-size: .92rem; }
h3 { margin: 0; font-size: 1.05rem; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
h4 { margin: 14px 0 6px; font-size: .8rem; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); }
p { margin: 8px 0; color: var(--secondary-text-color); }
button { font: inherit; font-size: .84rem; font-weight: 600; border: 1px solid var(--divider-color); background: transparent; color: var(--primary-text-color); border-radius: 999px; padding: 6px 12px; cursor: pointer; }
button.on { background: var(--mm-g); border-color: var(--mm-g); color: #fff; }
.now { margin: 10px 0; padding: 10px 12px; border-radius: 12px; background: color-mix(in srgb, var(--mm-g) 12%, transparent); }
.bar { height: 8px; border-radius: 8px; background: var(--divider-color); overflow: hidden; margin: 8px 0 4px; }
.bar i { display: block; height: 100%; background: var(--mm-g); transition: width 1s linear; }
.call { border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px 12px; margin: 10px 0; }
.call > div:first-child { display: flex; justify-content: space-between; gap: 8px; font-weight: 650; }
.call small { color: var(--secondary-text-color); font-weight: 400; }
details { margin-top: 8px; border-radius: 10px; padding: 8px 10px; }
details.q { background: color-mix(in srgb, #4a6fd0 12%, transparent); margin-right: 16px; }
details.a { background: color-mix(in srgb, var(--mm-g) 12%, transparent); margin-left: 16px; }
summary { cursor: pointer; font-weight: 600; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; max-height: 340px; overflow: auto; font-size: .78rem; margin: 8px 0; }
.err { color: var(--error-color, #c62828); margin-top: 8px; }
.wait { margin-top: 8px; font-style: italic; }
.events { max-height: 220px; overflow: auto; font-size: .82rem; }
.events div { padding: 3px 0; } .events small { color: var(--secondary-text-color); margin-right: 8px; }`;

class MenuMateLogCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._log = null;
    this._open = new Set();
  }

  setConfig(config) {
    this._config = config || {};
  }

  getCardSize() {
    return 6;
  }

  static getStubConfig() {
    return {};
  }

  set hass(hass) {
    this._hass = hass;
    const menu = this._menu();
    const key = menu ? `${menu.attributes.generating}|${menu.attributes.progress}` : "";
    if (key !== this._key || !this._log) {
      this._key = key;
      this._load();
    }
  }

  connectedCallback() {
    this._timer = setInterval(() => this._tick(), 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  get _da() {
    return ((this._hass && this._hass.language) || "da").startsWith("da");
  }

  get t() {
    return TEXT[this._da ? "da" : "en"];
  }

  _menu() {
    return Object.values((this._hass && this._hass.states) || {}).find((s) => s.entity_id.startsWith("sensor.") && s.attributes.preferences && s.attributes.dinners);
  }

  async _load(force) {
    if (this._loading || !this._hass) return;
    this._loading = true;
    try {
      const data = this._log && !force ? { rev: this._log.rev } : {};
      const out = await callMenu(this._hass, "get_ai_log", data, true);
      const got = (out && out.response) || {};
      if (!got.same) this._log = got;
      this._error = "";
      if (!got.same || !this._drawn) this._render();
    } catch (err) {
      this._error = (err && err.message) || String(err);
      this._log = this._log || { on: false, rev: -1, calls: [], events: [] };
      this._render();
    } finally {
      this._loading = false;
    }
  }

  _tick() {
    const menu = this._menu();
    if (!menu || !this._drawn) return;
    const busy = !!menu.attributes.generating;
    this._n = (this._n || 0) + 1;
    // Også kvitteringer og stavetjek spørger AI'en, uden at der laves en menu.
    const pending = !!this._log && (this._log.calls || []).some((c) => !c.answer && !c.error);
    if (this._log && this._log.on && this._n % (busy || pending ? 4 : 15) === 0) this._load();
    const view = menu.attributes.progress_view;
    const now = busy ? pctNow(view) : null;
    const set = (sel, text) => {
      const el = this.shadowRoot.querySelector(sel);
      if (el) el.textContent = text;
    };
    set("[data-now]", busy ? menu.attributes.progress || this.t.making : pending ? this.t.logWaiting : this.t.logIdle);
    set("[data-pct]", busy ? pctText(view, this.t, (s) => roundDur(s, this._da)) : "");
    const bar = this.shadowRoot.querySelector(".bar");
    if (bar) {
      bar.style.display = now ? "" : "none";
      bar.firstElementChild.style.width = now ? `${Math.max(2, now.p)}%` : "0";
    }
    this.shadowRoot.querySelectorAll("[data-since]").forEach((el) => {
      const s = Math.max(0, Math.round((Date.now() - Date.parse(el.dataset.since)) / 1000));
      el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    });
  }

  _time(iso) {
    return new Date(iso).toLocaleTimeString(this._da ? "da-DK" : "en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }

  _pretty(text) {
    try {
      return JSON.stringify(JSON.parse(String(text).replace(/^\s*```(?:json)?|```\s*$/g, "")), null, 2);
    } catch (err) {
      return text;
    }
  }

  _call(c) {
    const t = this.t;
    const part = (cls, title, text) => {
      const id = `${c.id}${cls}`;
      return `<details class="${cls}" data-id="${id}" ${this._open.has(id) ? "open" : ""}><summary>${esc(title)}</summary><pre>${esc(text)}</pre><button data-copy="${id}">${esc(t.logCopy)}</button></details>`;
    };
    const state = c.answer
      ? part("a", t.logAnswer, this._pretty(c.answer))
      : c.error
        ? `<div class="err">⚠️ ${esc(c.error)}</div>`
        : `<div class="wait">✍️ ${esc(t.logWaiting)} · <span data-since="${esc(c.at)}"></span></div>`;
    return `<div class="call"><div><span>${esc(t.logKinds[c.kind] || c.kind)}</span><small>${esc(this._time(c.at))}${c.seconds != null ? ` · ${esc(roundDur(c.seconds, this._da))}` : ""}</small></div>
        ${part("q", t.logPrompt, c.prompt)}${c.pictures ? `<small>${esc(c.pictures === 1 ? t.logPicture : t.logPictures.replace("{n}", c.pictures))}</small>` : ""}${state}</div>`;
  }

  _render() {
    const t = this.t;
    const log = this._log || {};
    const calls = [...(log.calls || [])].reverse();
    const events = [...(log.events || [])].reverse();
    const body = !log.on
      ? `<p>${esc(t.logOff)}</p>`
      : `${calls.length || events.length ? "" : `<p>${esc(t.logEmpty)}</p>`}
         ${calls.map((c) => this._call(c)).join("")}
         ${events.length ? `<h4>${esc(t.logEvents)}</h4><div class="events">${events.map((e) => `<div><small>${esc(this._time(e.at))}</small>${esc(e.text)}</div>`).join("")}</div>` : ""}`;
    this.shadowRoot.innerHTML = `<style>${LOG_STYLE}</style><ha-card>
        <h3><span>💬 ${esc(this._config.title || t.logTitle)}</span><button class="${log.on ? "" : "on"}" data-toggle>${esc(log.on ? t.cookOff : t.cookOn)}</button></h3>
        <div class="now"><b data-now></b><div class="bar"><i style="width:0"></i></div><small data-pct></small></div>
        ${this._error ? `<div class="err">⚠️ ${esc(this._error)}</div>` : ""}${body}</ha-card>`;
    this._drawn = true;
    const root = this.shadowRoot;
    root.querySelector("[data-toggle]").addEventListener("click", async () => {
      try {
        await callMenu(this._hass, "set_ai_log", { enabled: !log.on });
      } catch (err) {
        this._error = (err && err.message) || String(err);
        this._render();
        return;
      }
      this._loading = false; // et svar, der er på vej, er fra før der blev trykket
      this._load(true);
    });
    root.querySelectorAll("details").forEach((el) => el.addEventListener("toggle", () => (el.open ? this._open.add(el.dataset.id) : this._open.delete(el.dataset.id))));
    root.querySelectorAll("[data-copy]").forEach((el) =>
      el.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(el.parentElement.querySelector("pre").textContent);
          el.textContent = t.logCopied;
        } catch (err) {
          getSelection().selectAllChildren(el.parentElement.querySelector("pre"));
        }
      })
    );
    this._tick();
  }
}

const register = () => {
  for (const [name, card] of [["menumate-cook", MenuMateCook], ["menumate-log-card", MenuMateLogCard], ["menumate-card", MenuMateCard]]) if (!customElements.get(name)) customElements.define(name, card);
};
// Home Assistant skifter sin liste over elementer ud, mens siden starter. Et kort, der melder sig
// før det, er væk igen ("Konfigurationsfejl"), så vi venter, til siden er klar.
const ready = (left) => {
  if (!customElements.get("home-assistant") && left > 0) setTimeout(ready, 40, left - 1);
  else register();
};
ready(250);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "menumate-card")) {
  window.customCards.push({
    type: "menumate-card",
    name: "MenuMate",
    description: "Ugens menu med priser, tilbud, opskrifter og indkøb / This week's menu with prices, offers, recipes and shopping",
    preview: true,
    documentationURL: "https://github.com/Sipper2901/MenuMate",
  });
}
if (!window.customCards.some((c) => c.type === "menumate-log-card")) {
  window.customCards.push({
    type: "menumate-log-card",
    name: "MenuMate: Kokkens samtale / The chef's conversation",
    description: "Følg, hvor langt kokken er, og se det, der sendes til AI'en, og dens svar / Follow the chef and see what is sent to the AI and its answers",
    documentationURL: "https://github.com/Sipper2901/MenuMate",
  });
}
console.info(`%c MENUMATE %c ${CARD_VERSION} `, "color:#fff;background:#1fae6a;font-weight:700", "color:#1fae6a;background:#fff");
