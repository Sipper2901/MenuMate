"""Konstanter for MenuMate."""

from __future__ import annotations

DOMAIN = "menumate"

CONF_PERSONS = "persons"
CONF_TOWN = "town"
CONF_RADIUS = "radius_km"
CONF_INCLUDE_ONLINE = "include_online"
CONF_USE_APP_PRICE = "use_app_price"
CONF_REMA_PRICES = "rema_prices"
CONF_SALLING_KEY = "salling_key"  # brugerens egen nøgle til Netto, føtex og Bilka
CONF_SALLING_STORES = "salling_stores"  # valgte butikker; tom = den nærmeste i hver kæde
CONF_FOOD_WASTE = "food_waste"  # "off" | "show" | "notify"
FOOD_WASTE_CHOICES = ("off", "show", "notify")
CONF_AI_REVIEW = "ai_review"  # gennemgå listen med AI efter den automatiske menu
CONF_FREEZER_FIRST = "freezer_first"  # brug også det i fryseren først
CONF_STOCK_REPEAT = "stock_repeat"  # retter må gentages, når de bruger lageret op
CONF_IN_SEASON = "in_season"  # kokken bruger gerne det, der er i sæson
CONF_CHANGE_NOTICE = "change_notice"  # vis ændringer under Notifikationer i HA
CONF_STORE_NOTICE = "store_notice"  # besked, når man står i en butik
CONF_STORE_PEOPLE = "store_people"  # {"person.x": ["notify.y"]}
CONF_STORE_MINUTES = "store_minutes"
CONF_STORE_KM = "store_km"
CONF_STORE_SKIP_ZONES = "store_skip_zones"
DEFAULT_STORE_MINUTES = 3
DEFAULT_STORE_KM = 20
CONF_ALLERGIES = "allergies"  # person-id -> det, personen ikke tåler
CONF_BATCH_DAY = "batch_day"  # fast dag med ekstra mad til fryseren: "off" eller "mon"-"sun"
CONF_BATCH_MEALS = "batch_meals"
CONF_AI_LOG = "ai_log"  # gem samtalen med AI'en, mens Home Assistant kører
CONF_KITCHEN = "kitchen"  # køkkenmaskiner, type eller model
CONF_FIXED_DAYS_ON = "fixed_days_on"
CONF_FIXED_DAYS = "fixed_days"  # {"4": "pizza"}
CONF_WEEKLY = "weekly"  # {"kylling": 2, "suppe": 1}
CONF_REMA_ACCOUNTS = "rema_accounts"  # [{"id", "name", "email", "password"}]
CONF_THAW = "thaw_reminder"  # besked aftenen før om at tage kød op af fryseren
CONF_THAW_HOUR = "thaw_hour"
CONF_COOKS = "cooks"  # "Hvem laver mad" slået til
CONF_COOK_DAYS = "cook_days"  # faste kokke: ugedag -> person-id
CONF_COOK_PHONES = "cook_phones"  # person-id -> notify-modtager
CONF_DINNERS = "dinners"
CONF_MAX_MINUTES = "max_minutes"
CONF_REPEAT_WEEKS = "repeat_weeks"
CONF_DISLIKE_WEEKS = "dislike_block_weeks"
CONF_DISLIKE_FOREVER = "dislike_forever"
CONF_WISHES = "wishes"
CONF_AI_ENTITY = "ai_task_entity"
CONF_AI_SPARE = "ai_spare_entity"  # valgfri: tager over, når den almindelige AI ikke svarer
CONF_STAPLES = "staples"
CONF_AUTO = "auto_generate"
CONF_AUTO_WEEKDAY = "auto_weekday"
CONF_AUTO_HOUR = "auto_hour"
CONF_POOL_FACTOR = "pool_factor"
CONF_DIETS = "diets"
CONF_SPICE = "spice"
CONF_MAX_STORES = "max_stores"
CONF_FAVORITE_STORES = "favorite_stores"
CONF_LANGUAGE = "language"  # "auto" (som Home Assistant), "da" eller "en"
CONF_ORGANIC = "organic"  # "off" | "prefer" | "only"
CONF_DETAIL = "detail"  # "normal" | "detailed"
CONF_STORE_ORDER = "store_order"  # gangrækkefølge i butikken, kommasepareret
CONF_EXTERNAL_LIST = "external_list"  # en to-do-liste, MenuMate læser og kan afkrydse
CONF_EXTERNAL_WRITE = "external_write"  # skriv også menuens varer på den liste
CONF_NOTIFY = "notify"  # besked, når den automatiske menu er klar eller fejlede
CONF_FAIL_TARGET = "fail_target"  # får besked, når den automatiske menu fejler
CONF_NOTIFY_TARGET = "notify_target"  # fx notify.mobile_app_telefon; tom = notifikation i HA
CONF_MENU_DAYS = "menu_days"  # ugedage med mad, fx [0, 1, 2, 3, 4]; tom/alle 7 = hver dag
CONF_LEFTOVERS_DAY = "leftovers_day"  # stor ret med rester: "off", "random" eller "0"-"6"
CONF_MILK = "milk"  # den mælk, I plejer at bruge: "none", "soedmaelk", "letmaelk" …
CONF_AVOID = "avoid_items"  # ting, der ikke må være i maden, kommasepareret
CONF_CHEF_NAME = "chef_name"  # kokkens navn, fx "Bent"; tom = "Kokken"
CONF_PREFERRED = "preferred_products"  # "mælk = skummælk", én pr. linje
CONF_AUTO_CONSUME = "auto_consume"  # træk menuens varer fra lageret, når dagen er gået
CONF_BOUGHT_TO_PANTRY = "bought_to_pantry"  # afkrydset på indkøbslisten lægges på lager
CONF_FAVORITES = "favorite_items"  # bruges gerne: [{"name": "kylling", "always": false}]
CONF_SEASONING = "seasoning"  # hvor krydret (smag), for sig fra chili-styrken
CONF_DAY_MINUTES = "day_minutes"  # tid pr. ugedag, fx {"5": 90}; ikke nævnt = standardtiden
CONF_BUDGET = "monthly_budget"  # madbudget pr. måned i kr.; 0 = intet budget
CONF_EXPIRY_DAYS = "expiry_days"  # påmind om lager, der udløber inden for så mange dage; -1 = fra
CONF_EXPIRY_HOUR = "expiry_hour"  # hvornår på dagen påmindelsen sendes
CONF_HISTORY_DAYS = "history_days"  # så mange dage gemmes tidligere menuer (90, 182, 365, 730)
CONF_OWN_COUNT = "own_count"  # så mange egne opskrifter kommer højst på en ny menu
CONF_DINNER_TIME = "dinner_time"  # "HH:MM", hvornår I spiser; tom = ingen besked om start
CONF_START_LEAD = "start_lead"  # beskeden kommer så mange minutter før, man skal starte
CONF_APPROVE_FIRST = "approve_first"  # menuens varer på din liste først, når menuen er godkendt
CONF_BUSY_CALENDARS = "busy_calendars"  # kalendere: aftaler ved spisetid giver en hurtig ret
CONF_COLD_MAX = "cold_max"  # højst så mange kolde retter pr. menu
CONF_SKIP_DATES = "skip_dates"  # dage uden aftensmad, fx "24.12, 31.12"
CONF_MEAT_PACKS = "meat_packs"  # bakker med kød i gram, fx "450, 700, 800"
CONF_EASY_MINUTES = "easy_minutes"  # "Nem aften": så lang tid må retten højst tage

CONF_TIMER_LIGHTS = "timer_lights"  # lys, der blinker, når et ur i køkkenet ringer
CONF_PRICE_WATCH = "price_watch"  # besked, når noget, I tit køber, er usædvanligt billigt
CONF_WEEK_REPORT = "week_report"  # ugens opgørelse som besked søndag aften
CONF_BARCODE_LOOKUP = "barcode_lookup"  # slå ukendte stregkoder op hos Open Food Facts

CONF_VOICE = "voice"  # stemmestyring i Assist
CONF_STOCK_CHECK = "stock_check"  # spørg, om det på lageret stadig er der
CONF_STOCK_DAYS = "stock_check_days"  # {"produce": 7, ...}: dage før der spørges; 0 = aldrig

DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")  # i handlinger: 0 = mandag

# Indstillinger, der kan ændres, uden at MenuMate skal genstartes (fx fra kortet). Alt andet
# genindlæser integrationen, når det ændres.
LIGHT_OPTIONS = frozenset(
    {
        "staples",
        "wishes",
        "spice",
        CONF_CHEF_NAME,
        CONF_PREFERRED,
        CONF_AUTO_CONSUME,
        CONF_BOUGHT_TO_PANTRY,
        CONF_MENU_DAYS,
        CONF_LEFTOVERS_DAY,
        CONF_MAX_MINUTES,
        CONF_DAY_MINUTES,
        CONF_FAVORITES,
        CONF_SEASONING,
        CONF_MILK,
        CONF_AVOID,
        CONF_BUDGET,
        CONF_EXPIRY_DAYS,
        CONF_EASY_MINUTES,
        CONF_HISTORY_DAYS,
        CONF_OWN_COUNT,
        CONF_DINNER_TIME,
        CONF_START_LEAD,
        CONF_AI_REVIEW,
        CONF_COOKS,
        CONF_COOK_DAYS,
        CONF_COOK_PHONES,
        CONF_KITCHEN,
        CONF_AI_LOG,
        CONF_STORE_NOTICE,
        CONF_STORE_PEOPLE,
        CONF_CHANGE_NOTICE,
        CONF_FAIL_TARGET,
        CONF_FIXED_DAYS_ON,
        CONF_FIXED_DAYS,
        CONF_WEEKLY,
        CONF_TIMER_LIGHTS,
        CONF_PRICE_WATCH,
        CONF_WEEK_REPORT,
        CONF_BARCODE_LOOKUP,
        CONF_STOCK_CHECK,
        CONF_STOCK_DAYS,
        CONF_ALLERGIES,
        CONF_BATCH_DAY,
        CONF_BATCH_MEALS,
    }
)
LEFTOVERS_CHOICES = ("off", "random", *DAY_KEYS)
# Hvilke dage en ny menu dækker: fra i dag til og med søndag, eller fra næste mandag
PERIODS = ("rest_of_week", "next_week")
MAX_RECIPE_IMAGES = 6  # billeder af sider fra den samme opskrift


DEFAULT_RADIUS_KM = 5
DEFAULT_DINNERS = 7
DEFAULT_MAX_MINUTES = 45
MIN_MINUTES = 5
MAX_MINUTES = 240
DEFAULT_REPEAT_WEEKS = 3
DEFAULT_DISLIKE_WEEKS = 12
DEFAULT_AUTO_WEEKDAY = 6  # søndag
DEFAULT_AUTO_HOUR = 7
DEFAULT_EXPIRY_DAYS = 2
DEFAULT_EXPIRY_HOUR = 15
DEFAULT_THAW_HOUR = 18
DEFAULT_EASY_MINUTES = 20
DEFAULT_OWN_COUNT = 2
DEFAULT_START_LEAD = 10
MAX_BUDGET = 100_000
RESET_PARTS = ("dishes", "prices", "economy")  # det, "Nulstil hukommelse" kan glemme
DEFAULT_POOL_FACTOR = 2  # sparemodus: lav dobbelt så mange retter og vælg de billigste

STORAGE_VERSION = 1
SERVICE_ANSWER_MISSING = "answer_missing_item"
SERVICE_OWN_PRICES = "update_own_prices"
SERVICE_PLACE = "place_own_items"
SERVICE_UPDATE_RECEIPT = "update_receipt"
SERVICE_GET_PURCHASES = "get_purchases"
SERVICE_GET_RECEIPT = "get_receipt"
SERVICE_UPDATE_LINE = "update_receipt_line"
SERVICE_RECHECK = "recheck_receipt"
SERVICE_ADD_LINE = "add_receipt_line"
SERVICE_REMOVE_LINE = "remove_receipt_line"
SERVICE_STORE_LINE = "store_receipt_line"
SERVICE_TELL = "send_to_phones"
SERVICE_STORE_NOTICE = "set_store_notice"
SERVICE_TEST_STORE = "test_store_notice"
SERVICE_FEEDBACK = "dish_feedback"
SERVICE_AI_LOG = "get_ai_log"
SERVICE_SET_AI_LOG = "set_ai_log"
SERVICE_ADJUST = "adjust_dish"
SERVICE_UNDO_ADJUST = "undo_adjustment"
SERVICE_ADD_KITCHEN = "add_kitchen_item"
SERVICE_REMOVE_KITCHEN = "remove_kitchen_item"
SERVICE_FIXED_DAYS = "set_fixed_days"
SERVICE_WEEKLY = "set_weekly_dish"
SERVICE_THEME = "set_theme"
SERVICE_SEND_REMA = "send_to_rema_app"
SERVICE_GENERATE = "generate_plan"
SERVICE_RATE = "rate_dish"
SERVICE_REPLACE = "replace_dish"
SERVICE_SWAP = "swap_dishes"
SERVICE_TIME = "set_cooking_time"
SERVICE_ADD_FAVORITE = "add_favorite_item"
SERVICE_REMOVE_FAVORITE = "remove_favorite_item"
SERVICE_SEASONING = "set_seasoning"
SEASONINGS = ("light", "normal", "rich", "bold")
SERVICE_GUESTS = "set_day_guests"
SERVICE_REFRESH = "recalculate_shopping_list"
SERVICE_ADD_PANTRY = "add_pantry_item"
SERVICE_REMOVE_PANTRY = "remove_pantry_item"
SERVICE_LEFTOVERS = "set_leftovers"
SERVICE_SPICE = "set_spice"
SERVICE_UPDATE_PANTRY = "update_pantry_item"
SERVICE_COOKED = "mark_cooked"
SERVICE_SKIP = "skip_dish"
SERVICE_ADD_STAPLE = "add_staple"
SERVICE_REMOVE_STAPLE = "remove_staple"
SERVICE_STAPLE_MISSING = "staple_missing"
SERVICE_SET_PREFERRED = "set_preferred_product"
SERVICE_REMOVE_PREFERRED = "remove_preferred_product"
SERVICE_ADD_SHOPPING = "add_shopping_item"
SERVICE_CANCEL = "stop_generation"
SERVICE_WISHES = "set_wishes"
SERVICE_MENU_DAYS = "set_menu_days"
SERVICE_MILK = "set_milk"
SERVICE_MILK_CHOICE = "milk_choice"
SERVICE_ADD_AVOID = "add_avoid_item"
SERVICE_REMOVE_AVOID = "remove_avoid_item"
SERVICE_ALLERGIES = "set_allergies"
SERVICE_FREEZE = "set_freezer_meals"
SERVICE_BATCH = "set_freezer_day"
SERVICE_EAT_FROZEN = "eat_from_freezer"
SERVICE_REMOVE_FROZEN = "remove_freezer_meal"
SERVICE_SAVE_WEEK = "save_week"
SERVICE_USE_WEEK = "use_week"
SERVICE_REMOVE_WEEK = "remove_week"
SERVICE_LUNCHES = "make_lunches"
SERVICE_THROW_OUT = "throw_out"
SERVICE_LIMIT = "set_category_limit"
SERVICE_PARTY = "plan_party"
SERVICE_CANCEL_PARTY = "cancel_party"
SERVICE_SAVE_GUEST = "save_guest"
SERVICE_REMOVE_GUEST = "remove_guest"
SERVICE_GUESTS_TONIGHT = "guests_tonight"
SERVICE_TO_FIXMATE = "save_to_fixmate"
SERVICE_CHEAP_OVEN = "cheap_oven"
SERVICE_CHEF_NAME = "set_chef_name"
SERVICE_BUDGET = "set_budget"
SERVICE_ADD_RECEIPT = "add_receipt"
SERVICE_REMOVE_RECEIPT = "remove_receipt"
SERVICE_EASY_EVENING = "easy_evening"
SERVICE_SET_PAID = "set_paid_price"
SERVICE_ADD_RECIPE = "add_recipe"
SERVICE_REMOVE_RECIPE = "remove_recipe"
SERVICE_LOAD_RECIPES = "load_recipes"
RECIPES_URL = "/api/menumate/recipes"
MAX_RECIPES_FILE = 100_000_000  # med billeder af alle opskrifter
SERVICE_RESTORE_RECIPE = "restore_recipe"
SERVICE_DELETE_BINNED = "delete_binned_recipe"
SERVICE_GET_RECIPES = "get_recipes"
SERVICE_SHARE_RECIPE = "share_recipe"
SERVICE_STOP_SHARING = "stop_sharing_recipe"
SERVICE_IMPORT_RECIPE = "import_recipe"
SERVICE_CLEAR_DRAFT = "clear_recipe_draft"
SERVICE_MARK_RECIPE = "mark_recipe"
SERVICE_PLAN_RECIPE = "plan_recipe"
SERVICE_UNPLAN_RECIPE = "unplan_recipe"
SERVICE_RECIPE_DONE = "planned_recipe_done"
SERVICE_RECIPE_HAVE = "planned_recipe_have"
SERVICE_SAVE_RECIPE = "save_as_recipe"
SERVICE_OWN_COUNT = "set_own_recipe_count"
SERVICE_DINNER_TIME = "set_dinner_time"
SERVICE_CLEAR_SHOPPING = "clear_shopping_list"
SERVICE_RESET_MEMORY = "reset_memory"
SERVICE_CHECK_EXPIRY = "check_expiring"
SERVICE_GET_HISTORY = "get_history"
SERVICE_HISTORY_DAYS = "set_history_days"
SERVICE_USE_ALTERNATIVE = "use_alternative"
SERVICE_EAT_OUT = "eat_out"
SERVICE_REMOVE_DISH = "remove_dish"
SERVICE_CHECK = "check_economy"
SERVICE_FIX = "fix_economy"
SERVICE_APPROVE = "approve_menu"
SERVICE_READ_RECEIPT = "read_receipt"
SERVICE_CHECK_SALLING = "check_salling_prices"
SERVICE_REVIEW = "review_shopping_list"
SERVICE_ANSWER = "answer_suggestion"
SERVICE_UNDO_SWAP = "undo_swap"
SERVICE_CHECK_REMA = "check_rema_prices"
SERVICE_SET_COOK = "set_cook"
SERVICE_COOK_OPTIONS = "set_cook_options"
SERVICE_FRIDGE = "fridge_dish"
SERVICE_FRIDGE_SHOP = "fridge_dish_to_list"
SERVICE_FRIDGE_SAVE = "fridge_dish_save"
SERVICE_FRIDGE_DONE = "fridge_dish_done"
SERVICE_CHECK_THAW = "check_thaw"
SERVICE_START_TIMER = "start_timer"
SERVICE_STOP_TIMER = "stop_timer"
SERVICE_VOTE = "vote"
SERVICE_ASK_VOTES = "ask_for_votes"
SERVICE_USE_BOTTLE = "use_bottle"
SERVICE_UNDO_BOTTLE = "undo_bottle"
SERVICE_FIND_BARCODE = "find_barcode"
SERVICE_ADD_SCANNED = "add_scanned_item"
SERVICE_CHECK_BARGAINS = "check_bargains"
SERVICE_CHECK_WEEKS = "check_weeks"
SERVICE_FIND_OFFERS = "find_offers"
SERVICE_CHECK_STOCK = "check_stock"
SERVICE_ANSWER_STOCK = "answer_stock_check"
SERVICE_STOCK_DATE = "set_check_date"
SERVICE_VOICE = "voice_command"
# Knapper på telefonbeskeden, når menuen er klar (mobile_app_notification_action).
ACTION_APPROVE = "MENUMATE_APPROVE"
ACTION_SWAP_PRICIEST = "MENUMATE_SWAP_PRICIEST"

ACTION_STOCK_YES = "MENUMATE_STOCK_YES"
ACTION_STOCK_GONE = "MENUMATE_STOCK_GONE"
ACTION_STOCK_LATER = "MENUMATE_STOCK_LATER"

EVENT_PLAN_READY = "menumate_plan_ready"
EVENT_PLAN_FAILED = "menumate_plan_failed"
EVENT_TIMER_DONE = "menumate_timer_finished"

WEEKDAYS = {
    "da": ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
