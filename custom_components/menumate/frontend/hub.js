// ✨-menuen: det, Mate-apps'ene kan sammen. Filen er ens i alle syv apps.
// Åbnes fra knappen ✨ i hver app og findes også som kortet "mates-card" til dashboards.
const TEXT = {
  intro: ["Kom i gang","Get started"], together: ["Samspil","Together"], transfer: ["Mine data","My data"],
  e_changed: ["Listen er ændret. Sammenlign igen.","List changed. Compare again."],
  onlyRemaining: ["Vis kun det, der mangler", "Show remaining steps only"],
  planComplete: ["Alle trin er klaret. Slå filteret fra for at rette et flueben.", "All steps complete. Turn off the filter to change a check."],
  liveUnavailable: ["Automatisk opdatering er afbrudt. Hent seneste flueben for at prøve igen.", "Live updates stopped. Refresh checks to retry."],
  syncDevice: ["Synkronisering på denne enhed", "Sync on this device"],
  syncHint: ["Føj lokale flueben for de næste syv dage til din Home Assistant-konto. Vælg også dette på dine andre enheder. Kun dato, liste og trin gemmes.", "Add local checks for the next seven days to your Home Assistant account. Enable this on each device. Only dates, lists and steps are saved."],
  syncEnable: ["Slå synkronisering til", "Enable sync"],
  syncRefresh: ["Hent seneste flueben", "Refresh checks"],
  syncOff: ["Brug kun denne browser", "Use this browser only"],
  syncOffHint: ["Start en tom lokal liste. Dine flueben i Home Assistant bevares.", "Start a blank local list. Checks in Home Assistant are kept."],
  syncWorking: ["Synkroniserer…", "Syncing…"],
  syncAccount: ["Min Home Assistant-konto", "My Home Assistant account"],
  syncSession: ["Konto tilsluttet i dette vindue", "Account connected for this window"],
  syncFailed: ["Kunne ikke bekræfte ændringerne. Prøv igen.", "Could not confirm changes. Try again."],
  plans: ["Fælles planer", "Shared plans"],
  scenario: ["Vælg en tjekliste", "Choose a checklist"],
  planDay: ["Dato", "Date"],
  planHint: ["Et flueben ændrer kun din tjekliste. Åbn appen med pilen for at udføre opgaven.", "Checks only update this list. Use the arrow to open an app and do the task."],
  planProgress: ["{count} af {total} klaret", "{count} of {total} done"],
  planTemporary: ["Kun i dette vindue", "Only in this window"],
  planLocal: ["Gemt i denne browser for din bruger", "Saved in this browser for your account"],
  planAgenda: ["På den valgte dag", "On the selected day"],
  planOpen: ["Åbn {app}", "Open {app}"],
  noAgenda: ["Ingen punkter i ugeoversigten denne dag.", "No weekly entries for this day."],
  noPlanApps: ["Ingen tilsluttede apps til tjeklisten.", "No connected apps for this checklist."],
  crossTime: ["Samme tid i en anden app", "Same time in another app"],
  allSources: ["Alle apps", "All apps"],
  weekFilter: ["Vis i ugeoversigten", "Show in weekly view"],
  onlyClashes: ["Kun samtidige starttider på tværs af apps", "Only simultaneous starts across apps"],
  noMatchesWeek: ["Ingen punkter passer til dit valg.", "No entries match your selection."],
  report: ["Rapport uden navne og logtekst", "Report without names or log text"],
  reportHelp: ["Kun kategorier og antal fra det viste tjek. Læs rapporten før du deler den. Intet sendes automatisk.", "Only categories and counts from the displayed checks. Review before sharing. Nothing is sent automatically."],
  reportKey: ["Kræver handling / Information / OK", "Needs attention / Information / OK"],
  reportCopy: ["Kopiér rapport", "Copy report"], copied: ["Kopieret", "Copied"],
  manualCopy: ["Markér teksten og kopiér den manuelt.", "Select the text and copy it manually."],
  appCheck: ["Apps", "Apps"], connectionCheck: ["Forbindelser", "Connections"],
  phoneCheck: ["Telefoner", "Phones"], messageCheck: ["Beskeder", "Notifications"],
  diskCheck: ["Lagerplads", "Storage"], logCheck: ["Log", "Log"], otherCheck: ["Andet", "Other"],
  accounts: ["Adgang til fællesmenuen", "Shared menu access"],
  scope: ["Gælder kun ✨ og mates-card. Hver app og resten af Home Assistant har egne rettigheder. Administratorer har altid adgang.", "Applies only to ✨ and mates-card. Individual apps and Home Assistant have separate permissions. Administrators always have access."],
  normal: ["Almindelig adgang", "Standard access"], count: ["Kun antal", "Count only"], blocked: ["Ingen adgang", "No access"],
  guest: ["Midlertidigt antal", "Temporary count"], guestHour: ["Kun antal i 1 time", "Count only for 1 hour"], guestHours: ["Kun antal i {n} timer", "Count only for {n} hours"],
  limits: ["Kun antal skjuler detaljer og blokerer handlinger. Når tiden udløber, lukkes adgangen. Luk allerede åbne visninger på delte skærme.", "Count only hides details and blocks actions. When the time expires, access is blocked. Close any existing views on shared displays."],
  emptyUsers: ["Ingen aktive brugere uden administratorrettigheder.", "No active non-administrator accounts."],
  e_restricted: ["Din konto har ikke adgang til fællesmenuen. Kontakt en administrator.", "Your account cannot access the shared menu. Contact an administrator."],
  permissionSave: ["Gem adgang", "Save access"], permissionEdit: ["Ret adgang", "Edit access"],
  accessSaved: ["Adgang gemt", "Access saved"], untilTime: ["Udløber {time}", "Expires {time}"],
  learn: ["Prøv med eksempler", "Try examples"], examples: ["Fiktive data. Du kan øve dig her uden at ændre noget i hjemmet.", "Fictional data. Practice here without changing anything in your home."],
  practice: ["Prøv at finde de to aftaler med samme starttid.", "Find the two events that start at the same time."],
  sampleA: ["Demo · Hent pakke", "Demo · Collect parcel"], sampleB: ["Demo · Aflever bog", "Demo · Return book"], sampleC: ["Demo · Køb frugt", "Demo · Buy fruit"],
  explain: ["Begge aftaler starter kl. 16. Tjek hvem der deltager, før du flytter en aftale.", "Both events start at 16:00. Check who is attending before moving either one."],
  solution: ["Vis sammenfald", "Show overlaps"], restart: ["Prøv igen", "Start over"],

  e_provider: ["Billedtjenesten er ændret. Åbn menuen igen, og tjek modtageren.", "Image provider changed. Reopen the menu and check the recipient."],
  e_expired_scan: ["Billedet er ikke længere tilgængeligt. Scan igen.", "This photo is no longer available. Scan it again."],
  shortKeep: ["Et scannet billede kan bruges i op til fem minutter. Din billedtjeneste kan have egne regler om opbevaring.", "A scan is available here for up to five minutes. Your provider may have its own retention policy."],
  privacy: ["Privatliv", "Privacy"], device: ["Denne browser", "This browser"], standard: ["Standardvisning", "Default layout"],
  deviceHint: ["Visning og favoritter gemmes i browseren pr. bruger. Nulstil dem under Tilpas forsiden.", "Layout and favorites are saved per user in this browser. Reset them under Customize home."],
  photoTo: ["Billedet sendes via Home Assistant til {name}. Afhængigt af udbyderen kan det forlade hjemmet. Fjern private oplysninger først.", "Home Assistant sends the photo to {name}. Depending on the provider it may leave your home. Remove private details first."],
  protect: ["Backup kan indeholde billeder og personlige oplysninger. Opbevar filen sikkert og del den ikke i fejlrapporter.", "Backups can contain photos and personal information. Store them securely and keep them out of bug reports."],
  wall: ["Delt skærm", "Shared display"], wallHint: ["Med private: true i mates-card vises kun antal vigtige punkter. Det ændrer ikke brugerens rettigheder.", "Set private: true on mates-card to show only a count of important items. Account permissions stay unchanged."],
  privateCount: ["Vigtige punkter i dag: {n}", "Important items today: {n}"],
  assistant: ["Spørg Mate", "Ask Mate"], ask: ["Vis svar", "Show answer"], question: ["Hvad sker der i morgen?", "What’s happening tomorrow?"],
  urgent: ["Haster nu", "Urgent now"], q_day: ["Hvad sker der i dag?", "What is happening today?"], q_tomorrow: ["Hvad sker der i morgen?", "What is happening tomorrow?"],
  q_urgent: ["Hvad haster?", "What is urgent?"], q_late: ["Hvad er overskredet?", "What is overdue?"], q_overlap: ["Er der sammenfald?", "Any overlaps?"], q_saved: ["Hvad har vi sparet?", "What have we saved?"],
  askHint: ["Vælg et spørgsmål eller skriv om et af emnerne. Mate bruger dagens og ugens overblik i browseren. Ingen AI eller ændringer i hjemmet.", "Choose a question or type about one of these topics. Mate uses the daily and weekly summaries in this browser. No AI or changes to your home."],
  unknownQuestion: ["Jeg genkender ikke emnet. Vælg et spørgsmål nedenfor.", "I don’t recognize that topic. Pick a question below."],
  noMatch: ["Ingen match i det hentede overblik.", "No matches in the loaded summary."],
  saving: ["Gemmer …", "Saving …"], changed: ["Forhåndsvisningen er udløbet eller skiftet. Vælg filen igen.", "Preview expired or changed. Select the file again."],
  incompatible: ["Opdatér alle Mate-apps og genindlæs siden før gendannelse.", "Update all Mate apps and reload the page before restoring."],
  approveRestore: ["Jeg vil erstatte de valgte data med indholdet fra denne backup.", "I want to replace the selected data with this backup."],
  refreshed: ["Senest hentet {time}", "Last loaded {time}"],

  agenda: ["Dagens plan", "Today’s schedule"],
  balance: ["Vis månedens besparelse", "Show savings this month"],
  overlap: ["Samme tidspunkt", "Same time"],
  personalize: ["Tilpas forsiden", "Customize home"],
  personal: ["Gælder kun din bruger i denne browser. Vælg dine favoritter.", "For your account in this browser only. Choose your favorites."],
  simple: ["Enkel visning", "Simple view"],
  simpleHint: ["Vis kun favoritter som genveje. Du kan altid åbne alle funktioner.", "Only show favorite shortcuts. All tools remain accessible."],
  large: ["Stor tekst", "Large text"], more: ["Alle funktioner", "All tools"],
  apply: ["Gem visning", "Save layout"], reset: ["Nulstil visning", "Reset layout"],
  storage: ["Browseren kunne ikke gemme valget. Det gælder kun, mens vinduet er åbent.", "Your browser could not save this layout. It only applies while this window is open."],
  retry: ["Prøv igen", "Retry"], stale: ["Viser tidligere oplysninger. Tjek forbindelsen til Home Assistant.", "Showing older information. Check the connection to Home Assistant."],
  requested: ["Anmodning sendt", "Request sent"],
  title: ["Hjemmet", "Home"], morning: ["Godmorgen", "Good morning"], day: ["I dag", "Today"], night: ["Godnat", "Good night"],
  calm: ["Intet kræver noget af dig lige nu.", "Nothing needs you right now."], also: ["Også i gang", "Also going on"], close: ["Luk", "Close"], back: ["Tilbage", "Back"], loading: ["Henter …", "Loading …"],
  before: ["Før I går i seng", "Before you go to bed"], shut: ["Sluk og lås", "Turn off and lock"], shutDone: ["Tjek lys, TV og låse i Home Assistant. Enhederne har endnu ikke bekræftet resultatet.", "Check lights, TV and locks in Home Assistant. Device states have not been verified."], locked: ["Ingen åbne døre eller tændte enheder meldt af RoomMate.", "RoomMate reports no open doors or active devices."],
  scan: ["Scan", "Scan"], scanHint: ["Tag et billede af en kvittering, flaske, rulle filament, pakkebesked eller et typeskilt. Du ser det altid efter, før det bliver gemt.", "Take a photo of a receipt, bottle, filament spool, parcel message or rating plate. You always check it before it is saved."],
  photo: ["Tag eller vælg billede", "Take or choose a photo"], looking: ["AI'en ser på billedet …", "The AI is looking at the photo …"], itIs: ["Det ligner", "This looks like"], put: ["Åbn i {app}", "Open in {app}"], orPut: ["Passer det ikke?", "Not right?"], again: ["Prøv et andet billede", "Try another photo"], need: ["Den hører til i {app}, som ikke er installeret.", "This belongs in {app}, which is not installed."],
  noAi: ["Du skal have en AI, der kan se billeder. Tilføj den i Home Assistant under Indstillinger → Enheder og tjenester, og lav en AI Task i den.", "You need an AI that can read photos. Add it in Home Assistant under Settings → Devices & services, and create an AI Task in it."],
  k_receipt: ["en kvittering", "a receipt"], k_food_receipt: ["en bon fra supermarkedet", "a supermarket receipt"], k_bottle: ["en flaske", "a bottle"], k_filament: ["filament", "filament"], k_parcel: ["en besked om en pakke", "a message about a parcel"], k_nameplate: ["et typeskilt", "a rating plate"], k_thing: ["en ting", "a thing"], k_other: ["noget, jeg ikke kender", "something I don't know"],
  guests: ["Gæster", "Guests"], guestsHint: ["Menu, indkøb og resten bliver gjort klar til i aften.", "Dinner, shopping and the rest are prepared for tonight."], adults: ["Voksne gæster", "Adult guests"], children: ["Børn", "Children"], tidy: ["Lav også opgaver til oprydning", "Also create tidying tasks"], go: ["Gør klar", "Get ready"], ready: ["Så er der styr på det", "All set"],
  trip: ["Vi rejser", "We're going away"], tripHint: ["Ét tryk sætter hjemmet på pause. Alt bliver, som det var, når I er hjemme igen.", "One tap puts the home on pause. Everything goes back to normal when you return."], backDay: ["Hjemme igen (valgfrit)", "Back home (optional)"], leave: ["Vi rejser nu", "We're leaving now"], away: ["I er på rejse", "You're away"], until: ["til {day}", "until {day}"], home: ["Vi er hjemme igen", "We're back home"],
  saved: ["Sparet", "Saved"], savedMonth: ["Denne måned", "This month"], savedYear: ["I år", "This year"], savedNone: ["Her kommer det, apps'ene har sparet dig for: billig strøm, tilbud på maden og reparationer på garantien.", "This will show what the apps have saved you: cheap power, food offers and repairs under warranty."], guess: ["ca.", "about"], guessHint: ["Tal med ca. er skøn.", "Figures marked about are estimates."],
  post: ["Beskeder", "Notifications"], postHint: ["Gælder for alle Mate-apps. Røg, vand, ure og andet, der haster, kommer altid igennem.", "Applies to all Mate apps. Smoke, water, timers and other urgent things always get through."], quiet: ["Ro om natten", "Quiet at night"], from: ["Fra", "From"], to: ["Til", "To"], homeOnly: ["Vent, til jeg er hjemme", "Wait until I'm home"], gather: ["Saml beskeder", "Group notifications"], g0: ["Send med det samme", "Send right away"], gn: ["Én besked hvert {n}. minut", "One every {n} minutes"], aiPick: ["AI til billeder", "AI for photos"], aiAuto: ["Vælg selv for mig", "Choose for me"], savedOk: ["Gemt", "Saved"],
  setup: ["Kom i gang", "Get started"], setupHint: ["Det her fandt jeg i dit Home Assistant. Fjern hakket ved det, der ikke passer.", "I found this in your Home Assistant. Untick anything that isn't right."], use: ["Brug det", "Use this"], setupDone: ["Alt, jeg kunne finde, er sat op.", "Everything I could find is set up."], calmNights: ["Ro om natten fra 22 til 7", "Quiet at night from 22 to 7"],
  backup: ["Backup", "Backup"], backupHint: ["Alt fra alle Mate-apps i én fil: indhold, billeder og indstillinger. Adgangskoder og nøgler er ikke med.", "Everything from all the Mate apps in one file: content, photos and settings. Passwords and keys are not included."], backupMake: ["Lav og hent en backup", "Make and download a backup"], backupMaking: ["Laver backuppen …", "Making the backup …"], backupDone: ["Backuppen er hentet. Med er {apps}.", "The backup is downloaded. It includes {apps}."], backupWithout: ["{apps} er ikke med, for appen skal opdateres først.", "{apps} is not included, because the app must be updated first."],
  backupUse: ["Brug en backup", "Use a backup"], backupPick: ["Vælg filen", "Choose the file"], backupLook: ["Ser i filen …", "Looking in the file …"], backupFrom: ["Lavet {day}", "Made {day}"], backupWarn: ["Det, der er i de valgte apps nu, bliver slettet og skiftet ud med det fra filen.", "What is in the chosen apps now will be deleted and replaced with what is in the file."], backupGo: ["Skift ud med backuppen", "Replace with the backup"], backupBad: ["Kan ikke læses", "Can't be read"], backupMissing: ["Ikke installeret, eller skal opdateres", "Not installed, or must be updated"], backupRestoring: ["Henter det ind …", "Restoring …"],
  find: ["Søg", "Search"], findHint: ["Søg i alle Mate-apps på én gang", "Search all Mate apps at once"], findNone: ["Intet fundet.", "Nothing found."],
  week: ["Ugen", "The week"], weekNone: ["Der er ikke noget de næste syv dage.", "Nothing in the next seven days."], late: ["Skulle være gjort", "Overdue"], weekSend: ["Send mig ugens overblik", "Send me the week ahead"], weekHint: ["Én besked om ugen med det, der kommer. Intet bliver sendt, før du vælger en telefon.", "One message a week with what's coming. Nothing is sent until you choose a phone."], weekDay: ["Dag", "Day"], weekHour: ["Klokken", "Time"], noPhones: ["Home Assistant kender ingen telefoner endnu. Log ind i appen på telefonen.", "Home Assistant doesn't know any phones yet. Sign in to the app on the phone."],
  auto: ["Lav en backup af sig selv hver uge", "Make a backup automatically every week"], autoHint: ["De fire nyeste bliver gemt i Home Assistant. Hent en ned en gang imellem, så du også har den, hvis Home Assistant går i stykker.", "The latest four are kept in Home Assistant. Download one now and then, so you still have it if Home Assistant breaks."], autoNone: ["Den første bliver lavet i nat.", "The first one will be made tonight."], autoBad: ["Den sidste lykkedes ikke:", "The last one failed:"], tryIt: ["Prøv", "Check"], tryItLong: ["Prøv backuppen fra {day}. Intet bliver ændret", "Check the backup from {day}. Nothing is changed"], getIt: ["Hent backuppen fra {day}", "Download the backup from {day}"], tryOk: ["Backuppen er læst igennem og virker. Intet er ændret.", "The backup has been read through and works. Nothing has changed."], tryBad: ["Noget i backuppen kan ikke læses. Intet er ændret.", "Something in the backup can't be read. Nothing has changed."],
  sleep: ["Godnat", "Good night"], alsoNight: ["Husk også", "Also remember"], tomorrow: ["I morgen", "Tomorrow"], tomorrowNone: ["Der er ikke noget i morgen.", "Nothing is planned for tomorrow."], tonightDone: ["Der mangler ikke noget i aften.", "Nothing is left to do tonight."],
  health: ["Sundhedstjek", "Health check"], healthLook: ["Ser det hele efter …", "Checking everything …"], healthOk: ["Alt er i orden", "Everything is fine"], healthBad: ["{n} ting trænger til et kig", "{n} things need a look"], healthBad1: ["Én ting trænger til et kig", "One thing needs a look"], healthAgain: ["Tjek igen", "Check again"], alarm: ["Få besked, når noget har været galt længe", "Get notified when something has been wrong for a while"], alarmHint: ["Der bliver set efter hver dag kl. 9, og det samme bliver kun sagt én gang.", "Checked every day at 9:00, and the same thing is only sent once."],
  deleted: ["Slettet", "Deleted"], undo: ["Fortryd", "Undo"], undone: ["Det er lagt tilbage", "It's back"], e_undo: ["Det kan ikke fortrydes mere.", "This can't be undone any more."],
  e_backup: ["Filen er ikke en Mate-backup, eller den er gået i stykker.", "The file isn't a Mate backup, or it is damaged."], e_newer: ["Backuppen er lavet med en nyere udgave. Opdatér apps'ene først.", "The backup was made with a newer version. Update the apps first."], e_disk: ["Der er ikke plads nok i Home Assistant.", "There isn't enough space in Home Assistant."], e_make: ["En af apps'ene kunne ikke lave sin del, så der er ingen backup lavet. Se i loggen.", "One of the apps couldn't make its part, so no backup was made. See the log."], e_again: ["Der er gået for lang tid. Prøv igen.", "Too much time has passed. Try again."], e_none: ["Vælg mindst én app.", "Choose at least one app."], e_admin: ["Kun appens egne administratorer kan ændre det.", "Only the app's own administrators can change this."],
  failed: ["Det lykkedes ikke. Prøv igen.", "That didn't work. Try again."], e_read: ["AI'en kunne ikke læse billedet.", "The AI couldn't read the photo."], e_ai: ["AI'en svarede ikke. Prøv igen om lidt.", "The AI didn't answer. Try again shortly."], e_media: ["Home Assistant har ingen mediemappe, billedet kan ligge i.", "Home Assistant has no media folder for the photo."], e_photo: ["Billedet kan ikke bruges. Prøv et andet.", "This photo can't be used. Try another."], e_date: ["Vælg en dag efter i dag.", "Choose a day after today."], e_people: ["Skriv, hvor mange der kommer.", "Enter how many are coming."], e_not_loaded: ["Appen er ved at starte. Prøv igen om lidt.", "The app is starting. Try again shortly."], e_guests: ["MenuMate kunne ikke lave menuen.", "MenuMate couldn't make the menu."],
};
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const da = (hass) => String((hass && ((hass.locale && hass.locale.language) || hass.language)) || "en").startsWith("da");
export const hubTitle = (hass) => TEXT.title[da(hass) ? 0 : 1];
const BIG = 2000; // billedets længste side. Større gør ikke AI'en klogere

const CSS = `
:host { color: var(--primary-text-color, #1f2124); font: 16px/1.4 var(--ha-font-family-body, Roboto, system-ui, sans-serif); }
* { box-sizing: border-box; }
dialog { width: min(520px, 100%); max-width: 100%; max-height: 88%; margin: auto auto 0; padding: 0; border: 0; border-radius: 22px 22px 0 0; background: var(--card-background-color, #fff); color: inherit; box-shadow: 0 -8px 40px #0006; overflow: auto; overscroll-behavior: contain; }
dialog::backdrop { background: #0006; }
@media (min-width: 700px) { dialog { margin: auto; border-radius: 22px; } }
.head { position: sticky; top: 0; z-index: 1; display: flex; align-items: center; gap: 8px; padding: 12px 10px 8px 18px; background: inherit; }
h2 { flex: 1; margin: 0; font-size: 1.3rem; }
h3 { margin: 20px 0 8px; font-size: 1rem; }
.box { padding: 0 18px calc(20px + env(safe-area-inset-bottom, 0px)); }
p { margin: 0 0 10px; color: var(--secondary-text-color, #565b62); }
button, input, select { font: inherit; color: inherit; }
button, .pickfile { min-height: 48px; border: 1px solid var(--divider-color, #ccc); border-radius: 14px; background: none; padding: 8px 14px; cursor: pointer; }
.icon { width: 48px; padding: 0; border: 0; font-size: 1.2rem; }
:focus-visible, .pickfile:focus-within { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
.go { background: var(--primary-color, #03a9f4); border-color: transparent; color: var(--text-primary-color, #fff); font-weight: 600; }
.wide { display: grid; place-items: center; width: 100%; margin-top: 10px; text-align: center; }
.large, .large button, .large input, .large select, .large small { font-size: 1.2rem; }
.large .tiles button { font-size: 1.15rem; overflow-wrap: anywhere; }
.large .tiles { grid-template-columns: repeat(auto-fit, minmax(min(135px,100%), 1fr)); }
summary { cursor: pointer; padding: 14px 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 8px; margin-top: 16px; }
.tiles button { display: grid; justify-items: center; gap: 2px; padding: 10px 4px; font-size: .9rem; }
.tiles b { font-size: 1.5rem; font-weight: 400; line-height: 1.2; }
.row { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 52px; padding: 8px 4px; border: 0; border-bottom: 1px solid var(--divider-color, #ddd); border-radius: 0; text-align: left; color: inherit; }
.planLine[hidden] { display: none; } .planLine { display: flex; align-items: center; } .planLine label { flex: 1; min-width: 0; } .planLine .icon, .row .icon { flex: none; }
.row > i { font-style: normal; font-size: 1.3rem; width: 1.6em; text-align: center; flex: none; }
.row span { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.row small { display: block; color: var(--secondary-text-color, #565b62); }
.row.now span { font-weight: 600; }
.row input[type=checkbox] { width: 24px; height: 24px; flex: none; }
label.row { cursor: pointer; }
.dot { position: relative; } .dot::after { content: ""; position: absolute; top: 6px; right: 6px; width: 10px; height: 10px; border-radius: 50%; background: var(--error-color, #d33); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.field { display: grid; gap: 4px; margin: 10px 0; } .field input, .field select { width: 100%; min-height: 48px; padding: 8px 10px; border: 1px solid var(--divider-color, #bbb); border-radius: 12px; background: var(--card-background-color, #fff); }
.sum { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .sum div { padding: 14px; border-radius: 16px; background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent); } .sum b { display: block; font-size: 1.6rem; }
.err { color: var(--error-color, #b3261e); min-height: 1.4em; margin: 8px 0 0; }
.pair { display: flex; gap: 8px; } .pair button { padding: 8px 12px; }
.pickfile input { position: absolute; opacity: 0; width: 1px; height: 1px; }
ul { margin: 0; padding-left: 20px; } li { margin: 6px 0; }
.card { padding: 14px 18px 18px; } .card h2 { font-size: 1.2rem; margin-bottom: 6px; }
.head, .box, .tiles button { overflow-wrap: anywhere; }
.head h2, .two > *, .field, .field select, .field input { min-width: 0; max-width: 100%; }
.field select, .field input { min-height: 44px; }
@media (max-width: 390px) { .two, .large .two { grid-template-columns: 1fr; } .box { padding-inline: 12px; } }
@media (min-width: 700px) { dialog { width: min(660px, 94vw); } .tiles { gap: 12px; } }
@media (prefers-reduced-motion: no-preference) { .wait { animation: wait 1.2s infinite alternate; } @keyframes wait { to { opacity: .45; } } }
`;

// Kun faste trin gemmes. Tekster fra dagens aftaler forlader aldrig visningen.
const PLANS = {
  evening: {
    title: ["Gæster", "Guests"],
    steps: {
      postmate: ["Tjek aftaler og ankomsttider", "Check arrivals and appointments"],
      menumate: ["Tjek portioner og allergier", "Check servings and allergies"],
      barmate: ["Planlæg drikke og alkoholfrie valg", "Plan drinks and alcohol-free options"],
      roommate: ["Tjek siddepladser og indeklima", "Review seating and indoor climate"],
      wattmate: ["Planlæg opvasken", "Schedule the dishwasher"],
      fixmate: ["Tjek køkkenudstyr", "Check kitchen equipment"],
      printmate: ["Tjek om print er færdige inden besøget", "Check print finish times before guests arrive"],
    },
  },
  away: {
    title: ["Inden ferien", "Before a trip"],
    steps: {
      postmate: ["Tjek pakker og afgangstid", "Check deliveries and departure time"],
      menumate: ["Brug eller frys mad med kort holdbarhed", "Use or freeze food close to expiry"],
      barmate: ["Tjek åbne flasker og frisk frugt", "Check opened bottles and fresh fruit"],
      fixmate: ["Tjek returfrister og serviceaftaler", "Check return deadlines and service bookings"],
      wattmate: ["Gennemgå planlagte kørsler", "Review scheduled runs"],
      printmate: ["Tjek printerne før afgang", "Check printers before leaving"],
      roommate: ["Tjek vinduer, døre og planter", "Check windows, doors and plants"],
    },
  },
  workshop: {
    title: ["Vedligeholdelse", "Maintenance"],
    steps: {
      roommate: ["Vælg rum og tjek mål", "Choose a room and check dimensions"],
      fixmate: ["Tjek servicefrister og reservedele", "Check maintenance dates and parts"],
      printmate: ["Tjek model, materiale og printtid", "Check model, material and print time"],
      wattmate: ["Find et billigt tidsrum til maskinerne", "Find low-cost hours for equipment"],
      postmate: ["Fordel opgaver og aftal levering", "Assign tasks and arrange deliveries"],
      menumate: ["Vælg en nem ret til arbejdsdagen", "Choose a quick meal for the workday"],
      barmate: ["Gennemgå lageret og rengør udstyret", "Review stock and clean bar tools"],
    },
  },
};

function simultaneous(rows) {
  const first = new Map(), matches = new Set();
  for (const row of rows) {
    if (!row.app || !/^([01]\d|2[0-3]):[0-5]\d$/.test(row.time)) continue;
    const slot = row.day + " " + row.time;
    const other = first.get(slot);
    if (!other) first.set(slot, row);
    else if (other.app !== row.app) matches.add(slot);
  }
  return (row) => !!row.app && matches.has(row.day + " " + row.time);
}


const day = (hass, iso) => new Date(`${iso}T12:00`).toLocaleDateString(da(hass) ? "da" : (hass.locale && hass.locale.language) || "en", { weekday: "short", day: "numeric", month: "short" });

/** Dagen her på stedet som "2026-12-31". */
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** Åbn en side i Home Assistant uden at hente alt igen. */
const visit = (url) => {
  history.pushState(null, "", url);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
};

/** Billedet som en jpeg, der er lille nok. Virker også med HEIC fra en iPhone, som browseren selv læser. */
async function shrink(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const scale = Math.min(1, BIG / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
    canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
    return await new Promise((done, fail) => canvas.toBlob((b) => (b ? done(b) : fail(new Error("photo"))), "image/jpeg", 0.88));
  } finally {
    URL.revokeObjectURL(url);
  }
}

/** Fælles for vinduet og kortet: hent, tegn og gør noget. */
export class Hub {
  constructor(root, hass, close) {
    this.root = root;
    this.hass = hass;
    this.layout = this.readLayout();
    this.close = close;
    this.page = "home";
    this.data = null;
    this.found = null;
    this.did = null;
    this.box = null; // en backup, der er set, men ikke brugt endnu
    root.addEventListener("click", (e) => {
      const b = e.target.closest("[data-a]");
      if (b) this.act(b.dataset.a, b.dataset.v);
    });
    root.addEventListener("change", (e) => {
      if (e.target.name === "sampleStep") {
        root.querySelector("[data-sample]").textContent = root.querySelectorAll("[name=sampleStep]:checked").length+" / 7";
      }
      else if (e.target.name === "transferKey") this.transferData(e.target.value);
      else if (e.target.name === "activity") {
        const mins = Number(e.target.selectedOptions[0].dataset.mins);
        e.target.form.elements.minutes.value = mins;
        e.target.form.elements.within.value = Math.max(240,mins);
      }
      else if (e.target.type === "file" && e.target.files[0]) this[this.page === "backup" ? "lookIn" : "scan"](e.target.files[0]);
      else if (this.page === "accounts" && e.target.name === "mode") {
        root.querySelector('[data-a="saveAccess"]').disabled = this.busy || !e.target.value;
      }
      else if (this.page === "post") this.savePost();
      else if (this.page === "plans" && e.target.name === "onlyRemaining") {
        this.onlyRemaining = e.target.checked;
        this.updatePlanRows();
      }
      else if (this.page === "plans" && e.target.name === "planStep") this.toggleStep(e.target.value, e.target.checked);
      else if (this.page === "plans" && ["scenario", "planDate"].includes(e.target.name)) {
        const name = e.target.name;
        this[name] = e.target.value;
        this.draw();
        root.querySelector(`[name="${name}"]`)?.focus();
      }
      else if (this.page === "week" && ["weekSource", "weekClash"].includes(e.target.name)) {
        const name = e.target.name;
        this[name] = name === "weekSource" ? e.target.value : e.target.checked;
        this.draw();
        root.querySelector(`[name="${name}"]`)?.focus();
      }
      else if (this.page === "week") this.saveWeek();
      else if (this.page === "health") this.saveAlarm();
      else if (this.page === "backup" && this.box) {
        const f = this.form();
        const button = root.querySelector('[data-a="restore"]');
        if (button) button.disabled = !f.has("approve") || !(f.has("settings") || f.has("app"));
      }
      else if (e.target.name === "auto") this.saveAuto(e.target.checked);
    });
    root.addEventListener("input", (e) => {
      if (this.page === "together") {
        this.energyToken = null;
        const output = root.querySelector("[data-result]");
        if (output) output.textContent = "";
      }
      if (e.target.name !== "find") return;
      clearTimeout(this.typing);
      // Efter eventet kan target være skiftet til værten for shadow DOM.
      const words = e.target.value;
      this.asking = (this.asking || 0) + 1;
      this.typing = setTimeout(() => this.search(words), 250);
    });
    root.addEventListener("submit", (e) => {
      e.preventDefault();
      if (this.page === "together") this.calculateEnergy(e.target);
      else if (this.page === "assistant") this.ask();
    });
  }

  t(key, values = {}) {
    const text = (TEXT[key] || TEXT.failed)[da(this.hass) ? 0 : 1];
    return text.replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");
  }

  money(value) {
    return new Intl.NumberFormat(da(this.hass) ? "da" : (this.hass.locale && this.hass.locale.language) || "en", { style: "currency", currency: this.data.currency || "DKK", maximumFractionDigits: 0 }).format(value);
  }

  async load() {
    const version = this.version = (this.version || 0) + 1;
    try {
      const data = await this.hass.callWS({ type: "mates/hub" });
      if (version !== this.version) return;
      this.data = data;
      this.lastLoaded = new Date();
      this.offline = false;
      this.error = "";
      if (data.access) {
        this.stopPlanWatch();
        this.activeDialog?.close();
        Object.assign(this, { page: "home", accounts: null, did: null, box: null, found: null, hits: null });
      }
      if (this.page === "together") return this.loadTogether();
      if (this.page === "transfer") return this.transferData();
      if (this.page === "plans") return this.openPlan();
      if (this.page === "accounts") return this.loadAccounts();
      if (this.page === "health") return void this.check();
    } catch (err) {
      if (version !== this.version) return;
      this.offline = true;
      this.error = this.why(err);
    }
    this.draw();
  }

  why(err) {
    const code = (err && (err.code || err.message)) || "";
    return code === "no_ai" ? this.t("noAi") : TEXT[`e_${code}`] ? this.t(`e_${code}`) : this.t("failed");
  }

  send(action, data = {}) {
    return this.hass.callWS({ type: "mates/do", action, data });
  }

  row(r) {
    const when = r.when ? new Date(r.when).toLocaleTimeString(da(this.hass) ? "da" : undefined, { hour: "2-digit", minute: "2-digit" }) : "";
    const note = [when, r.note].filter(Boolean).join(" · ");
    const open = r.url || r.entity;
    const inner = `<i aria-hidden="true">${esc(r.icon)}</i><span>${esc(r.text)}${note ? `<small>${esc(note)}</small>` : ""}</span>${open ? `<b aria-hidden="true">›</b>` : ""}`;
    return open ? `<button type="button" class="row ${r.level}" data-a="open" data-v="${esc(r.id)}">${inner}</button>` : `<div class="row ${r.level}">${inner}</div>`;
  }

  layoutKey() {
    return this.hass.user?.id ? "mates.layout.v1." + this.hass.user.id : null;
  }

  readLayout() {
    const defaults = { simple: false, large: false, agenda: false, balance: false, favorites: [] };
    try {
      const key = this.layoutKey();
      const saved = key && JSON.parse(localStorage.getItem(key));
      if (Array.isArray(saved?.favorites)) return { simple: saved.simple === true, large: saved.large === true, agenda: saved.agenda === true, balance: saved.balance === true, favorites: saved.favorites };
    } catch { /* Lageret kan være blokeret. */ }
    return defaults;
  }

  learnPage() {
    const rows = [["15:00", "sampleC"], ["16:00", "sampleA"], ["16:00", "sampleB"]];
    return `<p>${this.t("examples")}</p><h3>${this.t("practice")}</h3>
      ${rows.map(([time, key]) => this.row({ text: this.t(key), icon: "📅", level: "info",
        note: this.solved && time === "16:00" ? time + " · " + this.t("overlap") : time })).join("")}
      <p role="status">${this.solved ? this.t("explain") : ""}</p>
      <button type="button" class="wide go" data-a="practice">${this.t(this.solved ? "restart" : "solution")}</button>
      <button type="button" class="wide" data-a="go" data-v="assistant">${this.t("assistant")}</button>`;
  }

  accountsPage() {
    const scope = `<p>${this.t("scope")}</p><p>${this.t("limits")}</p>`;
    if (!this.data.admin) return `<p>${this.t("e_admin")}</p>`;
    if (!this.accounts) return scope + (this.error
      ? `<button type="button" class="wide" data-a="go" data-v="accounts">${this.t("retry")}</button>`
      : `<p role="status">${this.t("loading")}</p>`);
    const status = (u) => u.mode === "guest" ? this.t("untilTime", { time: new Date(u.until * 1000).toLocaleString(da(this.hass) ? "da" : "en") }) : this.t(u.mode);
    return scope + `<p role="status">${this.accessSaved ? this.t("accessSaved") : ""}</p>`
      + (this.accounts.map((u) => {
        const name = esc(u.name);
        if (this.editing !== u.id) return `<button class="row" type="button" data-a="editAccess" data-v="${esc(u.id)}"><span>${name}<small>${esc(status(u))}</small></span><b>›</b></button>`;
        const choices = [["normal", this.t("normal")], ["count", this.t("count")], ["blocked", this.t("blocked")],
          ["1", this.t("guestHour")], ["8", this.t("guestHours", {n: 8})], ["24", this.t("guestHours", {n: 24})]];
        return `<form><label class="field">${this.t("permissionEdit")} · ${name}<select name="mode">
          <option value="" selected disabled>${esc(status(u))}</option>
          ${choices.map(([value, title]) => `<option value="${value}">${title}</option>`).join("")}</select></label>
          <button type="button" class="wide go" data-a="saveAccess" disabled>${this.t("permissionSave")}</button></form>`;
      }).join("") || `<p>${this.t("emptyUsers")}</p>`);
  }

  async loadAccounts(saved = false) {
    if (!this.data?.admin) return this.draw();
    const turn = this.accountTurn = (this.accountTurn || 0) + 1;
    this.accounts = null;
    this.editing = null;
    this.accessSaved = saved;
    this.error = "";
    this.draw();
    try {
      const result = await this.send("accounts");
      if (turn === this.accountTurn && this.page === "accounts") this.accounts = result.accounts;
    } catch (err) {
      if (turn === this.accountTurn && this.page === "accounts") this.error = this.why(err);
    }
    if (turn === this.accountTurn && this.page === "accounts") this.draw();
  }

  async saveAccess() {
    if (this.busy || !this.data.admin || !this.editing) return;
    const value = this.form().get("mode");
    if (!value) return;
    const id = this.editing, hours = Number(value);
    this.busy = true;
    const button = this.root.querySelector('[data-a="saveAccess"]');
    if (button) button.disabled = true;
    try {
      await this.send("access", hours ? { id, mode: "guest", hours } : { id, mode: value });
      if (this.page === "accounts") await this.loadAccounts(true);
    } catch (err) {
      if (this.page === "accounts") {
        this.error = this.why(err);
        this.draw();
      }
    } finally { this.busy = false; }
  }

  privacyPage() {
    const d = this.data;
    const ai = d.ais?.find((x) => x.id === d.ai) || d.ais?.[0];
    const layout = this.layout;
    const enabled = ["large", "simple", "agenda", "balance"].filter((key) => layout[key]);
    return `${d.admin ? `<button type="button" class="wide" data-a="go" data-v="accounts">${this.t("accounts")}</button>` : ""}<h3>${this.t("device")}</h3><p>${this.t("deviceHint")}</p>
      <p>${enabled.map((key) => this.t(key)).join(" · ") || this.t("standard")}</p>
      <button type="button" class="wide" data-a="go" data-v="personalize">${this.t("personalize")}</button>
      <h3>${this.t("scan")}</h3><p>${ai ? this.t("photoTo", { name: esc(ai.name) }) : this.t("noAi")}</p><p>${this.t("shortKeep")}</p>
      <h3>${this.t("backup")}</h3><p>${this.t("protect")}</p>
      ${d.can_backup ? `<button type="button" class="wide" data-a="go" data-v="backup">${this.t("backup")}</button>` : ""}
      <h3>${this.t("wall")}</h3><p>${this.t("wallHint")}</p>`;
  }

  // Lokale spørgsmål bruger kun det overblik, som allerede er hentet.
  answer(question) {
    const words = question.trim().toLowerCase().replace(/[?!.,]/g, " ");
    const d = this.data;
    const today = this.homeDate();
    const tomorrow = new Date(today + "T12:00:00Z");
    tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
    const next = tomorrow.toISOString().slice(0, 10);
    const week = d.week || [];
    const key = /\b(sparet|sparede|saved|savings)\b/.test(words) ? "saved"
      : /\b(forfaldne|forsinket|overskredet|overdue|bagud)\b/.test(words) ? "late"
      : /\b(i morgen|tomorrow)\b/.test(words) ? "tomorrow"
      : /\b(overlap|samtidig|sammenfald|conflicts|overlaps)\b/.test(words) ? "overlap"
      : /\b(haster|urgent|nu|now)\b/.test(words) ? "urgent"
      : /\b(i dag|today)\b/.test(words) ? "day" : "";
    if (!key) return `<p>${this.t("unknownQuestion")}</p>`;
    if (key === "saved") return this.savedPage();
    const byTime = new Map();
    for (const r of week) if (r.time && r.day >= today) {
      const slot = r.day + "/" + r.time;
      byTime.set(slot, (byTime.get(slot) || 0) + 1);
    }
    const selected = week.filter((r) => key === "late" ? r.day < today
      : key === "overlap" ? byTime.get(r.day + "/" + r.time) > 1
      : key === "tomorrow" ? r.day === next : key === "day" && r.day === today);
    const rows = selected.map((r) => this.row({ text: r.text, icon: r.icon, level: "info",
      note: [day(this.hass, r.day), r.time, r.app].filter(Boolean).join(" · ") }));
    if (key === "urgent" || key === "day") {
      const seen = new Set(selected.map((r) => r.app + "/" + r.text));
      for (const r of d.today) if ((r.level === "now" || (key === "day" && r.level === "today")) && !seen.has(r.app + "/" + r.text)) rows.push(this.row(r));
    }
    return `<h3>${this.t(key)}</h3>${rows.join("") || `<p>${this.t("noMatch")}</p>`}`;
  }

  assistantPage() {
    const samples = ["day", "tomorrow", "urgent", "late", "overlap", "saved"];
    return `<p>${this.t("askHint")}</p>
      <form class="ask"><label class="field">${this.t("question")}<input type="search" name="question" maxlength="160" autocomplete="off"></label>
      <button type="submit" class="wide go">${this.t("ask")}</button></form>
      <div role="status" class="answer"></div>
      <div class="tiles">${samples.map((key) => `<button type="button" data-a="ask" data-v="${key}">${this.t(key)}</button>`).join("")}</div>`;
  }

  ask(key) {
    const input = this.root.querySelector("[name=question]");
    if (!input) return;
    if (key) input.value = this.t("q_" + key);
    this.root.querySelector(".answer").innerHTML = this.answer(input.value);
  }

  phrase(danish, english) {
    return da(this.hass) ? danish : english;
  }

  introPage() {
    const t = (a,b) => this.phrase(a,b);
    const step = this.introStep || 0;
    const go = (v, label) => `<button type="button" class="wide" data-a="introStep" data-v="${v}">${label}</button>`;
    const pages = [
      `<h3>${t("Hvad kan mine apps sammen?", "How do my apps work together?")}</h3>
       <p>${t("Samspil viser dagens aftaler, opgaver og forslag fra tilsluttede apps. Forslag starter ingen maskiner.", "Together shows the day's appointments, tasks and suggestions from connected apps. Suggestions never start equipment.")}</p>
       <p>${t("Tilsluttet", "Connected")} · ${Object.values(this.data.apps || {}).map(x => esc(x.name)).join(", ") || "–"}</p>
       ${go(1, t("Prøv en fiktiv dag", "Try a fictional day"))}`,
      `<h3>${t("Demo · kun eksempler", "Demo · fictional examples only")}</h3>
       <p>${t("Prøv at krydse af. Intet gemmes.", "Try checking a step. Nothing is saved.")}</p>
       ${[["PostMate", "16:00 · "+t("Hent en pakke", "Collect a parcel")], ["MenuMate", "18:00 · "+t("Tomatsuppe", "Tomato soup")],
         ["BarMate", t("Alkoholfri hyldeblomst", "Alcohol-free elderflower")], ["RoomMate", t("Luft ud i stuen", "Air the living room")],
         ["FixMate", t("Skift en skuffeknop", "Replace a drawer knob")], ["PrintMate", t("Find modellen til knoppen", "Find the knob model")],
         ["WattMate", t("Se elprisen kl. 14", "Check the 2 pm price")]].map(([app,label]) =>
         `<label class="row"><input type="checkbox" name="sampleStep"><span>${label}<small>${app}</small></span></label>`).join("")}
       <p role="status" data-sample>0 / 7</p>
       ${go(2,t("Vælg visning", "Choose view"))}${go(0,this.t("back"))}`,
      `<h3>${t("Vælg din startskærm", "Choose your start screen")}</h3>
       <p>${t("Gælder ✨ på denne enhed. Kan ændres under Tilpas.", "Applies to ✨ on this device. Change it in Personalize.")}</p>
       <button class="wide" data-a="preset" data-v="simple">${t("Begynder · store knapper, Samspil og planer", "Beginner · large buttons, Together and plans")}</button>
       <button class="wide" data-a="preset" data-v="expert">${t("Ekspert · alle værktøjer, dagsplan og økonomi", "Expert · all tools, agenda and savings")}</button>
       ${go(1,this.t("back"))}`,
    ];
    return `<p role="status">${step+1} / 3</p>${pages[step]}`;
  }

  preset(simple) {
    const key = this.layoutKey();
    const layout = { simple, large: simple, agenda: true, balance: !simple,
      favorites: simple ? ["together", "plans", "week"] : [] };
    try {
      if (!key) throw Error();
      localStorage.setItem(key, JSON.stringify(layout));
      this.layout = layout;
      this.act("go", "home");
    } catch { this.error = this.t("storage"); this.draw(); }
  }

  async loadTogether() {
    const token = this.connectToken = {};
    this.overview = null;
    this.error = "";
    this.draw();
    try {
      const result = await this.send("connections");
      if (token !== this.connectToken || this.page !== "together" || this.data?.access) return;
      this.overview = result;
    } catch (err) {
      if (token !== this.connectToken || this.page !== "together") return;
      this.error = this.why(err);
    }
    this.draw();
  }

  matchedParts(parts, models) {
    const words = text => String(text).toLowerCase().replace(/\.(stl|3mf|obj)$/i,"").split(/[^\p{L}\p{N}]+/u).filter(w => w.length >= 4);
    const options = [...new Set(models)].slice(0,500).map(name => [name, words(name)]);
    const hits = [];
    for (const part of parts) {
      const terms = words(part);
      const found = options.find(([, tokens]) => terms.length && terms.every(w => tokens.includes(w)));
      if (found) hits.push([part, found[0]]);
    }
    return hits;
  }

  togetherPage() {
    if (!this.overview) return this.error ? `<button class="wide" data-a="go" data-v="together">${this.t("retry")}</button>` : `<p role="status">${this.t("loading")}</p>`;
    const t = (a,b) => this.phrase(a,b);
    const { mine, menu, models, parts } = this.overview;
    const apps = this.data.apps || {};
    const today = this.homeDate();
    const agenda = (this.data.week || []).filter(r => r.day === today && !(r.app === "postmate" && mine?.includes(r.text)));
    const urgent = this.data.today.filter(r => ["now","today"].includes(r.level) && !(r.app === "postmate" && mine?.includes(r.text)) && !agenda.some(a => a.app === r.app && a.text === r.text));
    const tasks = !apps.postmate ? "" : mine == null ? `<p>${t("Tilknyt din konto til en person for at se egne opgaver.", "Link your account to a person to see your tasks.")}</p>` :
      `<h3>${t("Mine opgaver senest i dag", "My tasks due by today")} · ${mine.length}</h3>${mine.map(text => this.row({ text, icon:"📌", level:"today" })).join("")}`;
    const meals = menu.map(m => `<div class="row"><span>${esc(m.dish)}<small>${esc(day(this.hass,m.day))} · ${esc(m.minutes)} min</small>
      ${apps.barmate ? `<small>${m.drinks.length ? m.drinks.map(esc).join(" · ") : t("Intet match på lager", "No stock match")}</small>` : ""}</span></div>`).join("");
    let library = [];
    try {
      const saved = JSON.parse(localStorage.getItem("mate.planner.print.models."+this.hass.user.id) || "[]");
      if (Array.isArray(saved)) library = saved.filter(x => typeof x === "string");
    } catch { /* Local models are optional. */ }
    const pairs = this.matchedParts(parts, [...library, ...models]);
    return `<h3>☀️ ${this.t("morning")} · ${esc(day(this.hass,today))}</h3>
      ${tasks}${agenda.length || urgent.length ? `<h3>${t("Hjemmet i dag","Household today")}</h3>` : ""}${this.agendaRows(agenda,false)}${urgent.map(r=>this.row(r)).join("")}
      ${!agenda.length && !urgent.length && !mine?.length ? `<p>${this.t("calm")}</p>` : ""}
      ${apps.menumate ? `<h3>🍽️ ${t("Mad og drikke", "Food and drinks")}</h3>
        ${meals || `<p>${t("Lav en madplan i MenuMate først.", "Create a meal plan in MenuMate first.")}</p>`}
        ${this.data.can_guests ? `<button class="wide" data-a="go" data-v="guests">${this.t("guests")} ›</button>` : ""}` : ""}
      ${apps.wattmate && (apps.printmate || apps.menumate) ? this.energyForm(menu) : ""}
      ${apps.fixmate && apps.printmate ? `<h3>🔩 FixMate + PrintMate</h3>
        <p>${t("Mulige navnematch fra modelbibliotek, kø og tidligere print. Tjek mål og materiale. Brug ikke til sikkerhedskritiske dele.", "Possible name matches from your library, queue and past prints. Verify dimensions and material. Avoid safety-critical parts.")}</p>
        ${pairs.map(([part, model])=>`<div class="row"><span>${esc(part)}<small>${esc(model)}</small></span>${this.appLink("printmate")}</div>`).join("") || t("Ingen navnematch.", "No name matches.")}` : ""}
      <button class="wide" data-a="go" data-v="week">📅 ${this.t("week")}</button>`;
  }

  energyForm(menu) {
    const t = (a,b) => this.phrase(a,b);
    const choices = [];
    if (this.data.apps?.menumate) {
      for (const m of menu) if (m.minutes > 0) choices.push([m.dish, m.minutes]);
      choices.push([t("Anden madlavning","Other cooking"),45]);
    }
    if (this.data.apps?.printmate) choices.push(["PrintMate",120]);
    const field = (name,label,value,step) => `<label class="field">${label}<input type="number" name="${name}" min="${step}" max="${name==="kwh"?1000:5760}" step="${step}" value="${value}" required></label>`;
    return `<h3>⚡ WattMate</h3><form data-energy>
      <label class="field">${t("Aktivitet", "Activity")}<select name="activity">${choices.map(([label,mins],i)=>`<option value="${i}" data-mins="${esc(mins)}">${esc(label)}</option>`).join("")}</select></label>
      <div class="two">${field("minutes",t("Varighed i min.", "Duration in min"),choices[0][1],1)}${field("kwh",t("Forbrug i kWh", "Use in kWh"),"",0.001)}</div>
      ${field("within",t("Færdig inden for (min.)", "Finish within (min)"),Math.max(240,choices[0][1]),1)}
      <details><summary>${t("Hvordan beregnes det?", "How is this calculated?")}</summary><p>${t("Fra nu, med jævnt forbrug, kendte priser og WattMates indstillinger. Brug apparatets driftstid. 500 W i to timer er 1 kWh. Intet startes.", "From now using constant consumption, known rates and WattMate settings. Use appliance runtime. 500 W for two hours equals 1 kWh. Nothing starts.")}</p></details>
      <button type="submit" class="wide go">${t("Foreslå starttid","Suggest start time")}</button>
      <p role="status" data-result></p></form>`;
  }

  async calculateEnergy(form) {
    const result = form.querySelector("[data-result]");
    const values = new FormData(form);
    const data = Object.fromEntries(["minutes","kwh","within"].map(k=>[k, Number(values.get(k))]));
    const t = (a,b) => this.phrase(a,b);
    if (data.within < data.minutes) {
      result.textContent = t("Fristen er kortere end varigheden.", "Deadline is shorter than duration.");
      return;
    }
    const token = this.energyToken = {};
    result.textContent = this.t("loading");
    try {
      const estimate = await this.send("energy_window",data);
      if (token !== this.energyToken) return;
      const at = v => new Date(v).toLocaleString(da(this.hass)?"da":"en-GB",{timeZone:this.hass.config?.time_zone,weekday:"short",hour:"2-digit",minute:"2-digit"});
      result.textContent = estimate?.start ? [at(estimate.start)+" – "+at(estimate.end),this.money(estimate.cost),
        Number.isFinite(estimate.now) && t("Start nu · ","Start now · ")+this.money(estimate.now)].filter(Boolean).join(" · ")
        : t("Ingen ledig tid med kendte priser. Prøv en længere frist.", "No available slot with known prices. Try a later deadline.");
    } catch (err) { if (token === this.energyToken) result.textContent = this.why(err); }
  }

  transferPage() {
    const t = (a,b) => this.phrase(a,b);
    const choices = [
      ["family.profiles",t("Familieprofiler","Family profiles")], ["layout",this.t("personalize")], ["menu.portions","MenuMate · "+t("Portioner","Portions")],
      ["print.models","PrintMate · "+t("Modeller","Models")], ["room.work","RoomMate · "+t("Arbejde","Work")],
      ["fix.projects","FixMate · "+t("Projekter","Projects")], ["fix.stock","FixMate · "+t("Lager","Stock")],
    ];
    const { remote, local, key, pending, done } = this.transfer || {};
    const preview = (title,rows) => `<details><summary>${title} · ${rows.length}</summary><ul>${rows.map(x=>`<li>${esc(x.startsWith("fav") && key==="layout" ? this.t(x.slice(3)) : key==="layout" ? this.t(x) : x)}</li>`).join("")}</ul></details>`;
    return `<p>${t("Kopiér én liste ad gangen via din konto. Automatisk synkronisering kan vælges i selve listen. Åbn listen igen efter hentning.", "Copy one list at a time through your account. Enable automatic sync in the list itself. Reopen the list after downloading.")}</p>
      <label class="field">${t("Vælg liste","Choose list")}<select name="transferKey" ${pending?"disabled":""}>
      ${choices.map(([id,label])=>`<option value="${id}" ${key===id?"selected":""}>${label}</option>`).join("")}</select></label>
      ${pending ? `<p role="status">${this.t("loading")}</p>` : `<button class="wide" data-a="refreshData">${t("Sammenlign igen","Compare again")}</button>`}
      ${remote && !pending ? preview(t("Denne enhed","This device"),local)+preview(t("Min konto","My account"),remote.rows)+
        (JSON.stringify(local)===JSON.stringify(remote.rows) ? `<p role="status">${t("Kopierne er ens","Copies match")}</p>` :
        `<button class="wide" data-a="uploadData">${t("Erstat kopien på min konto","Replace my account copy")}</button>
         ${remote.revision ? `<button class="wide" data-a="downloadData">${t("Erstat på denne enhed","Replace on this device")}</button>` : ""}`) : ""}
      ${done ? `<p role="status">${t("Gemt","Saved")}</p>` : ""}`;
  }

  async transferData(key = "layout", direction = "") {
    if (!this.layoutKey() || this.data?.access || this.privateMode || this.page !== "transfer") return;
    const prev = this.transfer;
    if (direction && (!prev?.remote || prev.pending || prev.key !== key ||
        !window.confirm(this.phrase("Erstat den valgte kopi? Dette kan ikke fortrydes.", "Replace the selected copy? This cannot be undone.")))) return;
    const state = this.transfer = { key, pending:true };
    this.error = "";
    this.draw();
    const flags = ["simple","large","agenda","balance"];
    const address = key === "layout" ? this.layoutKey() : "mate.planner."+key+"."+this.hass.user.id;
    const active = () => this.transfer === state && this.page === "transfer" && !this.data?.access && !this.privateMode;
    try {
      const raw = localStorage.getItem(address);
      const layout = key === "layout" && JSON.parse(raw || "null");
      const local = key !== "layout" ? JSON.parse(raw || "[]") : layout ?
        [...flags.filter(x=>layout[x]===true), ...layout.favorites.map(x=>"fav"+x)] : [];
      if (!Array.isArray(local) || !local.every(x=>typeof x==="string")) throw Error();
      if (direction && (raw !== prev.raw || address !== prev.address)) throw new Error("changed");
      const remote = await this.send("personal",direction==="uploadData" ? {key,rows:local,revision:prev.remote.revision} : {key});
      if (!active()) return;
      if (direction === "downloadData") {
        if (remote.revision !== prev.remote.revision || raw !== localStorage.getItem(address)) throw new Error("changed");
        const value = key !== "layout" ? remote.rows : {
          ...Object.fromEntries(flags.map(x=>[x,remote.rows.includes(x)])),
          favorites:remote.rows.filter(x=>x.startsWith("fav")).map(x=>x.slice(3)),
        };
        if (key !== "layout") localStorage.setItem(address+".previous",JSON.stringify(local));
        localStorage.setItem(address,JSON.stringify(value));
        if (key === "layout") this.layout = value;
      }
      if (direction && key !== "layout" && localStorage.getItem(address+".sync")) {
        localStorage.setItem(address+".sync",JSON.stringify(remote));
      }
      Object.assign(state,{local:direction==="downloadData"?remote.rows:local, remote, raw:localStorage.getItem(address),address,done:!!direction});
      if (direction !== "downloadData" && raw !== state.raw) {
        state.remote = null;
        this.error = this.t("e_changed");
      }
    } catch (err) {
      if (!active()) return;
      this.error = this.why(err);
    }
    state.pending = false;
    this.draw();
  }


  tools() {
    const d = this.data;
    return [
      ["intro", "👋", true], ["together", "🌤️", d.connect_tools], ["transfer", "🔄", d.connect_tools && this.layoutKey()],
      ["sleep", "🌙", d.also_night?.length || d.can_night], ["find", "🔎", d.can_find], ["scan", "📷", true],
      ["week", "📅", true], ["plans", "📋", true], ["guests", "🎉", d.can_guests], ["trip", "🧳", !d.trip],
      ["assistant", "💬", true], ["privacy", "🔏", true], ["saved", "💰", true], ["post", "🔔", d.admin], ["setup", "🚀", d.admin && d.setup.length],
      ["learn", "🎓", true], ["backup", "💾", d.can_backup], ["health", "🩺", d.alarm],
    ].filter((item) => item[2]);
  }

  personalizePage() {
    const tick = (name, checked, text) => `<label class="row"><input type="checkbox" name="${name}" ${checked ? "checked" : ""}><span>${text}</span></label>`;
    return `<form>${tick("large", this.layout.large, this.t("large"))}
      ${tick("simple", this.layout.simple, this.t("simple"))}<p>${this.t("simpleHint")}</p>
      ${tick("agenda", this.layout.agenda, this.t("agenda"))}
      ${tick("balance", this.layout.balance, this.t("balance"))}
      <p>${this.t("personal")}</p>${this.tools().map(([name, icon]) => tick(name, this.layout.favorites.includes(name), icon + " " + this.t(name))).join("")}
      <button type="button" class="wide go" data-a="apply">${this.t("apply")}</button>
      <button type="button" class="wide" data-a="reset">${this.t("reset")}</button></form>`;
  }

  shortcuts() {
    let first = false;
    try { first = this.layoutKey() && !localStorage.getItem(this.layoutKey()); } catch { /* Optional. */ }
    const tools = this.tools().filter(([name]) => !first || name !== "intro");
    const favorite = ([name]) => this.layout.favorites.includes(name);
    const group = (items) => items.length ? `<div class="tiles">${items.map(([name, icon]) =>
      `<button type="button" data-a="go" data-v="${name}" class="${name === "setup" ? "dot" : ""}"><b aria-hidden="true">${icon}</b>${this.t(name)}</button>`).join("")}</div>` : "";
    const rest = group(tools.filter((item) => !favorite(item)));
    const guide = first ? `<button type="button" class="wide go" data-a="go" data-v="intro">👋 ${this.t("intro")} · ${this.phrase("Prøv en demo", "Try a demo")}</button>` : "";
    return guide + group(tools.filter(favorite)) + (this.layout.simple && rest ? `<details><summary>${this.t("more")}</summary>${rest}</details>` : rest)
      + `<button type="button" class="wide" data-a="go" data-v="personalize">${this.t("personalize")}</button>`;
  }

  homeDate(now = new Date()) {
    const timeZone = this.hass.config?.time_zone;
    if (!timeZone) return iso(now);
    try {
      return new Intl.DateTimeFormat("sv-SE", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
    } catch { return iso(now); }
  }

  briefing() {
    const today = this.homeDate();
    const rows = this.layout.agenda ? (this.data.week || []).filter((r) => r.day === today) : [];
    const amounts = this.layout.balance ? (this.data.saved || []).filter((r) => Number.isFinite(r.month) && r.month !== 0) : [];
    const total = amounts.reduce((sum, r) => sum + r.month, 0);
    const approx = amounts.some((r) => r.guess) ? this.t("guess") + " " : "";
    const schedule = rows.map((r, i) => {
      const same = r.time && (r.time === rows[i-1]?.time || r.time === rows[i+1]?.time);
      const note = [r.time, same && this.t("overlap")].filter(Boolean).join(" · ");
      return this.row({ text: r.text, icon: r.icon, level: "info", note });
    }).join("");
    return (schedule ? `<h3>📅 ${this.t("agenda")}</h3>${schedule}` : "")
      + (amounts.length ? `<button type="button" class="wide" data-a="go" data-v="saved">💰 ${this.t("saved")} · ${this.t("savedMonth")} · ${approx}${this.money(total)}</button>` : "");
  }

  homePage(card) {
    const d = this.data;
    const mine = d.today.filter((r) => r.level === "now" || r.level === "today");
    const rest = d.today.filter((r) => !mine.includes(r));
    const night = d.part === "night" && d.can_night;
    return `${d.trip ? `<h3>🧳 ${this.t("away")}${d.trip.back ? ` ${this.t("until", { day: day(this.hass, d.trip.back) })}` : ""}</h3><button type="button" class="wide go" data-a="home">${this.t("home")}</button>` : ""}
      ${mine.map((r) => this.row(r)).join("") || `<p>✅ ${this.t("calm")}</p>`}
      ${night ? `<h3>🌙 ${this.t("before")}</h3>${d.night.map((r) => `<div class="row"><i aria-hidden="true">${esc(r.icon || "•")}</i><span>${esc(r.text)}</span></div>`).join("") || `<p>${this.t("locked")}</p>`}${d.night.length ? `<button type="button" class="wide go" data-a="shut">${this.t("shut")}</button>` : ""}` : ""}
      ${rest.length && !card ? `<h3>${this.t("also")}</h3>${rest.map((r) => this.row(r)).join("")}` : ""}
      ${this.briefing()}
      ${this.shortcuts()}`;
  }

  /** Det, der er åbent eller tændt, det, man skal huske i aften, og hvad der sker i morgen. */
  sleepPage() {
    const d = this.data;
    const row = (r, note) => `<div class="row"><i aria-hidden="true">${esc(r.icon || "•")}</i><span>${esc(r.text)}${note ? `<small>${esc(note)}</small>` : ""}</span></div>`;
    const next = new Date(this.homeDate() + "T12:00:00Z");
    next.setUTCDate(next.getUTCDate() + 1);
    const plan = d.week.filter((r) => r.day === next.toISOString().slice(0, 10));
    const left = d.night.length || d.also_night.length;
    return `${left ? "" : `<p>✅ ${this.t(d.can_night ? "locked" : "tonightDone")}</p>`}${d.night.length ? `<h3 style="margin-top:0">${this.t("before")}</h3>${d.night.map((r) => row(r)).join("")}<button type="button" class="wide go" data-a="shut">${this.t("shut")}</button>` : ""}
      ${d.also_night.length ? `<h3>${this.t("alsoNight")}</h3>${d.also_night.map((r) => row(r, r.note)).join("")}` : ""}
      <h3>📅 ${this.t("tomorrow")}</h3>${plan.map((r) => row(r, r.time)).join("") || `<p>${this.t("tomorrowNone")}</p>`}`;
  }

  reportText() {
    // Ingen fritekst fra sundhedstjekket må komme med i rapporten.
    const labels = new Map([["🧩", "appCheck"], ["🔌", "connectionCheck"], ["📱", "phoneCheck"],
      ["🔔", "messageCheck"], ["✨", "aiPick"], ["💾", "backup"], ["💽", "diskCheck"], ["📜", "logCheck"]]);
    const groups = new Map();
    for (const row of this.checked || []) {
      const key = labels.get(row.icon) || "otherCheck";
      const counts = groups.get(key) || [0, 0, 0];
      counts[row.state === "ok" ? 2 : row.state === "info" ? 1 : 0]++;
      groups.set(key, counts);
    }
    const lines = [...groups].map(([key, counts]) => this.t(key) + " · " + counts.join(" / "));
    return ["Mate · " + this.t("health"), this.t("reportKey"), ...lines].join("\n");
  }

  async copyReport() {
    const field = this.root.querySelector("[data-report]");
    const status = this.root.querySelector("[data-copy-status]");
    if (!field || !status) return;
    try {
      await navigator.clipboard.writeText(this.reportText());
      status.textContent = this.t("copied");
    } catch {
      field.focus();
      field.select();
      status.textContent = this.t("manualCopy");
    }
  }

  healthPage() {
    const d = this.data;
    if (!this.checked) return `<p class="wait" role="status">🩺 ${this.t("healthLook")}</p>`;
    const bad = this.checked.filter((r) => r.state === "bad").length;
    const mark = { ok: "✅", bad: "⚠️", info: "ℹ️" };
    return `<h3 style="margin-top:0" role="status">${bad ? `⚠️ ${this.t(bad === 1 ? "healthBad1" : "healthBad", { n: bad })}` : `✅ ${this.t("healthOk")}`}</h3>${this.checked.map((r) => `<div class="row"><i aria-hidden="true">${esc(r.icon)}</i><span>${esc(r.text)}<small>${esc(r.note)}</small></span><b aria-hidden="true">${mark[r.state]}</b></div>`).join("")}
      <button type="button" class="wide" data-a="go" data-v="health">${this.t("healthAgain")}</button>
      <details><summary>${this.t("report")}</summary><p>${this.t("reportHelp")}</p>
        <textarea readonly data-report rows="9" style="width:100%;font:inherit" aria-label="${this.t("report")}">${esc(this.reportText())}</textarea>
        <button type="button" class="wide" data-a="copyReport">${this.t("reportCopy")}</button><p role="status" data-copy-status></p></details>
      <h3>🔔 ${this.t("alarm")}</h3><p>${this.t("alarmHint")}</p><form>${this.phones(d.alarm)}</form><p role="status" class="ok"></p>`;
  }

  /** Telefonerne som felter, man kan sætte kryds i. */
  phones(chosen) {
    return this.data.phones.map((p) => `<label class="row"><input type="checkbox" name="phone" value="${esc(p)}" ${chosen.includes(p) ? "checked" : ""}><span>📱 ${esc(p.replace(/^mobile_app_/, "").replace(/_/g, " "))}</span></label>`).join("") || `<p>${this.t("noPhones")}</p>`;
  }

  async check() {
    this.checked = null;
    this.draw();
    let rows = null, error = "";
    try {
      rows = (await this.send("health")).rows;
    } catch (err) {
      error = this.why(err);
    }
    if (this.page !== "health") return;
    if (!rows) {
      this.act("go", "home", error);
      return;
    }
    this.checked = rows;
    this.draw();
  }

  async saveAlarm() {
    const phones = this.form().getAll("phone");
    await this.quietly(async () => {
      await this.send("alarm", { phones });
      this.data.alarm = phones;
    });
  }

  findPage() {
    return `<form role="search"><label class="field">${this.t("findHint")}<input name="find" type="search" enterkeyhint="search" autocomplete="off" value="${esc(this.words || "")}"></label></form><div class="found" role="status">${this.foundRows()}</div>`;
  }

  foundRows() {
    if (!this.hits || !(this.words || "").trim()) return "";
    if (!this.hits.length) return `<p>${this.t("findNone")}</p>`;
    return this.hits.map((r) => {
      const note = [r.app, r.note].filter(Boolean).join(" · ");
      const inner = `<i aria-hidden="true">${esc(r.icon)}</i><span>${esc(r.text)}<small>${esc(note)}</small></span>`;
      return r.url.startsWith("/") ? `<button type="button" class="row" data-a="visit" data-v="${esc(r.url)}">${inner}<b aria-hidden="true">›</b></button>` : `<div class="row">${inner}</div>`;
    }).join("");
  }

  async search(words) {
    this.words = words;
    const mine = (this.asking = (this.asking || 0) + 1);
    let hits = [], error = "";
    try {
      if (words.trim()) hits = (await this.send("find", { text: words })).found;
    } catch (err) {
      error = this.why(err);
    }
    if (mine !== this.asking || this.page !== "find") return; // der er skrevet mere imens
    this.hits = error ? null : hits;
    const box = this.root.querySelector(".found");
    if (box) box.innerHTML = this.foundRows();
    this.root.querySelector(".err").textContent = error;
  }

  planDates() {
    const start = new Date(this.homeDate() + "T12:00:00Z");
    return Array.from({ length: 7 }, (_, i) =>
      new Date(start.getTime() + i * 864e5).toISOString().slice(0, 10));
  }

  planKey() {
    const id = this.hass.user?.id;
    return id ? "mates.plans.v1." + id : "";
  }

  readPlan() {
    this.synced = false;
    this.progress = {};
    this.temporary = !this.planKey();
    if (this.temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(this.planKey()) || "{}");
      if (saved?.sync === true && this.data?.plan_sync) { this.synced = true; return; }
      for (const date of this.planDates()) {
        for (const [plan, config] of Object.entries(PLANS)) {
          for (const app of Object.keys(config.steps)) {
            const id = [date, plan, app].join("/");
            if (saved?.[id] === true) this.progress[id] = true;
          }
        }
      }
    } catch { this.temporary = true; }
  }

  stopPlanWatch() {
    const watch = this.planWatch;
    this.planWatch = null;
    watch?.stop?.();
  }

  async watchPlan() {
    const link = this.hass.connection;
    if (this.planWatch || !this.synced || !this.data?.plan_live || !link?.subscribeMessage ||
        this.page !== "plans" || this.privateMode || this.data.access || this.planClosed) return;
    const watch = { owner: this.planKey(), stop: null };
    this.planWatch = watch;
    const receive = (message) => {
      if (this.planWatch !== watch || this.page !== "plans" || watch.owner !== this.planKey() ||
          !this.synced || this.privateMode || this.data?.access) return;
      if (message?.restricted) {
        this.stopPlanWatch();
        this.progress = null;
        this.data = null;
        this.page = "home";
        this.draw();
        void this.load();
        return;
      }
      if (!Array.isArray(message?.steps)) return;
      if (this.planPending) {
        this.pendingSteps = message.steps;
        return;
      }
      this.progress = Object.fromEntries(message.steps.map(step => [step, true]));
      this.updatePlanRows();
    };
    try {
      const off = await link.subscribeMessage(receive, { type: "mates/plan_watch" });
      watch.stop = () => Promise.resolve().then(() => off()).catch(() => {});
      if (this.planWatch !== watch) watch.stop();
    } catch (err) {
      if (this.planWatch !== watch) return;
      if (err?.code === "restricted") receive({ restricted: true });
      else {
        this.planWatch = null;
        this.planError = this.t("liveUnavailable");
        this.draw();
      }
    }
  }

  // Keep the user's focus and open settings when a second device ticks a step.
  updatePlanRows() {
    const boxes = this.root.querySelectorAll?.('[name="planStep"]');
    if (!boxes?.length) return;
    let count = 0;
    for (const box of boxes) {
      box.checked = !!this.progress[[this.planDate, this.scenario, box.value].join("/")];
      if (box.checked) count++;
      box.closest(".planLine").hidden = !!this.onlyRemaining && box.checked;
    }
    const label = this.root.querySelector("[data-plan-count]");
    const text = this.t("planProgress", { count, total: boxes.length });
    if (label && label.textContent !== text) label.textContent = text;
    const complete = this.root.querySelector("[data-plan-done]");
    if (complete) complete.hidden = !this.onlyRemaining || count !== boxes.length;
  }


  openPlan() {
    if (this.planPending || this.privateMode || this.data?.access) return;
    if (!this.temporary) this.readPlan();
    this.planError = "";
    if (this.synced) return this.syncPlan();
    this.draw();
  }

  async syncPlan(change = {}) {
    if (this.planPending || !this.data?.plan_sync || this.data.access || this.privateMode || !this.planKey()) return;
    const owner = this.planKey();
    const enabling = !this.synced;
    if (enabling && !change.add) return;
    this.pendingSteps = null;
    this.planPending = true;
    this.planError = "";
    if (this.page === "plans") this.draw();
    try {
      const result = await this.send("plan", change);
      if (!this.data || owner !== this.planKey() || this.data?.access || this.privateMode) return;
      if (!Array.isArray(result?.steps)) throw Error();
      const progress = Object.fromEntries(result.steps.map(step => [step, true]));
      if (enabling) {
        this.synced = true;
        this.temporary = false;
        try { localStorage.setItem(owner, JSON.stringify({ sync: true })); }
        catch { this.temporary = true; }
      }
      this.progress = progress;
    } catch (err) {
      this.planError = this.t("syncFailed");
      if (err?.code === "restricted") {
        this.stopPlanWatch();
        this.progress = null;
        this.page = "home";
        this.data = null;
        await this.load();
      }
    } finally {
      this.planPending = false;
      if (this.page === "plans" && owner === this.planKey() && this.data && !this.data.access) {
        // Events can arrive while a save is in flight. Read back only on disagreement.
        const arrived = this.pendingSteps;
        this.pendingSteps = null;
        if (arrived && !this.planError && (arrived.length !== Object.keys(this.progress).length ||
            arrived.some(step => !this.progress[step]))) {
          void this.syncPlan();
        } else {
          this.draw();
          if (!this.planError) void this.watchPlan();
        }
        if (change.step) {
          const app = change.step.split("/").pop();
          this.root.querySelector(this.onlyRemaining ? '[name="onlyRemaining"]' : `[name="planStep"][value="${app}"]`)?.focus();
        }
      }
    }
  }

  disconnectPlan() {
    if (!this.synced || this.planPending) return;
    try {
      localStorage.removeItem(this.planKey());
      this.stopPlanWatch();
      this.synced = false;
      this.temporary = false;
      this.progress = {};
      this.planError = "";
    } catch { this.planError = this.t("storage"); }
    this.draw();
  }

  planControls() {
    if (!this.data.plan_sync || !this.planKey()) return "";
    const action = (key) => `<button type="button" class="wide" data-a="${key}" ${this.planPending ? "disabled" : ""}>${this.t(key)}</button>`;
    const controls = this.synced
      ? action("syncRefresh") + `<details><summary>${this.t("syncDevice")}</summary><p>${this.t("syncOffHint")}</p>${action("syncOff")}</details>`
      : `<details><summary>${this.t("syncDevice")}</summary><p>${this.t("syncHint")}</p>${action("syncEnable")}</details>`;
    return (this.planError ? `<p role="alert">${this.planError}</p>` : "") + controls;
  }


  toggleStep(app, checked) {
    if (!this.progress || this.data?.access || this.privateMode || !this.data?.apps?.[app] ||
        !Object.hasOwn(PLANS[this.scenario].steps, app) || !this.planDates().includes(this.planDate)) return;
    if (this.planPending) return;
    const step = [this.planDate, this.scenario, app].join("/");
    if (this.synced) return this.syncPlan({ step, checked });
    const previous = this.progress;
    if (!this.temporary) this.readPlan();
    if (this.synced) return this.syncPlan();
    if (this.temporary) this.progress = previous;
    if (checked) this.progress[step] = true;
    else delete this.progress[step];
    if (!this.temporary) {
      try { localStorage.setItem(this.planKey(), JSON.stringify(this.progress)); }
      catch { this.temporary = true; }
    }
    this.draw();
    this.root.querySelector(this.onlyRemaining ? '[name="onlyRemaining"]' : `[name="planStep"][value="${app}"]`)?.focus();
  }

  plansPage() {
    const apps = this.data.apps || {}, dates = this.planDates();
    const lang = da(this.hass) ? 0 : 1;
    if (!this.progress) this.readPlan();
    if (!dates.includes(this.planDate)) this.planDate = dates[0];
    const available = Object.entries(PLANS).filter(([, plan]) => Object.keys(plan.steps).some(app => apps[app]));
    if (!available.length) return `<p>${this.t("noPlanApps")}</p>`;
    if (!available.some(([id]) => id === this.scenario)) this.scenario = available[0][0];
    const steps = Object.entries(PLANS[this.scenario].steps).filter(([id]) => apps[id]);
    const done = app => this.progress[[this.planDate, this.scenario, app].join("/")];
    const choices = available.map(([key, plan]) =>
      `<option value="${key}" ${this.scenario === key ? "selected" : ""}>${plan.title[lang]}</option>`);
    const days = dates.map(date =>
      `<option value="${date}" ${this.planDate === date ? "selected" : ""}>${date === dates[0] ? this.t("day") : esc(day(this.hass, date))}</option>`);
    const checks = steps.map(([app, text]) => {
      const name = esc(apps[app].name || app);
      return `<div class="planLine" ${this.onlyRemaining && done(app) ? "hidden" : ""}><label class="row"><input type="checkbox" name="planStep" value="${app}" ${this.planPending ? "disabled" : ""} ${done(app) ? "checked" : ""}><span>${text[lang]}<small>${name}</small></span></label>${this.appLink(app)}</div>`;
    });
    const agenda = (this.data.week || []).filter(r => r.day === this.planDate);
    const count = steps.filter(([app]) => done(app)).length;
    const next = this.scenario === "evening" && this.data.can_guests ? "guests"
      : this.scenario === "away" && !this.data.trip ? "trip" : "";
    return `<label class="field">${this.t("scenario")}<select name="scenario">${choices.join("")}</select></label>
      <label class="field">${this.t("planDay")}<select name="planDate">${days.join("")}</select></label>
      <p>${this.t("planHint")}</p>
      <p role="status"><span data-plan-count>${this.t("planProgress", { count, total: steps.length })}</span> · ${this.t(this.planPending ? "syncWorking" : this.synced ? (this.temporary ? "syncSession" : "syncAccount") : this.temporary ? "planTemporary" : "planLocal")}</p>
      ${this.planControls()}
      <label class="row"><input type="checkbox" name="onlyRemaining" ${this.onlyRemaining ? "checked" : ""}><span>${this.t("onlyRemaining")}</span></label>
      <p data-plan-done ${this.onlyRemaining && count === steps.length ? "" : "hidden"}>${this.t("planComplete")}</p>
      ${checks.join("")}
      ${next && this.planDate === dates[0] ? `<button type="button" class="wide" data-a="go" data-v="${next}">${this.t(next)} ›</button>` : ""}
      <h3>${this.t("planAgenda")}</h3>
      ${this.agendaRows(agenda, false) || `<p>${this.t("noAgenda")}</p>`}`;
  }

  appLink(app) {
    const source = this.data.apps?.[app];
    if (!/^\/[a-z0-9_-]+$/i.test(source?.url || "")) return "";
    return `<button type="button" class="icon" data-a="visit" data-v="${esc(source.url)}" aria-label="${esc(this.t("planOpen", { app: source.name || app }))}">↗</button>`;
  }

  agendaRows(records, headings = true) {
    const today = this.homeDate();
    const same = simultaneous(this.data.week || []);
    let last = "";
    return records.map(r => {
      const name = r.day === today ? this.t("day") : (r.day < today ? this.t("late") + " · " : "") + day(this.hass, r.day);
      const head = !headings || r.day === last ? "" : `<h3>${esc(name)}</h3>`;
      last = r.day;
      const note = [r.time, this.data.apps?.[r.app]?.name || r.app, same(r) && this.t("crossTime")].filter(Boolean).join(" · ");
      return `${head}<div class="row"><i aria-hidden="true">${esc(r.icon)}</i><span>${esc(r.text)}<small>${esc(note)}</small></span>${this.appLink(r.app)}</div>`;
    }).join("");
  }


  weekPage() {
    const d = this.data;
    const sources = [...new Set(d.week.map(r => r.app).filter(Boolean))];
    if (!sources.includes(this.weekSource)) this.weekSource = "";
    if (sources.length < 2) this.weekClash = false;
    const same = simultaneous(d.week);
    const rows = this.agendaRows(d.week.filter(r => (!this.weekSource || r.app === this.weekSource) && (!this.weekClash || same(r))));
    const filters = sources.length > 1 ? `<label class="field">${this.t("weekFilter")}<select name="weekSource">
      <option value="">${this.t("allSources")}</option>${sources.map(app =>
        `<option value="${esc(app)}" ${this.weekSource === app ? "selected" : ""}>${esc(d.apps?.[app]?.name || app)}</option>`).join("")}</select></label>
      <label class="row"><input type="checkbox" name="weekClash" ${this.weekClash ? "checked" : ""}><span>${this.t("onlyClashes")}</span></label>` : "";
    const to = d.week_to;
    const names = [0, 1, 2, 3, 4, 5, 6].map((n) => new Date(2024, 0, 1 + n).toLocaleDateString(da(this.hass) ? "da" : (this.hass.locale && this.hass.locale.language) || "en", { weekday: "long" }));
    const pick = (name, list, on) => `<select name="${name}">${list.map((x, i) => `<option value="${i}" ${i === on ? "selected" : ""}>${esc(x)}</option>`).join("")}</select>`;
    return `${filters}${rows || `<p>${this.t(d.week.length ? "noMatchesWeek" : "weekNone")}</p>`}${to ? `<h3>🔔 ${this.t("weekSend")}</h3><p>${this.t("weekHint")}</p><form>${this.phones(to.phones)}
      <div class="two"><label class="field">${this.t("weekDay")}${pick("day", names, to.day)}</label><label class="field">${this.t("weekHour")}${pick("hour", Array.from({ length: 24 }, (_, h) => `${String(h).padStart(2, "0")}:00`), to.hour)}</label></div></form><p role="status" class="ok"></p>` : ""}`;
  }

  async saveWeek() {
    const f = this.form();
    const week = { phones: f.getAll("phone"), day: Number(f.get("day")), hour: Number(f.get("hour")) };
    await this.quietly(async () => {
      await this.send("week", week);
      this.data.week_to = week;
    });
  }

  async saveAuto(on) {
    await this.quietly(async () => {
      await this.send("auto", { on });
      this.data.auto = on;
    });
  }

  /** Gem uden at tegne siden igen, og sig, hvordan det gik. */
  async quietly(work) {
    const page = this.page, form = this.root.querySelector("form");
    const status = this.root.querySelector(".ok");
    if (status) status.textContent = this.t("saving");
    // Send ændringerne i samme rækkefølge som brugerens tryk.
    const save = this.saves = (this.saves || Promise.resolve()).catch(() => {}).then(work);
    let bad = "";
    try {
      await save;
    } catch (err) {
      bad = this.why(err);
    }
    if (this.saves !== save || this.page !== page || form !== this.root.querySelector("form")) return;
    const ok = this.root.querySelector(".ok"), err = this.root.querySelector(".err");
    if (ok) ok.textContent = bad ? "" : `✓ ${this.t("savedOk")}`;
    if (err) err.textContent = bad;
  }

  scanPage() {
    const pick = (text, cls) => `<label class="pickfile wide ${cls}">📷 ${text}<input type="file" accept="image/*"></label>`;
    if (this.busy) return `<p class="wait" role="status">✨ ${this.t("looking")}</p>`;
    const provider = this.data.ais.find((ai) => ai.id === this.data.ai) || this.data.ais[0];
    if (!this.found) return provider ? `<p>${this.t("scanHint")}</p><p>${this.t("photoTo", { name: esc(provider.name) })}</p>${pick(this.t("photo"), "go")}` : `<p>${this.t("noAi")}</p>`;
    const f = this.found;
    const known = f.kind !== "other" && f.goes[0];
    const [first, ...others] = f.goes.filter((g) => !g.missing);
    const lost = f.goes.find((g) => g.missing);
    const main = known && !lost ? first : null;
    const rest = main ? others : f.goes.filter((g) => !g.missing);
    return `<p>${this.t("itIs")}</p><h3 style="margin:0">${this.t(`k_${f.kind}`)}${f.name ? `: ${esc(f.name)}` : ""}</h3>${f.model || f.serial ? `<p>${esc([f.brand, f.model, f.serial].filter(Boolean).join(" · "))}</p>` : ""}
      ${lost ? `<p>${this.t("need", { app: esc(lost.name) })}</p>` : ""}
      ${main ? `<button type="button" class="wide go" data-a="place" data-v="${main.kind}">${this.t("put", { app: esc(main.name) })}</button>` : ""}
      ${rest.length ? `<h3>${this.t("orPut")}</h3>${rest.map((g) => `<button type="button" class="wide" data-a="place" data-v="${g.kind}">${this.t("put", { app: esc(g.name) })}</button>`).join("")}` : ""}
      ${pick(this.t("again"), "")}`;
  }

  guestsPage() {
    return `<p>${this.t("guestsHint")}</p><form><div class="two"><label class="field">${this.t("adults")}<input name="adults" type="number" inputmode="numeric" min="0" max="50" value="2"></label><label class="field">${this.t("children")}<input name="children" type="number" inputmode="numeric" min="0" max="50" value="0"></label></div>
      ${this.data.apps.postmate ? `<label class="row"><input type="checkbox" name="tidy" checked><span>${this.t("tidy")}</span></label>` : ""}</form><button type="button" class="wide go" data-a="guests" ${this.busy ? "disabled" : ""}>${this.t("go")}</button>`;
  }

  tripPage() {
    return `<p>${this.t("tripHint")}</p><form><label class="field">${this.t("backDay")}<input name="back" type="date"></label></form><button type="button" class="wide go" data-a="leave" ${this.busy ? "disabled" : ""}>${this.t("leave")}</button>`;
  }

  savedPage() {
    const rows = this.data.saved.filter((r) => r.year || r.month);
    if (!rows.length) return `<p>${this.t("savedNone")}</p>`;
    const sum = (k) => rows.reduce((n, r) => n + (r[k] || 0), 0);
    const guess = rows.some((r) => r.guess) ? `${this.t("guess")} ` : "";
    return `<div class="sum"><div>${this.t("savedMonth")}<b>${guess}${this.money(sum("month"))}</b></div><div>${this.t("savedYear")}<b>${guess}${this.money(sum("year"))}</b></div></div>
      ${rows.map((r) => `<div class="row"><i aria-hidden="true">${esc(r.icon)}</i><span>${esc(r.text)}${r.note ? `<small>${esc(r.note)}</small>` : ""}</span><b>${r.guess ? `${this.t("guess")} ` : ""}${this.money(r.year || r.month)}</b></div>`).join("")}
      ${guess ? `<p style="margin-top:10px">${this.t("guessHint")}</p>` : ""}`;
  }

  postPage() {
    const p = this.data.post;
    const option = (v, text, on) => `<option value="${esc(v)}" ${on ? "selected" : ""}>${esc(text)}</option>`;
    return `<p>${this.t("postHint")}</p><form><label class="row"><input type="checkbox" name="quiet" ${p.quiet ? "checked" : ""}><span>🌙 ${this.t("quiet")}</span></label>
      <div class="two" ${p.quiet ? "" : "hidden"}><label class="field">${this.t("from")}<input type="time" name="from" value="${esc(p.from)}"></label><label class="field">${this.t("to")}<input type="time" name="to" value="${esc(p.to)}"></label></div>
      <label class="row"><input type="checkbox" name="home" ${p.home ? "checked" : ""}><span>🏠 ${this.t("homeOnly")}</span></label>
      <label class="field">${this.t("gather")}<select name="gather">${[0, 5, 15, 30, 60].map((n) => option(n, n ? this.t("gn", { n }) : this.t("g0"), n === p.gather)).join("")}</select></label>
      ${this.data.ais.length > 1 ? `<label class="field">${this.t("aiPick")}<select name="ai">${option("", this.t("aiAuto"), !this.data.ai)}${this.data.ais.map((a) => option(a.id, a.name, a.id === this.data.ai)).join("")}</select></label>` : ""}</form><p role="status" class="ok"></p>`;
  }

  setupPage() {
    const d = this.data;
    if (!d.setup.length) return `<p>🎉 ${this.t("setupDone")}</p>`;
    const tick = (name, value, icon, text, note) => `<label class="row"><input type="checkbox" name="${esc(name)}" value="${esc(value)}" checked><i aria-hidden="true">${esc(icon)}</i><span>${esc(text)}${note ? `<small>${esc(note)}</small>` : ""}</span></label>`;
    return `<p>${this.t("setupHint")}</p><form>${d.setup.map((a) => `<h3>${esc(a.name)}</h3>${a.rows.map((r) => tick(a.app, r.id, r.icon, r.text, r.note)).join("")}`).join("")}
      ${d.post.quiet ? "" : `<h3>${this.t("post")}</h3>${tick("_quiet", "1", "🌙", this.t("calmNights"))}`}</form><button type="button" class="wide go" data-a="setup" ${this.busy ? "disabled" : ""}>${this.t("use")}</button>`;
  }

  backupPage() {
    if (this.busy) return `<p class="wait" role="status">💾 ${this.t(this.busyWith)}</p>`;
    if (!this.box) return `<p>${this.t("backupHint")}</p><button type="button" class="wide go" data-a="backup">💾 ${this.t("backupMake")}</button>${this.note ? `<p role="status" style="margin-top:10px">✓ ${esc(this.note)}</p>` : ""}
      <label class="row"><input type="checkbox" name="auto" ${this.data.auto ? "checked" : ""}><span>🔁 ${this.t("auto")}<small>${this.t("autoHint")}</small></span></label><p role="status" class="ok"></p>
      ${this.data.auto_bad ? `<p>⚠️ ${this.t("autoBad")} ${esc(this.why({ code: this.data.auto_bad }))}</p>` : ""}${this.data.auto && !this.data.kept.length && !this.data.auto_bad ? `<p>${this.t("autoNone")}</p>` : ""}
      ${this.data.kept.map((k) => { const when = (k.before ? this.phrase("Før gendannelse · ","Before restore · ") : "") + day(this.hass, k.day); return `<div class="row"><i aria-hidden="true">🗄️</i><span>${esc(when)}<small>${this.size(k.size)}</small></span><div class="pair"><button type="button" data-a="try" data-v="${esc(k.name)}" aria-label="${this.t("tryItLong", { day: esc(when) })}">${this.t("tryIt")}</button><button type="button" data-a="get" data-v="${esc(k.name)}" aria-label="${this.t("getIt", { day: esc(when) })}">⬇️</button></div></div>`; }).join("")}
      <h3>${this.t("backupUse")}</h3><label class="pickfile wide">📂 ${this.t("backupPick")}<input type="file" accept=".zip,application/zip"></label>`;
    const tick = (name, value, text, note, ok) => `<label class="row"><input type="checkbox" name="${name}" value="${esc(value)}" ${ok ? "checked" : "disabled"}><span>${esc(text)}${note ? `<small>${esc(note)}</small>` : ""}</span></label>`;
    if (!this.box.preview) return `<p role="alert">${this.t("incompatible")}</p>`;
    const works = this.box.apps.every((a) => a.state === "ok");
    return `<p role="status">${works ? "✅" : "⚠️"} ${this.t(works ? "tryOk" : "tryBad")}</p><h3>${this.t("backupUse")}</h3><p>${this.t("backupFrom", { day: day(this.hass, this.box.made.slice(0, 10)) })}</p><form>${this.box.apps.map((a) => tick("app", a.app, a.name, a.state === "ok" ? a.text : this.t(a.state === "bad" ? "backupBad" : "backupMissing"), a.state === "ok")).join("")}
      ${this.box.settings ? tick("settings", "1", this.t("post"), "", true) : ""}<p style="margin-top:12px">⚠️ ${this.t("backupWarn")}</p>
      <p>${this.phrase("Vi gemmer en kontrolleret kopi før gendannelse. Den erstatter den tidligere før-kopi.", "We save a verified copy before restoring. This replaces the previous pre-restore copy.")}</p>
      <label class="row"><input type="checkbox" name="approve"><span>${this.t("approveRestore")}</span></label></form><button type="button" class="wide go" data-a="restore" disabled>${this.t("backupGo")}</button>`;
  }

  draw() {
    if (this.data?.access) {
      const label = this.offline ? this.t("failed") : this.data.access === "count"
        ? this.t("privateCount", { n: this.data.count }) : this.t("e_restricted");
      this.root.innerHTML = `<div class="head"><h2>${this.t("title")}</h2>${this.close ? `<button class="icon" data-a="close" aria-label="${this.t("close")}">✕</button>` : ""}</div>
        <div class="box"><p role="status">🔏 ${esc(label)}</p>${this.offline ? `<button class="wide" data-a="retry">${this.t("retry")}</button>` : ""}</div>`;
      return;
    }
    if (this.privateMode) {
      const count = this.data?.today.filter((r) => ["now", "today"].includes(r.level)).length;
      const label = this.offline ? this.t("failed") : count == null ? this.t("loading") : this.t("privateCount", { n: count });
      this.root.innerHTML = `<div class="card" role="status">🔏 ${label}</div>`;
      return;
    }
    const typing = this.page === "find" && this.root.querySelector("[name=find]");
    const inside = this.offline ? `<p role="alert">${this.data ? this.t("stale") : this.error}</p>${this.lastLoaded ? `<p>${esc(this.t("refreshed", { time: this.lastLoaded.toLocaleString() }))}</p>` : ""}<button type="button" class="wide go" data-a="retry">${this.t("retry")}</button>${this.data ? this.data.today.map((r) => this.row({ ...r, url: null, entity: null })).join("") : ""}` : !this.data ? `<p role="status">${this.error || this.t("loading")}</p>` : this.did ? `<ul>${this.did.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : this[`${this.page}Page`]();
    const name = this.did ? this.t(this.nightRequested ? "requested" : "ready") : this.page === "home" ? this.t(this.data ? this.data.part : "title") : this.t(this.page);
    const back = this.page !== "home" || this.did;
    this.root.innerHTML = `<div class="head">${back ? `<button type="button" class="icon" data-a="go" data-v="home" aria-label="${this.t("back")}">‹</button>` : ""}<h2 tabindex="-1">${name}</h2>${this.close ? `<button type="button" class="icon" data-a="close" aria-label="${this.t("close")}">✕</button>` : ""}</div><div class="box${this.layout.large ? " large" : ""}">${inside}<p class="err" role="alert">${this.data && !this.offline ? this.error || "" : ""}</p></div>`;
    const field = this.page === "find" && !typing && this.root.querySelector("[name=find]");
    if (field) field.focus();
  }

  form() {
    return new FormData(this.root.querySelector("form"));
  }

  /** Gør noget, mens knappen er låst, og vis, hvad der gik galt. */
  async run(work) {
    if (this.busy) return;
    this.busy = true;
    this.error = "";
    const go = this.root.querySelector(".wide.go");
    if (go) go.disabled = true;
    try {
      await work();
    } catch (err) {
      if (this.box && err?.code === "again") {
        this.box = null;
        this.error = this.t("changed");
      } else this.error = this.why(err);
    }
    this.busy = false;
    if (this.data) this.draw();
  }

  async refresh(did) {
    this.did = did && did.length ? did : null;
    this.page = "home";
    await this.load();
  }

  size(bytes) {
    return `${new Intl.NumberFormat(da(this.hass) ? "da" : (this.hass.locale && this.hass.locale.language) || "en", { maximumFractionDigits: bytes < 1e7 ? 1 : 0 }).format(Math.max(bytes, 1e5) / 1e6)} MB`;
  }

  /** Hent en fil fra Home Assistant med et underskrevet link, som også virker i telefonens app. */
  async download(url) {
    const { path } = await this.hass.callWS({ type: "auth/sign_path", path: url, expires: 600 });
    const a = document.createElement("a");
    a.href = this.hass.hassUrl ? this.hass.hassUrl(path) : path;
    a.download = "";
    document.body.append(a);
    a.click();
    a.remove();
  }

  scan(file) {
    this.found = null;
    const job = this.run(async () => {
      const body = await shrink(file).catch(() => { throw new Error("photo"); });
      const provider = this.data.ai || this.data.ais[0]?.id;
      if (!provider) throw new Error("no_ai");
      const res = await this.hass.fetchWithAuth("/api/mates/scan", { method: "POST", body,
        headers: { "X-Mate-Provider": provider } });
      const answer = await res.json();
      if (!res.ok) throw new Error(answer.message);
      this.found = answer;
    });
    this.draw();
    return job;
  }

  /** Gør noget med en backup. Det kan tage tid, så siden siger imens, hvad der sker. */
  slow(text, work) {
    this.note = "";
    const job = this.run(work);
    this.busyWith = text;
    this.draw();
    return job;
  }

  lookIn(file) {
    return this.slow("backupLook", async () => {
      const res = await this.hass.fetchWithAuth("/api/mates/backup", { method: "POST", body: file });
      const answer = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(answer.message);
      this.box = answer;
    });
  }

  makeBackup() {
    return this.slow("backupMaking", async () => {
      const { apps, without } = await this.send("backup");
      await this.download("/api/mates/backup");
      this.note = [this.t("backupDone", { apps: apps.join(", ") }), without.length ? this.t("backupWithout", { apps: without.join(", ") }) : ""].filter(Boolean).join(" ");
    });
  }

  async savePost() {
    const f = this.form();
    const post = { quiet: f.has("quiet"), from: f.get("from"), to: f.get("to"), home: f.has("home"), gather: Number(f.get("gather")) };
    this.root.querySelector(".two").hidden = !post.quiet;
    await this.quietly(async () => {
      await this.send("post", post);
      if (f.has("ai")) await this.send("ai", { ai: f.get("ai") });
      this.data.post = { ...this.data.post, ...post };
      this.data.ai = f.get("ai") || "";
    });
  }

  act(a, v, error = "") {
    if (this.page === "plans" && !this.privateMode && !this.data?.access) {
      if (a === "syncEnable" && !this.synced) {
        const dates = this.planDates();
        const add = Object.keys(this.progress).filter(key => dates.includes(key.split("/")[0]));
        return this.syncPlan({ add });
      }
      if (a === "syncRefresh" && this.synced) return this.syncPlan();
      if (a === "syncOff") return this.disconnectPlan();
    }
    if (this.page === "intro" && a === "introStep") {
      this.introStep = Number(v);
      this.draw();
      this.root.querySelector("h2")?.focus();
      return;
    }
    if (this.page === "intro" && a === "preset") return this.preset(v === "simple");
    if (a === "refreshData") return this.transferData(this.transfer?.key);
    if (a === "uploadData" || a === "downloadData") return this.transferData(this.transfer?.key, a);
    if (a === "copyReport") return this.copyReport();
    if (a === "practice") { this.solved = !this.solved; return this.draw(); }
    if (a === "editAccess" && !this.busy) {
      this.editing = v;
      this.accessSaved = false;
      this.draw();
      this.root.querySelector('[name="mode"]')?.focus();
      return;
    }
    if (a === "saveAccess") return this.saveAccess();
    if (a === "ask") return this.ask(v);
    if (a === "retry") return this.load();
    if (a === "apply" || a === "reset") {
      const f = this.form();
      const reset = a === "reset";
      this.layout = { simple: !reset && f.has("simple"), large: !reset && f.has("large"),
        agenda: !reset && f.has("agenda"), balance: !reset && f.has("balance"),
        favorites: reset ? [] : [...this.layout.favorites.filter((key) => !this.tools().some(([name]) => name === key)),
          ...this.tools().map(([name]) => name).filter((name) => f.has(name))] };
      try {
        const key = this.layoutKey();
        if (!key) return this.act("go", "home", this.t("storage"));
        localStorage.setItem(key, JSON.stringify(this.layout));
      } catch { return this.act("go", "home", this.t("storage")); }
      return this.act("go", "home");
    }
    if (a === "close") return this.close();
    if (a === "go") {
      this.introStep = 0;
      this.transfer = null;
      this.overview = null;
      if (v !== "plans") this.stopPlanWatch();
      clearTimeout(this.typing);
      this.asking = (this.asking || 0) + 1;
      Object.assign(this, { page: v, solved: false, accounts: null, editing: null, nightRequested: false, did: null, found: null, hits: null, words: "", box: null, note: "", error });
      if (this.onpage && v !== "home") return this.onpage(v); // kortet åbner vinduet
      if (v === "together") return this.loadTogether();
      if (v === "transfer") return this.transferData();
      if (v === "plans") return this.openPlan();
      if (v === "accounts") return this.loadAccounts();
      if (v === "health") return this.check();
      return this.draw();
    }
    if (a === "open") {
      const row = this.data.today.find((r) => r.id === v);
      if (!row) return;
      if (row.url) visit(row.url);
      else (document.querySelector("home-assistant") || this.root).dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: row.entity } }));
      return this.close && this.close();
    }
    if (a === "visit") {
      visit(v);
      return this.close && this.close();
    }
    if (a === "try") return this.slow("backupLook", async () => { this.box = await this.send("try", { name: v }); });
    if (a === "get") return this.run(() => this.download(`/api/mates/backup/${v}`));
    if (a === "place") return this.run(async () => {
      const { url, did } = await this.send("place", { ...this.found, kind: v });
      this.found = null;
      if (!url) return this.refresh([did || this.t("savedOk")]);
      if (this.close) this.close();
      visit(url);
    });
    if (a === "shut") return this.run(async () => {
      await this.send("night");
      await this.refresh([this.t("shutDone")]);
      this.nightRequested = true;
    });
    if (a === "guests") return this.run(async () => {
      const f = this.form();
      const { did } = await this.send("guests", { adults: Number(f.get("adults")), children: Number(f.get("children")), tidy: f.has("tidy") });
      await this.refresh(did);
    });
    if (a === "backup") return this.makeBackup();
    if (a === "restore") {
      const f = this.form();
      if (!this.box?.preview || !f.has("approve") || !(f.has("settings") || f.has("app"))) return;
      const preview = this.box.preview;
      return this.slow("backupRestoring", async () => {
        const { did } = await this.send("restore", { preview, apps: f.getAll("app"), settings: f.has("settings") });
        this.box = null;
        await this.refresh(did);
      });
    }
    if (a === "leave") return this.run(async () => this.refresh((await this.send("trip", { on: true, back: this.form().get("back") })).did));
    if (a === "home") return this.run(async () => this.refresh((await this.send("trip", { on: false })).did));
    if (a === "setup") return this.run(async () => {
      const f = this.form();
      const picked = Object.fromEntries(this.data.setup.map((x) => [x.app, f.getAll(x.app)]));
      await this.send("setup", { picked });
      if (f.has("_quiet")) await this.send("post", { quiet: true });
      await this.refresh([this.t("savedOk")]);
    });
    return undefined;
  }
}

/** "Slettet · Fortryd" nederst på skærmen, også når et vindue er åbent. */
export function offerUndo(hass, app, key, said) {
  const say = (name) => (TEXT[name] || TEXT.failed)[da(hass) ? 0 : 1];
  document.querySelectorAll("[data-mates-undo]").forEach((old) => old.remove());
  const host = document.createElement("div");
  host.dataset.matesUndo = "";
  host.attachShadow({ mode: "open" }).innerHTML = `<style>:host { all: initial; } div { position: fixed; inset: auto 0 calc(20px + env(safe-area-inset-bottom, 0px)); margin: 0 auto; width: max-content; max-width: calc(100% - 24px); box-sizing: border-box; display: flex; align-items: center; gap: 12px; padding: 6px 8px 6px 18px; border: 0; border-radius: 16px; background: #1f2124; color: #fff; font: 16px/1.4 Roboto, system-ui, sans-serif; box-shadow: 0 6px 24px #0007; }
    button { min-height: 48px; padding: 0 16px; border: 0; border-radius: 12px; background: #ffffff24; color: #fff; font: inherit; font-weight: 600; cursor: pointer; } button:focus-visible { outline: 3px solid #fff; }</style><div popover="manual" role="status"><span>${said ? esc(said) : `🗑️ ${say("deleted")}`}</span><button type="button">↩️ ${say("undo")}</button></div>`;
  document.body.append(host);
  const bar = host.shadowRoot.querySelector("div"), button = bar.querySelector("button");
  if (bar.showPopover) bar.showPopover(); // over et åbent vindue
  let timer = 0;
  const wait = (ms) => {
    clearTimeout(timer);
    timer = setTimeout(() => host.remove(), ms);
  };
  bar.addEventListener("pointerenter", () => clearTimeout(timer));
  bar.addEventListener("pointerleave", () => wait(4000));
  button.addEventListener("click", async () => {
    button.disabled = true;
    let text;
    try {
      await hass.callWS({ type: "mates/do", action: "undo", data: { app, key } });
      text = `✓ ${say("undone")}`;
    } catch (err) {
      text = say(err && err.code === "undo" ? "e_undo" : "failed");
    }
    button.remove();
    bar.querySelector("span").textContent = text;
    wait(3000);
  });
  wait(9000);
  return host;
}

/** Åbn vinduet. `page` kan være sleep, find, week, scan, guests, trip, saved, post, setup, backup eller health. */
export function openHub(hass, page = "home") {
  const host = document.createElement("div");
  host.attachShadow({ mode: "open" }).innerHTML = `<style>${CSS}</style><dialog aria-label="${hubTitle(hass)}"></dialog>`;
  document.body.append(host);
  const dialog = host.shadowRoot.querySelector("dialog");
  const hub = new Hub(dialog, hass, () => dialog.close());
  hub.page = page;
  dialog.addEventListener("click", (e) => {
    if (e.target === dialog) dialog.close();
  });
  const refreshPlans = () => {
    if (dialog.open && hub.page === "plans" && hub.synced && !document.hidden) hub.syncPlan();
  };
  const recover = () => {
    if (!dialog.open || document.hidden || hub.busy) return;
    if (hub.offline) hub.load();
    else if (hub.page === "plans" && hub.planError) refreshPlans();
  };
  const retry = setInterval(recover, 30000);
  window.addEventListener("online", recover);
  document.addEventListener("visibilitychange", refreshPlans);
  dialog.addEventListener("close", () => {
    clearInterval(retry);
    window.removeEventListener("online", recover);
    hub.planClosed = true;
    hub.stopPlanWatch();
    document.removeEventListener("visibilitychange", refreshPlans);
    host.remove();
  });
  hub.draw();
  dialog.showModal();
  hub.load();
  return hub;
}

/** Kortet til dashboards: godmorgen, i dag og godnat på ét kort. */
class MatesCard extends HTMLElement {
  setConfig(config) {
    this.privateMode = config?.private === true;
    if (this.hub) {
      this.hub.privateMode = this.privateMode;
      this.hub.draw();
    }
  }

  getCardSize() {
    return 4;
  }

  static getStubConfig() {
    return {};
  }

  set hass(hass) {
    if (this.hub) {
      const changed = this.hub.hass.user?.id !== hass.user?.id || this.hub.hass.user?.is_admin !== hass.user?.is_admin;
      if (changed) {
        const old = this.hub;
        old.version = (old.version || 0) + 1;
        old.activeDialog?.close();
        this.mountHub(hass);
      } else this.hub.hass = hass;
      return;
    }
    this.attachShadow({ mode: "open" });
    this.mountHub(hass);
  }

  mountHub(hass) {
    this.shadowRoot.innerHTML = `<style>${CSS}.head{position:static}</style><ha-card></ha-card>`;
    this.hub = new Hub(this.shadowRoot.querySelector("ha-card"), hass, null);
    const current = this.hub;
    current.privateMode = this.privateMode;
    current.draw();
    this.hub.onpage = (page) => {
      this.hub.page = "home";
      const dialog = openHub(this.hub.hass, page);
      current.activeDialog = dialog.root;
      dialog.root.addEventListener("close", () => {
        if (this.hub !== current) return;
        current.activeDialog = null;
        this.hub.layout = this.hub.readLayout();
        this.hub.load();
      }, { once: true });
    };
    this.hub.load();
  }

  connectedCallback() {
    // Apps'ene melder ikke selv nyt hertil, så kortet spørger, mens det er på skærmen
    this.timer = setInterval(() => !document.hidden && this.hub && !this.hub.busy && !this.hub.did && this.hub.load(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this.timer);
  }
}

// Alle syv apps har filen, men kortet må kun meldes til én gang, og først når siden er klar
const ready = (left) => {
  if (!customElements.get("home-assistant") && left > 0) return void setTimeout(ready, 40, left - 1);
  if (customElements.get("mates-card")) return;
  customElements.define("mates-card", MatesCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "mates-card", name: "Mate: Hjemmet / Home", description: "Godmorgen, i dag og godnat på ét kort / Your day on one card", preview: true });
};
if (typeof customElements !== "undefined") ready(250);
