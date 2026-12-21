/* MenuMate-kort til Home Assistant. Ingen afhængigheder, og ingen opsætning er nødvendig:
 *   type: custom:menumate-card
 * Valgfrit: entity (ugens menu-sensor), title, show_shopping (true), show_pantry (true), show_steps (true),
 * view ("menu", "shopping" eller "pantry": vis kun den ene fane, fx et rent lagerkort). */

const CARD_VERSION = "0.6.0";

const TEXT = {
  da: {
    title: "MenuMate",
    chili: "Chili",
    chiliSaved: "Gemt – gælder fra næste menu",
    chiliLevels: { none: "Ingen", mild: "Mild", medium: "Mellem", hot: "Stærk", very_hot: "Meget stærk" },
    tabMenu: "Menu",
    tabShop: "Indkøb",
    tabPantry: "Lager",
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
    confirmNew: "Tryk igen for at erstatte menuen",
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
    who: "Hvem kunne ikke lide den? (ingen valgt = alle)",
    save: "Gem",
    eating: "Hvem spiser med?",
    eatingHint: "Kommer der gæster, eller er I færre end normalt? Mængderne og indkøbslisten regnes om for den dag.",
    extraAdults: "Ekstra voksne",
    extraChildren: "Ekstra børn",
    notEating: "Spiser ikke med",
    guests: "gæster",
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
    swapMany: "Vælg flere",
    cancel: "Annullér",
    swapSelected: "Skift valgte",
    shopping: "Indkøb",
    pantry: "Lager",
    pantryHint: "Alt, du skriver her, bruges først, når menuen laves.",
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
    noPrice: "uden pris",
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
    rated: "Tak, det er noteret",
    started: "Kokken er gået i gang",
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
    confirmNew: "Tap again to replace the menu",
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
    who: "Who did not like it? (none selected = everyone)",
    save: "Save",
    eating: "Who is eating?",
    eatingHint: "Guests coming, or fewer people than usual? The amounts and shopping list are recalculated for that day.",
    extraAdults: "Extra adults",
    extraChildren: "Extra children",
    notEating: "Not eating",
    guests: "guests",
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
    swapMany: "Pick several",
    cancel: "Cancel",
    swapSelected: "Swap selected",
    shopping: "Shopping",
    pantry: "Pantry",
    pantryHint: "Everything you write here is used first when the menu is made.",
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
    noPrice: "without a price",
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
    rated: "Thanks, noted",
    started: "The chef has started",
  },
};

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
ha-card { overflow: hidden; color: var(--primary-text-color); --mm-green: #1fae6a; --mm-green-dark: #0f6e52; --mm-orange: #ff8a1f;
  --mm-soft: color-mix(in srgb, var(--primary-text-color) 6%, transparent); --mm-line: color-mix(in srgb, var(--primary-text-color) 12%, transparent);
  --mm-green-text: color-mix(in srgb, var(--mm-green) 62%, var(--primary-text-color)); --mm-orange-text: color-mix(in srgb, var(--mm-orange) 58%, var(--primary-text-color)); --mm-blue-text: color-mix(in srgb, #3b82f6 55%, var(--primary-text-color)); }
* { box-sizing: border-box; }
button { font: inherit; color: inherit; cursor: pointer; border: 0; background: none; }
.hero { background: linear-gradient(135deg, #1fae6a 0%, #0f8f6a 60%, #0c6e53 100%); color: #fff; padding: 16px 16px 14px; position: relative; }
.hero::after { content: ""; position: absolute; right: -30px; top: -40px; width: 160px; height: 160px; border-radius: 50%; background: rgba(255,255,255,.08); }
.top { display: flex; align-items: center; gap: 12px; position: relative; z-index: 1; }
.top .name { flex: 1; min-width: 0; }
.top h2 { margin: 0; font-size: 1.25rem; font-weight: 700; letter-spacing: .2px; }
.top .sub { opacity: .88; font-size: .85rem; margin-top: 2px; }
.make { background: #fff; color: var(--mm-green-dark); font-weight: 700; padding: 9px 14px; border-radius: 999px; display: inline-flex; gap: 6px; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,.18); white-space: nowrap; }
.make.arm { background: var(--mm-orange); color: #fff; }
.make[disabled] { opacity: .65; cursor: default; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 14px; position: relative; z-index: 1; }
.stat { background: rgba(255,255,255,.15); border-radius: 12px; padding: 8px 10px; backdrop-filter: blur(2px); }
.stat b { display: block; font-size: 1.15rem; line-height: 1.2; }
.stat span { font-size: .72rem; opacity: .9; text-transform: uppercase; letter-spacing: .5px; }
.progress { height: 4px; background: rgba(255,255,255,.3); border-radius: 4px; overflow: hidden; margin-top: 12px; position: relative; z-index: 1; }
.progress i { display: block; height: 100%; width: 40%; background: #fff; border-radius: 4px; animation: slide 1.4s ease-in-out infinite; }
@keyframes slide { 0% { margin-left: -40%; } 100% { margin-left: 100%; } }
.progress-text { font-size: .8rem; margin-top: 6px; opacity: .95; position: relative; z-index: 1; }
.body { padding: 12px 12px 14px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 12px; }
.chip { font-size: .74rem; padding: 3px 9px; border-radius: 999px; background: var(--mm-soft); color: var(--secondary-text-color); border: 1px solid var(--mm-line); }
.chip.green { background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); border-color: color-mix(in srgb, var(--mm-green) 35%, transparent); }
.chip.orange { background: color-mix(in srgb, var(--mm-orange) 16%, transparent); color: var(--mm-orange-text); border-color: color-mix(in srgb, var(--mm-orange) 40%, transparent); }
.chili { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin: 0 2px 10px; font-size: .8rem; color: var(--secondary-text-color); }
.chili button { padding: 4px 10px; border-radius: 999px; border: 1px solid var(--mm-line); font-size: .8rem; color: var(--primary-text-color); }
.chili button.on { background: var(--mm-orange); border-color: var(--mm-orange); color: #fff; font-weight: 650; }
.tabs { display: flex; gap: 6px; margin-bottom: 12px; padding: 4px; border-radius: 14px; background: var(--mm-soft); }
.tabs button { flex: 1; padding: 8px 6px; border-radius: 10px; font-weight: 650; font-size: .88rem; color: var(--secondary-text-color); display: inline-flex; gap: 6px; justify-content: center; align-items: center; }
.tabs button.on { background: var(--card-background-color, #fff); color: var(--primary-text-color); box-shadow: 0 1px 3px rgba(0,0,0,.12); }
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
.today .date { background: linear-gradient(160deg, #2fbf71, #0f8f6a); color: #fff; }
.date b { font-size: .78rem; text-transform: uppercase; letter-spacing: .6px; }
.date span { font-size: 1.1rem; font-weight: 700; }
.main { flex: 1; min-width: 0; }
.dish { font-weight: 650; font-size: 1rem; line-height: 1.25; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 5px; align-items: center; font-size: .78rem; color: var(--secondary-text-color); }
.pill { display: inline-flex; gap: 3px; align-items: center; padding: 2px 8px; border-radius: 999px; background: var(--mm-soft); }
.pill.price { background: color-mix(in srgb, var(--mm-orange) 16%, transparent); color: var(--mm-orange-text); font-weight: 650; }
.pill.deal { background: color-mix(in srgb, var(--mm-green) 14%, transparent); color: var(--mm-green-text); font-weight: 650; }
.pill.today { background: var(--mm-green); color: #fff; font-weight: 650; }
.pill.verdict { background: color-mix(in srgb, #3b82f6 14%, transparent); color: var(--mm-blue-text); }
.check { width: 24px; height: 24px; border-radius: 50%; border: 2px solid var(--mm-line); flex: 0 0 auto; display: grid; place-items: center; color: #fff; }
.picked .check { background: var(--mm-orange); border-color: var(--mm-orange); }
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
.acts { display: flex; flex-wrap: wrap; gap: 6px; }
.btn { display: inline-flex; gap: 5px; align-items: center; padding: 7px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--mm-soft); font-size: .84rem; font-weight: 600; }
.btn:hover { border-color: var(--mm-green); }
.btn.on { background: var(--mm-green); border-color: var(--mm-green); color: #fff; }
.btn.warn.on { background: #e53935; border-color: #e53935; }
.btn.primary { background: var(--mm-green); color: #fff; border-color: var(--mm-green); }
.btn.orange { background: var(--mm-orange); color: #fff; border-color: var(--mm-orange); }
.btn[disabled] { opacity: .55; cursor: default; }
.swap { display: flex; gap: 6px; margin-top: 12px; }
.swap input, .bar input { flex: 1; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.who { margin-top: 8px; font-size: .82rem; color: var(--secondary-text-color); }
.bar { position: sticky; bottom: 8px; display: flex; gap: 6px; padding: 8px; margin-top: 4px; border-radius: 18px; background: var(--card-background-color, #fff); border: 1px solid var(--mm-orange); box-shadow: 0 6px 18px rgba(0,0,0,.18); }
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
.li.done .box { background: var(--mm-green); border-color: var(--mm-green); color: #fff; }
.li.done .txt { text-decoration: line-through; opacity: .55; }
.li .txt { flex: 1 1 auto; min-width: 0; }
.li .txt small { display: block; color: var(--secondary-text-color); font-size: .72rem; }
.li .price { font-size: .78rem; color: var(--mm-orange-text); white-space: nowrap; }
.li .price.deal { color: var(--mm-green-text); font-weight: 650; }
.pantry { margin-top: 10px; border: 1px solid var(--mm-line); border-radius: 16px; padding: 12px; }
.pantry h3 { margin: 0 0 4px; font-size: .95rem; display: flex; justify-content: space-between; align-items: baseline; }
.pantry p { margin: 0 0 8px; font-size: .78rem; color: var(--secondary-text-color); }
.pantry .add { display: flex; gap: 6px; margin-bottom: 8px; }
.pantry .add input { flex: 1; min-width: 0; padding: 8px 12px; border-radius: 999px; border: 1px solid var(--mm-line); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; font-size: .86rem; }
.pantry .items { display: flex; flex-wrap: wrap; gap: 6px; }
.pantry .it { display: inline-flex; align-items: center; gap: 6px; padding: 4px 4px 4px 10px; border-radius: 999px; background: var(--mm-soft); border: 1px solid var(--mm-line); font-size: .84rem; }
.pantry .it small { color: var(--secondary-text-color); }
.pantry .it button { width: 24px; height: 24px; border-radius: 50%; border: 0; background: transparent; color: var(--secondary-text-color); font-size: 1.05rem; line-height: 1; cursor: pointer; }
.pantry .it button:hover { background: var(--mm-line); }
.pantry .stale { margin-top: 10px; padding: 8px 10px; border-radius: 12px; background: var(--mm-soft); font-size: .82rem; display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 8px; font-size: .8rem; color: var(--secondary-text-color); }
.legend span::before { content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin-right: 5px; }
.toast { position: sticky; bottom: 8px; margin: 8px auto 0; width: fit-content; max-width: 100%; padding: 8px 14px; border-radius: 999px; background: #263238; color: #fff; font-size: .84rem; box-shadow: 0 4px 14px rgba(0,0,0,.3); }
.toast.bad { background: #c62828; }
.spin { width: 14px; height: 14px; border-radius: 50%; border: 2px solid currentColor; border-right-color: transparent; animation: turn .8s linear infinite; display: inline-block; }
@keyframes turn { to { transform: rotate(360deg); } }
.icon { --mdc-icon-size: 18px; width: 18px; height: 18px; display: inline-block; }
`;

class MenuMateCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._open = new Set();
    this._tab = "menu";
    this._selecting = false;
    this._picked = new Set();
    this._whoFor = null;
    this._whoPicked = new Set();
    this._eatFor = null; // dagen, hvor man er ved at ændre, hvem der spiser med
    this._eat = { adults: 0, children: 0, absent: new Set() };
    this._arm = false;
    this._busy = false;
    this._toast = null;
    this._seen = null;
    this._pendingRender = false;
    this._wish = {};
    this.shadowRoot.addEventListener("focusout", () => {
      if (this._pendingRender) setTimeout(() => this._render(), 0);
    });
  }

  setConfig(config) {
    this._config = { show_shopping: true, show_pantry: true, show_steps: true, ...(config || {}) };
    this._seen = null;
    if (this._hass) this._render();
  }

  static getStubConfig() {
    return {};
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  set hass(hass) {
    this._hass = hass;
    const ids = this._ids();
    const states = [ids.menu, ids.price, ids.todo, ids.pantry].map((id) => (id && hass.states[id]) || null);
    // Home Assistant laver et nyt objekt, når en tilstand ændrer sig. Det er nok at sammenligne
    // objekterne, i stedet for at lave JSON af alle attributter ved hver eneste opdatering.
    const lang = this._lang();
    const prev = this._seen;
    const same = prev && prev.lang === lang && prev.states.every((s, i) => s === states[i]);
    if (!same) {
      this._seen = { states, lang };
      this._render();
    }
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
    for (const el of this.shadowRoot.querySelectorAll("[data-elapsed]")) {
      el.textContent = this._dur(this._elapsed(el.dataset.elapsed));
    }
  }

  _timer(on) {
    if (on && !this._tickTimer) {
      this._tickTimer = setInterval(() => this._tick(), 1000);
    } else if (!on && this._tickTimer) {
      clearInterval(this._tickTimer);
      this._tickTimer = null;
    }
  }

  disconnectedCallback() {
    this._timer(false);
  }

  get t() {
    return TEXT[this._lang()];
  }

  _ids() {
    const h = this._hass;
    if (!h) return {};
    if (this._found && h.states[this._found.menu]) return this._found;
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
      todo: sibling("todo", "shopping", () => false),
      generate: pick("button", "generate", null),
    };
    if (Object.keys(h.states).includes(menu)) this._found = found;
    return found;
  }

  _fmtPrice(value) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return "–";
    return `${Math.round(Number(value)).toLocaleString(this._lang() === "da" ? "da-DK" : "en-GB")} kr.`;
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

  _todayIso() {
    const n = new Date();
    const p = (v) => String(v).padStart(2, "0");
    return `${n.getFullYear()}-${p(n.getMonth() + 1)}-${p(n.getDate())}`;
  }

  _icon(name) {
    return `<ha-icon class="icon" icon="mdi:${name}"></ha-icon>`;
  }

  async _call(domain, service, data, okText) {
    this._busy = true;
    this._render();
    try {
      await this._hass.callService(domain, service, data);
      if (okText) this._say(okText);
    } catch (err) {
      this._say(`${this.t.failed}: ${(err && err.message) || err}`, true);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _say(text, bad = false) {
    this._toast = { text, bad };
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast = null;
      this._render();
    }, 4000);
  }

  _render() {
    if (!this._hass || !this._config) return;
    const active = this.shadowRoot.activeElement;
    if (active && active.tagName === "INPUT") {
      this._pendingRender = true;
      return;
    }
    this._pendingRender = false;
    const t = this.t;
    const ids = this._ids();
    const menu = ids.menu && this._hass.states[ids.menu];
    if (!menu) {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div class="body"><div class="error">${esc(t.missing)}</div></div></ha-card>`;
      return;
    }
    const a = menu.attributes;
    const dinners = a.dinners || [];
    const price = ids.price && this._hass.states[ids.price];
    const todo = ids.todo && this._hass.states[ids.todo];
    const generating = !!a.generating;
    const dealCount = dinners.reduce((sum, d) => sum + (d.on_offer || []).length, 0);
    const total = price ? Number(price.state) : null;
    const first = dinners[0];
    const clock = a.started_at
      ? ` <span data-elapsed="${esc(a.started_at)}">${esc(this._dur(this._elapsed(a.started_at)))}</span>`
      : "";
    const took = a.duration_seconds != null ? ` · ${t.took} ${this._dur(a.duration_seconds)}` : "";
    const sub = generating
      ? `${esc(t.making)}…${clock}`
      : first
        ? esc(`${t.week} ${this._weekNumber(first.date)} · ${dinners.length} ${t.dinners.toLowerCase()}${took}`)
        : esc(t.empty.split(".")[0]);
    this._timer(generating && !!a.started_at);
    const prefs = a.preferences || {};

    const chips = [];
    const people = a.household || [];
    const adults = people.filter((p) => p.adult).length;
    const kids = people.length - adults;
    if (people.length) {
      const parts = [];
      if (adults) parts.push(`${adults} ${adults === 1 ? t.adult : t.adults}`);
      if (kids) parts.push(`${kids} ${kids === 1 ? t.child : t.children}`);
      chips.push(`<span class="chip">${esc(parts.join(" · "))}</span>`);
    }
    for (const diet of prefs.diets || []) chips.push(`<span class="chip green">${esc(t.diet[diet] || diet)}</span>`);
    if (prefs.saving) chips.push(`<span class="chip orange">${esc(t.saving)}${prefs.pool_factor > 2 ? " ×" + prefs.pool_factor : ""}</span>`);
    if (prefs.max_stores > 0) {
      const label = prefs.max_stores === 1 ? t.oneStore : t.maxStores.replace("{n}", prefs.max_stores);
      chips.push(`<span class="chip">${esc(label)}</span>`);
    }
    for (const store of prefs.favorite_stores || []) chips.push(`<span class="chip green">${esc(t.favorite)}: ${esc(store)}</span>`);

    const notes = (a.notes || []).map((n) => `<div class="note">${esc(n)}</div>`).join("");
    const error = a.last_error ? `<div class="error">${esc(a.last_error)}</div>` : "";
    const today = this._todayIso();

    const days = dinners.map((d) => this._day(d, today)).join("");
    const empty = dinners.length || generating ? "" : `<div class="empty">${esc(t.empty)}</div>`;
    const tools = dinners.length
      ? `<div class="tools"><span>${esc(t.dinners)}</span>
           <button class="link" data-act="select">${esc(this._selecting ? t.cancel : t.swapMany)}</button></div>`
      : "";
    const bar = this._selecting
      ? `<div class="bar"><input data-wish="__many" placeholder="${esc(t.wishPlaceholder)}" value="${esc(this._wish.__many || "")}">
           <button class="btn orange" data-act="swap-selected" ${this._picked.size && !this._busy ? "" : "disabled"}>${esc(t.swapSelected)} (${this._picked.size})</button></div>`
      : "";

    const makeLabel = generating ? t.making : dinners.length ? (this._arm ? t.confirmNew : t.newMenu) : t.makeMenu;
    const makeIcon = generating ? `<span class="spin"></span>` : this._icon("auto-fix");
    const progress = generating
      ? `<div class="progress"><i></i></div><div class="progress-text">${esc(a.progress || t.making)}…${clock}</div>`
      : "";

    const pantryState = ids.pantry && this._hass.states[ids.pantry];
    const pantryCount = pantryState ? (pantryState.attributes.items || []).length : 0;
    const shopOn = this._config.show_shopping !== false;
    const pantryOn = this._config.show_pantry !== false && !!pantryState;
    const fixed = ["menu", "shopping", "pantry"].includes(this._config.view) ? this._config.view : null;
    let tab = fixed || this._tab;
    if ((tab === "shopping" && !shopOn) || (tab === "pantry" && !pantryOn)) tab = "menu";
    const openItems = todo ? Number(todo.state) : NaN;
    const tabBtn = (key, icon, label, count) =>
      `<button class="${tab === key ? "on" : ""}" data-act="tab" data-tab="${key}">${this._icon(icon)}${esc(label)}${
        count !== null && !Number.isNaN(count) ? `<span class="count">${count}</span>` : ""}</button>`;
    const tabs = fixed || (!shopOn && !pantryOn)
      ? ""
      : `<div class="tabs">${tabBtn("menu", "silverware-fork-knife", t.tabMenu, dinners.length)}${
          shopOn ? tabBtn("shopping", "cart-outline", t.tabShop, openItems) : ""}${
          pantryOn ? tabBtn("pantry", "fridge-outline", t.tabPantry, pantryCount) : ""}</div>`;
    const shop = tab === "shopping" && (dinners.length || total) ? this._shop(price, todo) : "";
    const pantry = tab === "pantry" ? this._pantry(pantryState) : "";
    const levels = ["none", "mild", "medium", "hot"].concat(prefs.spice === "very_hot" ? ["very_hot"] : []);
    const chili = `<div class="chili">🌶️ ${esc(t.chili)}:${levels
      .map((l) => `<button class="${(prefs.spice || "none") === l ? "on" : ""}" data-act="chili" data-level="${l}" ${this._busy ? "disabled" : ""}>${esc(t.chiliLevels[l])}</button>`)
      .join("")}</div>`;
    const menuPart = tab === "menu" ? `${chips.length ? `<div class="chips">${chips.join("")}</div>` : ""}${chili}${error}${notes}${empty}${tools}${days}${bar}` : "";
    const toast = this._toast ? `<div class="toast ${this._toast.bad ? "bad" : ""}">${esc(this._toast.text)}</div>` : "";

    this.shadowRoot.innerHTML = `<style>${STYLE}</style>
      <ha-card>
        <div class="hero">
          <div class="top">
            ${LOGO}
            <div class="name"><h2>${esc(this._config.title || t.title)}</h2><div class="sub">${sub}</div></div>
            <button class="make ${this._arm ? "arm" : ""}" data-act="make" ${generating ? "disabled" : ""}>${makeIcon}${esc(makeLabel)}</button>
          </div>
          <div class="stats">
            <div class="stat"><b>${dinners.length}</b><span>${esc(t.dinners)}</span></div>
            <div class="stat"><b>${esc(this._fmtPrice(total))}</b><span>${esc(t.price)}</span></div>
            <div class="stat"><b>${dealCount}</b><span>${esc(t.deals)}</span></div>
            <div class="stat ${pantryOn ? "click" : ""}" ${pantryOn ? 'data-act="tab" data-tab="pantry"' : ""}><b>${pantryCount}</b><span>${esc(t.tabPantry)}</span></div>
          </div>
          ${progress}
        </div>
        <div class="body">
          ${tabs}${menuPart}${shop}${pantry}${toast}
        </div>
      </ha-card>`;
    this._bind();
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
      d.leftovers_from
        ? `<span class="pill deal">${this._icon("food-variant")}${esc(t.leftovers)}</span>`
        : `<span class="pill">${this._icon("clock-outline")}${d.minutes} ${esc(t.minutes)}</span>`,
      d.leftovers_for ? `<span class="pill">${this._icon("food-variant")}×2</span>` : "",
      d.estimated_cost !== null && d.estimated_cost !== undefined
        ? `<span class="pill price">${esc(t.cost)} ${esc(this._fmtPrice(d.estimated_cost))}</span>`
        : "",
      d.extra_adults || d.extra_children
        ? `<span class="pill">${this._icon("account-plus-outline")}+${(d.extra_adults || 0) + (d.extra_children || 0)} ${esc(t.guests)}</span>`
        : "",
      (d.absent || []).length
        ? `<span class="pill">${this._icon("account-minus-outline")}${esc(t.without)} ${esc(d.absent.join(", "))}</span>`
        : "",
      deals.length ? `<span class="pill deal">${this._icon("tag-outline")}${deals.length} ${esc(t.onOffer.toLowerCase())}</span>` : "",
      d.verdict ? `<span class="pill verdict">${esc(t[d.verdict] || d.verdict)}</span>` : "",
    ].join("");
    const lead = this._selecting
      ? `<span class="check">${picked ? this._icon("check") : ""}</span>`
      : `<span class="chev">${this._icon("chevron-down")}</span>`;
    const row = `<button class="row" data-act="${this._selecting ? "pick" : "toggle"}" data-date="${esc(d.date)}">
        <span class="date"><b>${esc(date.weekday)}</b><span>${date.day}</span></span>
        <span class="main"><span class="dish">${esc(d.dish)}</span><span class="meta">${meta}</span></span>${lead}</button>`;
    const detail = isOpen && !this._selecting ? this._detail(d) : "";
    return `<div class="day ${isToday ? "today" : ""} ${picked ? "picked" : ""} ${isOpen && !this._selecting ? "open" : ""}">${row}${detail}</div>`;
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
    const steps = this._config.show_steps !== false && (d.steps || []).length
      ? `${temps}<h4>${esc(t.steps)}</h4><ol class="steps">${d.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`
      : "";
    const verdictBtn = (key, icon, cls = "") =>
      `<button class="btn ${cls} ${d.verdict === key ? "on" : ""}" data-act="rate" data-date="${esc(d.date)}" data-verdict="${key}">${this._icon(icon)}${esc(t[key])}</button>`;
    let who = "";
    if (this._whoFor === d.date) {
      const names = (this._hass.states[this._ids().menu].attributes.household || []).map((p) => p.name);
      who = `<div class="who">${esc(t.who)}<div class="acts" style="margin-top:6px">
        ${names.map((n) => `<button class="btn ${this._whoPicked.has(n) ? "on warn" : ""}" data-act="who" data-name="${esc(n)}">${esc(n)}</button>`).join("")}
        <button class="btn primary" data-act="dislike-save" data-date="${esc(d.date)}">${esc(t.save)}</button></div></div>`;
    }
    const all = this._hass.states[this._ids().menu].attributes.dinners || [];
    const next = all.find((x) => x.date === this._addDay(d.date));
    let leftovers = "";
    if (d.leftovers_from) {
      const from = this._fmtDate(d.leftovers_from);
      leftovers = `<p><b>${esc(t.leftoversFrom)} ${esc(from.weekday)} ${from.day}.</b></p>
        <div class="acts"><button class="btn" data-act="leftovers-off" data-date="${esc(d.leftovers_from)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(t.noLeftovers)}</button></div>`;
    } else if (next && !(next.leftovers_for)) {
      leftovers = `<div class="acts"><button class="btn ${d.leftovers_for ? "on" : ""}" data-act="${d.leftovers_for ? "leftovers-off" : "leftovers-on"}" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("food-variant")}${esc(t.cookDouble)}</button></div>`;
    }
    if (d.leftovers_from) {
      return `<div class="detail">${leftovers}${this._eatPanel(d)}
        <h4>${esc(t.rate)}</h4>
        <div class="acts">${verdictBtn("hit", "thumb-up-outline")}${verdictBtn("fine", "emoticon-neutral-outline")}${verdictBtn("dislike", "thumb-down-outline", "warn")}</div>${who}
      </div>`;
    }
    return `<div class="detail">
        ${d.description ? `<p>${esc(d.description)}</p>` : ""}
        ${this._eatPanel(d)}${leftovers}
        ${this._nutrition(d)}
        <h4>${esc(t.ingredients)}</h4>${(d.on_offer || []).length ? `<div class="dealkey">${esc(t.legendDeal)}</div>` : ""}<ul class="ing">${ingredients}</ul>${steps}
        <h4>${esc(t.rate)}</h4>
        <div class="acts">${verdictBtn("hit", "thumb-up-outline")}${verdictBtn("fine", "emoticon-neutral-outline")}${verdictBtn("dislike", "thumb-down-outline", "warn")}</div>${who}
        <div class="swap"><input data-wish="${esc(d.date)}" placeholder="${esc(t.wishPlaceholder)}" value="${esc(this._wish[d.date] || "")}">
          <button class="btn orange" data-act="swap" data-date="${esc(d.date)}" ${this._busy ? "disabled" : ""}>${this._icon("swap-horizontal")}${esc(t.swapOne)}</button></div>
      </div>`;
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
      <div class="nutri-sub">${esc(t.perPortion)}: ${num(p.kcal)} ${esc(t.kcal)} · ${num(p.protein)} g ${esc(t.protein.toLowerCase())} · ${num(p.fat)} g ${esc(t.fat.toLowerCase())} · ${num(p.carbs)} g ${esc(t.carbs.toLowerCase())}${n.portion_g ? ` (ca. ${n.portion_g} g)` : ""} · ${esc(t.nutritionNote)}</div>`;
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

  _pantry(state) {
    const t = this.t;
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
            if (i.use_first) info.push(t.useFirst);
            const cls = i.expires && i.expires <= soon ? "soon" : "";
            return `<div class="prow"><span class="pn">${esc(i.text || i.name)}${info.length ? `<small class="${cls}">${esc(info.join(" · "))}</small>` : ""}</span>
              <button data-act="pantry-remove" data-name="${esc(i.name)}" title="${esc(t.pantryRemove)}" aria-label="${esc(t.pantryRemove)}">×</button></div>`;
          })
          .join("")}</div>`
      : `<span class="sub">${esc(t.pantryEmpty)}</span>`;
    const stale = state.attributes.list_stale
      ? `<div class="stale"><span>${esc(t.pantryStale)}</span><button class="btn orange" data-act="recalc" ${this._busy ? "disabled" : ""}>${esc(t.recalc)}</button></div>`
      : "";
    return `<div class="pantry">
        <h3><span>${esc(t.pantry)} · ${items.length}</span></h3>
        <p>${esc(t.pantryHint)}</p>
        <div class="add"><input data-pantry placeholder="${esc(t.pantryPlaceholder)}" value="${esc(this._pantryText || "")}">
          <button class="btn primary" data-act="pantry-add" ${this._busy ? "disabled" : ""}>${esc(t.pantryAdd)}</button></div>
        ${rows}${stale}
      </div>`;
  }

  _pantryAdd() {
    const text = (this._pantryText || "").trim();
    if (!text) return;
    this._pantryText = "";
    this._call("menumate", "add_pantry_item", { name: text }, this.t.pantryAdded);
  }

  _shop(price, todo) {
    const t = this.t;
    const byStore = (price && price.attributes.by_store) || {};
    const entries = Object.entries(byStore).filter(([, v]) => v > 0);
    const sum = entries.reduce((s, [, v]) => s + v, 0) || 1;
    const bar = entries.map(([, v], i) => `<i style="width:${(v / sum) * 100}%;background:${STORE_COLORS[i % STORE_COLORS.length]}"></i>`).join("");
    const legend = entries
      .map(([name, v], i) => `<span style="--c:${STORE_COLORS[i % STORE_COLORS.length]}">${esc(name)} ${esc(this._fmtPrice(v))}</span>`)
      .join("");
    const missing = price && price.attributes.items_without_price;
    const lists = ((price && price.attributes.lists) || [])
      .map((list, i) => this._storeList(list, STORE_COLORS[i % STORE_COLORS.length]))
      .join("");
    const open = todo ? Number(todo.state) : null;
    return `<div class="shop">
        <h3><span>${esc(t.shopping)}${open !== null && !Number.isNaN(open) ? ` · ${open}` : ""}</span><b>${esc(this._fmtPrice(price ? price.state : null))}</b></h3>
        ${entries.length ? `<div class="split">${bar}</div><div class="legend">${legend}</div>` : ""}
        ${missing ? `<div class="legend"><span style="--c:#9e9e9e">${missing} ${esc(t.noPrice)}</span></div>` : ""}
        ${lists}
        ${todo ? `<div class="acts" style="margin-top:10px"><button class="btn" data-act="list">${this._icon("cart-outline")}${esc(t.openList)}</button></div>` : ""}
      </div>`;
  }

  _storeList(list, color) {
    const t = this.t;
    const left = list.items.filter((i) => !i.done).length;
    const rows = list.items
      .map((item, n) => {
        const cost = item.price != null ? `<span class="price ${item.offer ? "deal" : ""}">${esc(this._fmtPrice(item.price))}</span>` : "";
        const aisle = item.aisle ? `<small>${esc(item.aisle)}</small>` : "";
        return `<div class="li ${item.done ? "done" : ""}" data-act="tick" data-key="${esc(item.key)}" data-done="${item.done ? "1" : ""}">
            <span class="n">${n + 1}</span><span class="box">${item.done ? "✓" : ""}</span>
            <span class="txt">${esc(item.text)}${aisle}${item.price_text ? `<span class="ptxt">${esc(item.price_text)}</span>` : ""}</span>${cost}</div>`;
      })
      .join("");
    const total = list.total ? `${esc(this._fmtPrice(list.total))} · ` : "";
    return `<div class="store" style="--c:${color}">
        <h4><span>${esc(list.store)}</span><small>${total}${left} ${esc(t.itemsLeft)}</small></h4>
        <div class="hint">${esc(t.walk)}</div>${rows}</div>`;
  }

  _bind() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-wish]").forEach((input) => {
      input.addEventListener("input", () => (this._wish[input.dataset.wish] = input.value));
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          const key = input.dataset.wish;
          this._swap(key === "__many" ? [...this._picked] : [key], this._wish[key]);
        }
      });
    });
    root.querySelectorAll("[data-pantry]").forEach((input) => {
      input.addEventListener("input", () => (this._pantryText = input.value));
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") this._pantryAdd();
      });
    });
    root.querySelectorAll("[data-act]").forEach((el) => el.addEventListener("click", () => this._act(el)));
  }

  _act(el) {
    const { act, date, verdict, name, field, delta } = el.dataset;
    const ids = this._ids();
    switch (act) {
      case "chili":
        if ((this._hass.states[ids.menu].attributes.preferences || {}).spice !== el.dataset.level) {
          this._call("menumate", "set_spice", { spice: el.dataset.level }, this.t.chiliSaved);
        }
        break;
      case "tab":
        this._tab = el.dataset.tab || "menu";
        this._render();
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
        if ((this._hass.states[ids.menu].attributes.dinners || []).length && !this._arm) {
          this._arm = true;
          clearTimeout(this._armTimer);
          this._armTimer = setTimeout(() => {
            this._arm = false;
            this._render();
          }, 4000);
          this._render();
          return;
        }
        this._arm = false;
        this._say(this.t.started);
        this._hass.callService("menumate", "generate_plan", {}).catch((err) => this._say(`${this.t.failed}: ${err.message || err}`, true));
        this._render();
        break;
      case "tick": {
        const todoId = ids.todo;
        if (!todoId) return;
        const done = !el.dataset.done;
        this._hass
          .callService("todo", "update_item", {
            entity_id: todoId,
            item: el.dataset.key,
            status: done ? "completed" : "needs_action",
          })
          .catch((err) => this._say(`${this.t.failed}: ${err.message || err}`, true));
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
      case "recalc":
        this._call("menumate", "recalculate_shopping_list", {}, this.t.recalculated);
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
      case "list":
        this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: ids.todo } }));
        break;
    }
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

  _swap(dates, wish) {
    if (!dates.length) return;
    const data = { dates };
    if (wish && wish.trim()) data.wishes = wish.trim();
    this._selecting = false;
    this._picked.clear();
    dates.forEach((d) => delete this._wish[d]);
    delete this._wish.__many;
    this._call("menumate", "replace_dish", data, this.t.swapped);
  }
}

if (!customElements.get("menumate-card")) customElements.define("menumate-card", MenuMateCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "menumate-card")) {
  window.customCards.push({
    type: "menumate-card",
    name: "MenuMate",
    description: "Ugens menu med priser, tilbud, opskrifter og indkøb",
    preview: true,
    documentationURL: "https://github.com/Sipper2901/MenuMate",
  });
}
console.info(`%c MENUMATE %c ${CARD_VERSION} `, "color:#fff;background:#1fae6a;font-weight:700", "color:#1fae6a;background:#fff");
