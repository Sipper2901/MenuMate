# Stemmestyring med Assist

*[English below](#english)*

Fra 0.43.0 kan I tale til MenuMate gennem Home Assistants Assist (stemme eller chat). Der skal ikke
sættes noget op, og I kan sige **flere ting på én gang**:

> Sæt mælk og kaffe på listen, vi har brugt smør, og vi spiser ude på fredag.

Home Assistant skal være sat til dansk i stemmeassistenten. Den kan slås fra under *Konfigurér →
Uge, ure og scanning*. De samme ting kan skrives på kortet under *Sig det til kokken*.

| Emne | Sig fx |
| --- | --- |
| Menuen | *Hvad skal vi have i morgen?* · *Hvad er ugens menu?* · *Hvad skal vi bruge til maden?* · *Hvornår skal vi gå i gang?* |
| Ret menuen | *Byt retten på torsdag til noget med fisk* · *Lav retten uden svampe* · *Byt mandag og tirsdag* · *Spring retten over* · *Nem aften* · *Lav dobbelt portion* |
| Hvem spiser | *Vi spiser ude på fredag* · *Vi får to voksne og et barn på lørdag* · *Emil spiser ikke med i morgen* · *Simone laver mad på onsdag* |
| Ny menu | *Lav en ny menu* · *Lav en menu til næste uge* · *Godkend menuen* · *Stop kokken* · *Vi vil gerne have pizza i næste uge* |
| Indkøb | *Sæt mælk og kaffe på listen* · *Vi mangler salt og peber* · *Fjern smør fra listen* · *Vi har købt brød* · *Hvad mangler vi?* · *Send listen til REMA* |
| Lager | *Læg 2 kg kartofler på lager* · *Læg hakket oksekød i fryseren* · *Vi har brugt mælk og smør* · *Har vi æg hjemme?* · *Hvad skal bruges snart?* |
| Andet | *Start et køkkenur på 12 minutter* · *Maden var et hit* · *Undgå koriander* · *Hvor meget har vi brugt på mad?* · *Hvad koster ugens menu?* · *Kokken, hvad kan jeg sige?* |

**Forstår Assist det ikke?** Begynd med *kokken* eller *menumate*, fx *Kokken, undgå koriander og
oliven*. Så er alt det, der kommer efter, til MenuMate. Kender MenuMate ikke formuleringen, læser jeres
AI den. Tager det mere end 20 sekunder, kommer svaret som en besked.

- *På listen* og *på lager* er altid MenuMates, også hvis I har andre lister i Home Assistant.
- Lyset og resten af huset styres i sin egen sætning. MenuMate tager kun det, der handler om maden.
- Hele listen kan ikke slettes med stemmen, så en misforståelse ikke koster noget.
- Uden Assist: handlingen `menumate.voice_command` tager en tekst og svarer med `reply`.

**Brugte I automationerne fra `assist.yaml`?** Slet dem. Så længe de er slået til, er den indbyggede
stemmestyring slået fra, så varerne ikke bliver sat på to gange.

## English

From 0.43.0 you can talk to MenuMate through Home Assistant's Assist (voice or chat). Nothing needs to be
set up, and you can say **several things at once**:

> Put milk and coffee on the list, we have used the butter, and we are eating out on Friday.

It follows the menu's language, and the voice assistant must use the same one. Start with *the chef* or
*menumate* to say anything else, e.g. *The chef, avoid coriander*. You
can also ask *What does this week's menu cost?* Things MenuMate does not recognise are
read by your AI. Turn it off under *Configure → Week, timers and scanning*.

If you used the automations from the old `assist.yaml`, delete them: while they are on, the built-in
voice control stays off.
