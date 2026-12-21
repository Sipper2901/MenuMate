# MenuMate med Assist

*[English below](#english)*

Med [`assist.yaml`](assist.yaml) kan du spørge Home Assistants Assist (stemme eller chat) om
madplanen. Filen er seks almindelige automationer med en *samtale*-udløser, så der skal ikke
installeres noget ekstra.

| Sig | Det sker |
| --- | --- |
| *Hvad skal vi have i dag?* | Dagens ret, og hvornår I skal gå i gang |
| *Hvad mangler vi?* | De første ting på indkøbslisten |
| *Vi har brugt mælken* / *Mælk er sluppet op* | Tingen tages af lageret |
| *Sæt kaffe på listen* | Kaffe kommer på indkøbslisten |
| *Nem aften* / *Vi har ikke tid i dag* | Dagens ret skiftes til noget hurtigt |
| *Godkend menuen* | Ugens menu godkendes |

**Sådan:** slå *packages* til i `configuration.yaml`, hvis det ikke er det i forvejen:

```yaml
homeassistant:
  packages: !include_dir_named packages
```

Læg `assist.yaml` i mappen `packages` (fx som `packages/menumate_assist.yaml`), og genstart. Du
kan også kopiere automationerne ind i dine egne. Hedder jeres entiteter noget andet end
`sensor.menumate_dagens_ret` og `todo.menumate_indkobsliste`, så ret dem i filen.

Sætningerne er på dansk. Skriv flere ind under `command:`, hvis I siger det anderledes.

## English

[`assist.yaml`](assist.yaml) lets Home Assistant's Assist answer questions about the meal plan.
The sentences are Danish; replace the lines under `command:` with your own (for example
*"what's for dinner"*) if Assist speaks English in your home. Put the file in your `packages`
folder as shown above and restart.
