# Rigtige priser i Netto, føtex og Bilka – og madspild

*[English below](#english)*

Med en gratis nøgle fra Salling Group bruger MenuMate de rigtige priser i din egen Netto, føtex
eller Bilka og viser varer, der er sat ned på grund af kort dato.

**Alle henter deres egen nøgle.** Der følger ingen nøgle med MenuMate. Din gemmes kun i din egen
Home Assistant, sendes kun til Salling Group og vises aldrig i kortet, i loggen eller på GitHub.
Del den ikke med andre: grænsen på 100 prisopslag om dagen gælder pr. nøgle.

## Hent nøglen

1. Opret en gratis profil på [developer.sallinggroup.dev](https://developer.sallinggroup.dev).
2. Bed om adgang (*Request access*, *Production*) til disse API'er:

   | API | Bruges til |
   | --- | --- |
   | Stores | At finde din butik |
   | Recommendations | Kædens mest købte varer |
   | Products EAN | Prisen i din butik |
   | Food Waste | Madspild (kun hvis du vil have det) |

3. Opret en *Application* (type: *Backend*), og vælg de samme API'er under *Scope*.
4. Kopiér nøglen.

Sallings side kan ændre sig, så knapperne kan hedde noget lidt andet.

## Sæt den ind

1. *Indstillinger → Enheder & tjenester → MenuMate → Konfigurér → Tilbud og butikker*.
2. Skriv nøglen i *Salling-nøgle*, og tryk *Send*.
3. Kør handlingen **Tjek Netto, føtex og Bilka** (`menumate.check_salling_prices`) under
   *Udviklerværktøjer → Handlinger*. `status: ok` betyder, at det virker. Står der `key`, viser
   `errors`, hvilket API nøglen mangler adgang til.
4. Bruger den en forkert butik? Vælg din egen under *Netto, føtex og Bilka: jeres butikker*.

## Godt at vide

- **Den første menu har mest skøn.** Salling tillader kun 100 prisopslag om dagen og ikke mange
  lige efter hinanden. MenuMate henter derfor priserne stille i baggrunden, efter menuen er lavet,
  og regner så listen om. Det tager typisk 5-10 minutter. Priserne gemmes, så næste menu er hurtigere.
- Er du allerede begyndt at krydse af, ændres listen ikke af sig selv; så står der, at den kan
  regnes om.
- Har du valgt **faste butikker**, bruges priserne kun i dem. Madspild vises for alle
  Salling-butikker i nærheden.
- Kun kædens ca. 1000 mest købte varer kan findes. Resten skønnes som før.
- **Madspild** hentes hver halve time mellem kl. 7 og 22. Varen kan være udsolgt, så listen beholder
  altid den almindelige vare og pris; madspild er en bonus.
- MenuMate er ikke tilknyttet Salling Group.

## English

With a free key from Salling Group, MenuMate uses the real prices in your own Netto, føtex or Bilka
and shows items reduced because of a short date.

**Everyone gets their own key.** MenuMate does not include one. Yours is only stored in your own Home
Assistant, only sent to Salling Group, and never shown in the card, the log or on GitHub.

1. Create a free profile at [developer.sallinggroup.dev](https://developer.sallinggroup.dev).
2. Request access (*Production*) to *Stores*, *Recommendations*, *Products EAN* and, for food waste,
   *Food Waste*.
3. Create an *Application* (type *Backend*), choose the same APIs under *Scope*, and copy the key.
4. Enter it under *Settings → Devices & services → MenuMate → Configure → Offers and stores*.
5. Run the action `menumate.check_salling_prices`. `status: ok` means it works. If it says `key`,
   `errors` shows which API the key has no access to.

Salling allows only 100 price lookups a day, so prices are fetched quietly in the background after
the menu is made, and the list is then updated. Prices are saved, so the next menu is faster. If you
have chosen favourite stores, only their prices are used; food waste is shown for all nearby Salling
stores. MenuMate is not affiliated with Salling Group.
