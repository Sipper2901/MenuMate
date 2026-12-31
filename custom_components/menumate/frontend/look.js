// Udseendet: farve, stil, baggrund og tekststørrelse. Filen er ens i alle syv Mate-apps.
// Valget ligger hos brugeren i Home Assistant, så det følger med til telefon, iPad og computer.
const KEY = "mates_look";
const APPS = { barmate: "BarMate", fixmate: "FixMate", menumate: "MenuMate", postmate: "PostMate", printmate: "PrintMate", roommate: "RoomMate", wattmate: "WattMate" };
const COLORS = [["ha", "Som Home Assistant", "Like Home Assistant"], ["#8a5a00", "Rav", "Amber"], ["#b5452f", "Tegl", "Brick"], ["#b3325f", "Hindbær", "Raspberry"], ["#7a4bb0", "Viol", "Violet"], ["#3f5fa8", "Blæk", "Ink"], ["#0b6e94", "Fjord", "Fjord"], ["#2f7d6d", "Gran", "Spruce"], ["#4d7429", "Mos", "Moss"], ["#4a5560", "Skifer", "Slate"], ["#e8a317", "Sol", "Sun"]];
const STYLES = [["", "Klassisk", "Classic"], ["soft", "Blød", "Soft"], ["clean", "Enkel", "Plain"], ["glass", "Glas", "Glass"], ["bold", "Farverig", "Colourful"]];
const TONES = [["", "Som Home Assistant", "Like Home Assistant"], ["light", "Lys", "Light"], ["dark", "Mørk", "Dark"], ["black", "Helt sort", "Pure black"]];
const SIZES = [["", "Normal", "Normal"], ["1.15", "Stor", "Large"], ["1.3", "Størst", "Largest"]];
const TEXT = {
  title: ["Udseende", "Appearance"], scope: ["Gælder for", "Applies to"], only: ["Kun {app}", "Only {app}"], all: ["Alle Mate-apps", "All Mate apps"], color: ["Farve", "Colour"], own: ["Egen farve", "Your own colour"],
  style: ["Stil", "Style"], tone: ["Baggrund", "Background"], size: ["Tekst og knapper", "Text and buttons"], reset: ["Nulstil", "Reset"], done: ["Færdig", "Done"], standard: ["Appens egen", "The app's own"],
  hint: ["Du ser ændringen med det samme. Den gælder for dig på alle dine skærme.", "You see the change right away. It applies to you on all your screens."], failed: ["Kunne ikke gemmes. Prøv igen.", "Could not be saved. Try again."],
};
const PALETTE = {
  light: ["#f3f3f1", "#ffffff", "#1f2124", "#565b62", "#d9dadc", "light"],
  dark: ["#15171b", "#22252b", "#eceff3", "#adb4be", "#3a3f48", "dark"],
  black: ["#000000", "#0d0d0f", "#efefef", "#a8a8a8", "#2b2b2e", "dark"],
};
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const HEX = /^#[0-9a-f]{6}$/i;

let store = {};
let link = null; // forbindelsen, der lyttes på
const worn = new Map();

const light = (hex) => {
  const part = (i) => {
    const v = parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * part(1) + 0.7152 * part(3) + 0.0722 * part(5);
};
/** Tekst, der kan læses på farven. */
export const on = (hex) => (!HEX.test(hex) ? "var(--text-primary-color, #fff)" : 1.05 / (light(hex) + 0.05) >= 4.5 ? "#ffffff" : "#0a0a0b");
export const css = (color) => (color === "ha" ? "var(--primary-color, #03a9f4)" : HEX.test(color || "") ? color : "");

/** Farven som #rrggbb, også når den kommer fra Home Assistants tema. Tom, hvis den ikke kan læses. */
export const hex = (color) => {
  const v = color === "ha" ? getComputedStyle(document.documentElement).getPropertyValue("--primary-color").trim() : color || "";
  return HEX.test(v) ? v : "";
};
/** Gør farven lysere eller mørkere, til den kan ses på baggrunden. */
export const fit = (color, back, least = 3) => {
  const up = light(back) < 0.2;
  const part = (i, n) => Math.round(parseInt(color.slice(i, i + 2), 16) * (1 - n) + (up ? 255 : 0) * n).toString(16).padStart(2, "0");
  for (let n = 0; n <= 1; n += 0.1) {
    const c = `#${part(1, n)}${part(3, n)}${part(5, n)}`;
    const [a, b] = [light(c), light(back)].sort((x, y) => y - x);
    if ((a + 0.05) / (b + 0.05) >= least) return c;
  }
  return up ? "#ffffff" : "#000000";
};

/** Det, der gælder for appen lige nu. */
export const lookOf = (app) => ({ ...store.all, ...store[app] });

const take = (value) => {
  store = value && typeof value === "object" && !Array.isArray(value) ? value : {};
  for (const [el, dress] of worn) if (el.isConnected) dress(); else worn.delete(el);
};

function listen(hass) {
  const conn = hass && hass.connection;
  if (!conn || !conn.subscribeMessage || conn === link) return;
  link = conn;
  Promise.resolve(conn.subscribeMessage((m) => take(m && m.value), { type: "frontend/subscribe_user_data", key: KEY })).catch(() => {
    if (link === conn) link = null; // prøves igen, næste gang noget skal klædes på
  });
}

let sheet;
function accessSheet() {
  if(sheet) return sheet;
  sheet=new CSSStyleSheet();
  sheet.replaceSync(`
    :focus-visible{outline:3px solid currentColor!important;outline-offset:2px;box-shadow:0 0 0 5px #17847a!important}
    :host([data-mate-contrast]){--secondary-text-color:var(--primary-text-color)!important;--divider-color:currentColor!important}
    :host([data-mate-contrast]) :is(button,input,select,textarea,summary){outline:1px solid currentColor;outline-offset:-2px}
    :host([data-mate-contrast]) :is(small,label,p,button:not(:disabled)){opacity:1!important}
    :host([data-mate-still]) *, :host([data-mate-still]) *::before,:host([data-mate-still]) *::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
    @media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
    @media(pointer:coarse){nav button,.acts button,.page header button{min-height:44px}}
  `);
  return sheet;
}

/** Klæd et element på, nu og hver gang valget ændres. */
export function wear(el, app, hass, dress) {
  const apply = () => {
    const look = lookOf(app);
    dress(look);
    el.toggleAttribute("data-mate-contrast",look.contrast==="high");
    el.toggleAttribute("data-mate-still",look.motion==="reduce");
    const root=el.shadowRoot;
    if(root && root.adoptedStyleSheets && !root.adoptedStyleSheets.includes(accessSheet())) {
      root.adoptedStyleSheets=[...root.adoptedStyleSheets,accessSheet()];
    }
  };
  worn.set(el, apply);
  listen(hass);
  apply();
}

/** De fælles variabler: appens farve, baggrund, stil og størrelse. */
export function dress(el, look, accent) {
  const set = (name, value) => (value ? el.style.setProperty(name, value) : el.style.removeProperty(name));
  const color = css(look.color);
  set(accent, color);
  set("--on", color && on(look.color));
  const p = PALETTE[look.tone] || [];
  ["--primary-background-color", "--card-background-color", "--primary-text-color", "--secondary-text-color", "--divider-color", "color-scheme"].forEach((name, i) => set(name, p[i]));
  set("--ha-card-background", p[1]);
  set("zoom", SIZES.some(([s]) => s && s === look.size) ? look.size : "");
  if (STYLES.some(([s]) => s && s === look.style)) el.dataset.look = look.style;
  else delete el.dataset.look;
}

/** Stilene til de apps, der er bygget af rækker og kort. */
export const lookCss = (accent) => {
  const box = ".page :is(.stat, .row, .tile, .empty, .machine, .now, .chart, .card)";
  const is = (style) => `:host([data-look=${style}])`;
  return `
:host { --solid: var(--ha-card-background, var(--card-background-color, #fff)); }
dialog { background: var(--solid); }
:host([data-look]) ha-card { background: var(--card); }
${is("soft")} { --line: color-mix(in srgb, var(--primary-text-color, #222) 9%, transparent); }
${is("soft")} ${box} { border-color: transparent; border-radius: 24px; box-shadow: 0 1px 2px #0000000f, 0 10px 26px -14px #00000040; }
${is("soft")} header { border-radius: 0 0 24px 24px; }
${is("soft")} :is(.btn, .chips button, nav button) { border-radius: 999px; }
${is("soft")} .btn:not(.go) { background: color-mix(in srgb, var(${accent}) 13%, var(--solid)); border-color: transparent; }
${is("clean")} { --card: transparent; }
${is("clean")} .page { background: var(--solid); }
${is("clean")} ha-card { background: var(--solid); }
${is("clean")} ${box} { border-width: 0 0 1px; border-radius: 0; padding-left: 2px; padding-right: 2px; }
${is("clean")} header { background: var(--solid); color: var(--primary-text-color); border-bottom: 3px solid var(${accent}); }
${is("clean")} :is(.btn, nav button) { border-radius: 6px; }
${is("glass")} { --card: color-mix(in srgb, var(--solid) 62%, transparent); --line: color-mix(in srgb, var(--primary-text-color, #222) 18%, transparent); }
${is("glass")} .page { background: radial-gradient(70vmax 60vmax at 100% 0, color-mix(in srgb, var(${accent}) 46%, transparent), transparent 70%), radial-gradient(60vmax 60vmax at 0 100%, color-mix(in srgb, var(${accent}) 26%, transparent), transparent 70%), var(--primary-background-color, #f4f4f4); background-attachment: fixed; }
${is("glass")} ${box} { backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); }
${is("bold")} { --card: color-mix(in srgb, var(${accent}) 13%, var(--solid)); --line: color-mix(in srgb, var(${accent}) 32%, var(--solid)); }
${is("bold")} .page { background: color-mix(in srgb, var(${accent}) 7%, var(--primary-background-color, #f4f4f4)); }
${is("bold")} header { background: linear-gradient(100deg, var(${accent}), color-mix(in oklch, var(${accent}), #000 26%)); }
${is("bold")} ${box} { border-radius: 20px; }
`;
};

const CSS = `
:host { color: var(--primary-text-color, #1f2124); font: 16px/1.4 var(--ha-font-family-body, Roboto, system-ui, sans-serif); }
* { box-sizing: border-box; }
dialog { width: min(480px, 100%); max-width: 100%; max-height: 82%; margin: auto auto 0; padding: 0; border: 0; border-radius: 22px 22px 0 0; background: var(--card-background-color, #fff); color: inherit; box-shadow: 0 -8px 40px #0006; overflow: auto; overscroll-behavior: contain; }
dialog::backdrop { background: #0003; }
@media (min-width: 700px) { dialog { margin: auto 20px auto auto; border-radius: 22px; max-height: 92%; } }
.box { padding: 6px 18px calc(18px + env(safe-area-inset-bottom, 0px)); }
.head { position: sticky; top: 0; z-index: 1; display: flex; align-items: center; padding: 12px 18px 6px; background: inherit; }
h2 { flex: 1; margin: 0; font-size: 1.2rem; }
h3 { margin: 18px 0 8px; font-size: 1rem; }
p { margin: 0; color: var(--secondary-text-color, #565b62); font-size: .9rem; }
button, input { font: inherit; color: inherit; }
button { min-height: 44px; border: 1px solid var(--divider-color, #ccc); border-radius: 12px; background: none; padding: 6px 12px; cursor: pointer; }
:focus-visible { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
.pick { display: flex; flex-wrap: wrap; gap: 8px; }
.pick button { flex: 1 1 auto; }
[aria-pressed=true] { border-color: currentColor; box-shadow: inset 0 0 0 1px currentColor; font-weight: 600; }
.colors { display: grid; grid-template-columns: repeat(auto-fill, minmax(48px, 1fr)); gap: 8px; }
.colors > * { position: relative; display: grid; place-items: center; min-width: 0; width: 100%; height: 48px; padding: 0; border: 0; border-radius: 50%; aspect-ratio: 1; height: auto; box-shadow: inset 0 0 0 1px #0003; overflow: hidden; }
.colors [aria-pressed=true] { box-shadow: inset 0 0 0 2px var(--card-background-color, #fff), 0 0 0 3px currentColor; }
.colors .none { background: linear-gradient(135deg, transparent 47%, #c33 47% 53%, transparent 53%); border: 1px solid var(--divider-color, #ccc); }
.colors .own { background: conic-gradient(#d33, #c90, #3a3, #09a, #45c, #a3a, #d33); cursor: pointer; }
.colors input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; }
.colors .own:focus-within { outline: 3px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
.styles { display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 8px; }
.styles button { display: grid; gap: 6px; padding: 8px; text-align: center; font-size: .9rem; }
.mini { display: grid; gap: 4px; height: 56px; padding: 0 0 6px; border-radius: 8px; overflow: hidden; background: color-mix(in srgb, currentColor 9%, transparent); align-content: start; }
.mini i { height: 11px; margin: 0 6px; border-radius: 4px; background: var(--card-background-color, #fff); border: 1px solid color-mix(in srgb, currentColor 25%, transparent); }
.mini i:first-child { height: 14px; margin: 0; border: 0; border-radius: 0; background: var(--c); }
.soft i:not(:first-child) { border-color: transparent; border-radius: 8px; box-shadow: 0 2px 5px #0003; } .soft i:first-child { border-radius: 0 0 8px 8px; }
.clean { background: none; } .clean i:not(:first-child) { border-width: 0 0 1px; border-radius: 0; background: none; } .clean i:first-child { height: 11px; background: none; border-bottom: 3px solid var(--c); }
.glass { background: linear-gradient(200deg, var(--c), transparent 80%); } .glass i:not(:first-child) { background: color-mix(in srgb, var(--card-background-color, #fff) 55%, transparent); }
.bold i:not(:first-child) { background: color-mix(in srgb, var(--c) 26%, var(--card-background-color, #fff)); border-color: transparent; border-radius: 6px; }
.end { display: flex; gap: 8px; margin-top: 22px; }
.end button { flex: 1; }
.end .go { background: var(--primary-color, #03a9f4); border-color: transparent; color: var(--text-primary-color, #fff); font-weight: 600; }
`;

export const lookTitle = (hass) => TEXT.title[da(hass) ? 0 : 1];
const da = (hass) => String((hass && ((hass.locale && hass.locale.language) || hass.language)) || "en").startsWith("da");

/**
 * Vinduet, hvor man vælger. `more` er appens egne valg: [{ key, label, options: [[værdi, navn], …] }].
 * `use` siger, hvilke af de fælles valg appen kan bruge, `base`, at den har sin egen baggrund,
 * og `tones`, hvilke baggrunde den kan have.
 */
export function openLook(hass, app, { accent = "#4a5560", more = [], use = ["color", "style", "tone", "size"], base = false, tones = ["", "light", "dark", "black"] } = {}) {
  listen(hass);
  const n = da(hass) ? 0 : 1;
  const t = (key) => TEXT[key][n];
  const root = document.createElement("div");
  root.attachShadow({ mode: "open" }).innerHTML = `<style>${CSS}</style><dialog aria-label="${t("title")}"></dialog>`;
  document.body.append(root);
  const dialog = root.shadowRoot.querySelector("dialog");
  use=[...use,"contrast","motion"];
  let previous=null, pending=false, failed=false, generation=0;
  let everywhere = !store[app] || !Object.keys(store[app]).some((k) => use.includes(k)) ? !!store.all && Object.keys(store.all).length > 0 : false;
  let later = 0;
  const save = () => {
    const version=++generation;
    pending=true;
    failed=false;
    clearTimeout(later);
    later = setTimeout(async () => {
      try {
        await hass.connection.sendMessagePromise({ type: "frontend/set_user_data", key: KEY, value: store });
      } catch {
        if(version===generation) failed=true;
      }
      if(version!==generation) return;
      pending=false;
      dialog.querySelector("[role=status]").textContent=failed?t("failed"):(n?"Saved":"Gemt");
      dialog.querySelector("[data-retry]").hidden=!failed;
    }, 250);
  };
  const put = (key, value) => {
    const shared = everywhere && use.includes(key);
    const place = shared ? "all" : app;
    const next = { ...store, [place]: { ...store[place] } };
    if (value) next[place][key] = value;
    else delete next[place][key];
    if (shared) for (const a of Object.keys(APPS)) if (next[a]) { next[a] = { ...next[a] }; delete next[a][key]; }
    if (!shared && !value && next.all && next.all[key]) next[app][key] = "app"; // appens egen, selv om alle andre har fået en
    previous=store;
    take(next);
    save();
  };
  const draw = () => {
    const focus = root.shadowRoot.activeElement && root.shadowRoot.activeElement.dataset;
    const back = focus && focus.k ? [focus.k, focus.v] : null;
    const now = lookOf(app);
    const val = (k) => (now[k] === "app" ? "" : now[k] || "");
    const top = dialog.scrollTop;
    const button = (k, [v, d, e], inner = "", cls = "") => `<button type="button" class="${cls}" data-k="${k}" data-v="${esc(v)}" aria-pressed="${val(k) === v}" ${inner === null ? `aria-label="${esc(n ? e : d)}" title="${esc(n ? e : d)}"` : ""}>${inner === null ? "" : `${inner}${esc(n ? e : d)}`}</button>`;
    const shade = css(val("color")) || accent;
    const own = HEX.test(val("color")) && !COLORS.some(([c]) => c === val("color"));
    dialog.innerHTML = `<div class="head"><h2>🎨 ${t("title")}</h2></div><div class="box"><p role="status">${pending?(n?"Saving…":"Gemmer…"):failed?t("failed"):t("hint")}</p>
      <button type="button" data-retry ${failed?"":"hidden"}>${n?"Try again":"Prøv igen"}</button>
      <button type="button" data-undo ${previous?"":"disabled"}>${n?"Undo last change":"Fortryd seneste ændring"}</button>
      <h3>${t("scope")}</h3><div class="pick"><button type="button" data-all="0" aria-pressed="${!everywhere}">${t("only").replace("{app}", APPS[app])}</button><button type="button" data-all="1" aria-pressed="${everywhere}">${t("all")}</button></div>
      ${more.map((m) => `<h3>${esc(m.label)}</h3><div class="pick">${m.options.map(([v, name]) => button(m.key, [v, name, name])).join("")}</div>`).join("")}
      ${use.includes("color") ? `<h3>${t("color")}</h3><div class="colors">${button("color", ["", ...TEXT.standard], null, "none")}${COLORS.map((c) => button("color", c, null).replace("<button", `<button style="background:${css(c[0])}"`)).join("")}
        <label class="own" title="${t("own")}" aria-pressed="${own}"><input type="color" aria-label="${t("own")}" value="${HEX.test(shade) ? shade : "#4a5560"}"></label></div>` : ""}
      ${use.includes("style") ? `<h3>${t("style")}</h3><div class="styles" style="--c:${shade}">${STYLES.map((s) => button("style", s, `<span class="mini ${s[0]}" aria-hidden="true"><i></i><i></i><i></i></span>`)).join("")}</div>` : ""}
      ${use.includes("tone") ? `<h3>${t("tone")}</h3><div class="pick">${TONES.filter(([v]) => tones.includes(v)).map((s, i) => button("tone", i || !base ? s : ["", ...TEXT.standard])).join("")}</div>` : ""}
      ${use.includes("size") ? `<h3>${t("size")}</h3><div class="pick">${SIZES.map((s) => button("size", s)).join("")}</div>` : ""}
      <h3>${n?"Contrast":"Kontrast"}</h3><div class="pick">${button("contrast",["","Normal","Normal"])}${button("contrast",["high","Høj","High"])}</div>
      <h3>${n?"Motion":"Bevægelse"}</h3><div class="pick">${button("motion",["","System","System"])}${button("motion",["reduce","Reduceret","Reduced"])}</div>
      <div class="end"><button type="button" data-reset>${t("reset")}</button><button type="button" class="go" data-done>${t("done")}</button></div></div>`;
    dialog.scrollTop = top;
    if (back) [...dialog.querySelectorAll("[data-k]")].find((b) => b.dataset.k === back[0] && b.dataset.v === back[1])?.focus();
  };
  const allowClose=()=>!(pending||failed)||window.confirm(n?"Saving is not confirmed. Close anyway?":"Ændringen er ikke bekræftet gemt. Luk alligevel?");
  dialog.addEventListener("cancel",e=>{ if(!allowClose()) e.preventDefault(); });
  dialog.addEventListener("click", (e) => {
    if (e.target === dialog) return allowClose() && dialog.close();
    const b = e.target.closest("button");
    if (!b) return undefined;
    const d = b.dataset;
    if ("done" in d) return allowClose() && dialog.close();
    if ("retry" in d) { save(); draw(); return; }
    if ("undo" in d && previous) { take(previous); previous=null; save(); draw(); return; }
    if ("reset" in d) {
      const next = { ...store };
      delete next[app];
      if (everywhere) for (const k of ["all", ...Object.keys(APPS)]) delete next[k];
      else if (Object.keys(next.all || {}).length) next[app] = Object.fromEntries(Object.keys(next.all).map((k) => [k, "app"]));
      previous=store;
      take(next);
      save();
    } else if ("all" in d) everywhere = d.all === "1";
    else if (d.k) put(d.k, d.v);
    draw();
    return undefined;
  });
  dialog.addEventListener("input", (e) => {
    if (e.target.type === "color") put("color", e.target.value); // tegnes først om bagefter, ellers lukker farvevælgeren
  });
  dialog.addEventListener("change", (e) => {
    if (e.target.type === "color") draw();
  });
  dialog.addEventListener("close", () => root.remove());
  draw();
  dialog.showModal();
}

/** Følg med i noget. Siden åbner selv igen efter en genstart, og så må det gamle ikke blive meldt
 * fra: numrene begynder forfra på den nye forbindelse, og nummeret kan høre til noget helt andet.
 * Home Assistants egne sider kan af samme grund komme til at melde os fra. Så sender appen null,
 * og så følger vi bare med igen. */
export function follow(link, take, what) {
  let stop = null, over = false;
  const open = () => link.subscribeMessage((data) => {
    if (data !== null) take(data);
    else if (!over) open().catch(() => {}); // er forbindelsen væk, åbner siden selv igen bagefter
  }, what, { resubscribe: false }).then((off) => {
    const socket = link.socket;
    stop = () => (link.socket === socket ? off() : Promise.resolve());
    if (over) return stop();
  });
  return open().then(() => () => { over = true; return stop(); });
}
