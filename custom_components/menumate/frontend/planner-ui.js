const same = (left,right) => JSON.stringify(left)===JSON.stringify(right);

// A new device with conflicting data must choose a copy explicitly.
export function syncChoice(rows, base, remote) {
  if (same(rows,remote.rows)) return "equal";
  if (base.revision===undefined) {
    if (!rows.length) return "pull";
    return remote.revision===0 && !remote.rows.length ? "push" : "conflict";
  }
  if (!Array.isArray(base.rows) || remote.revision<base.revision) return "conflict";
  if (same(rows,base.rows)) return "pull";
  return remote.revision===base.revision && same(base.rows,remote.rows) ? "push" : "conflict";
}

// Native dialog keeps focus inside while the underlying card refreshes.
export function panel(hass, title, da) {
  const t = (dk, en) => da ? dk : en;
  const host = document.createElement("div");
  const root = host.attachShadow({mode:"open"});
  const node = (parent, tag, text = "") => {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  };
  node(root, "style", `
    dialog{font:1rem/1.5 system-ui;color:var(--primary-text-color,CanvasText);background:var(--card-background-color,Canvas);width:min(30rem,88vw);padding:0;border:0;border-radius:20px;max-height:88dvh;overflow:auto;overflow-wrap:anywhere;color-scheme:light dark}
    dialog::backdrop{background:#07162299}
    header{position:sticky;top:0;background:inherit;padding:.75rem 1rem;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #8886}
    h2,h3,p{margin:0}h2{font-size:1.18rem}h3{font-size:1.05rem}
    section{margin:1rem;display:grid;grid-template-columns:minmax(0,1fr);gap:.65rem}
    input,button,select{box-sizing:border-box;font:inherit;color:inherit;background:transparent;border-radius:10px;border:1px solid #888b;min-height:44px;padding:.5rem;max-width:100%}
    option{background:Canvas;color:CanvasText}
    input,select{display:block;width:100%}button{cursor:pointer;background:#16827b20;font-weight:600}
    header button{min-width:44px;margin-left:.5rem}
    output{white-space:pre-line;background:#16827b15;padding:.75rem;border-radius:10px}
    div{display:flex;align-items:center;justify-content:space-between;gap:.5rem}div button{flex:none}
  `);
  const dialog = node(root,"dialog");
  dialog.setAttribute("aria-label", title);
  const head = node(dialog,"header");
  node(head,"h2",title);
  const button = (parent,label,click) => {
    const b = node(parent,"button",label);
    b.onclick = click;
    return b;
  };
  button(head,"×",()=>dialog.close()).setAttribute("aria-label",t("Luk","Close"));
  const section = label => {
    const box = node(dialog,"section");
    node(box,"h3",label);
    return box;
  };
  const input = (box,label,value="",type="text") => {
    const field = node(node(box,"label",label),"input");
    field.type = type;
    field.value = String(value);
    if(type==="number"){field.min="0"; field.step="any"; field.max="10000000";}
    else field.maxLength=120;
    return field;
  };
  const select = (box,label,names) => {
    const list = node(node(box,"label",label),"select");
    names.forEach((name,i)=>node(list,"option",name).value=String(i));
    return list;
  };
  const live = (box,compute) => {
    const result = node(box,"output");
    const update = () => {
      result.textContent = [...box.querySelectorAll("input")].every(x=>x.value!=="" && x.validity.valid)
        ? compute() : t("Udfyld felterne med gyldige værdier.","Enter valid values in each field.");
    };
    box.addEventListener("input",update);
    update();
    return update;
  };
  // Only explicitly saved notes are persisted. Never store HA objects or camera data.
  // Store category preferences only. Advice text stays in the dialog.
  function advice(app, entries, empty) {
    const box=section(t("Forslag til dig","Suggestions for you"));
    const key=hass.user?.id && "mate.tips."+app+"."+hass.user.id;
    let settings={};
    try {
      const saved=key && JSON.parse(localStorage.getItem(key));
      if(saved && typeof saved==="object" && !Array.isArray(saved)) settings=saved;
    } catch { /* Optional on this browser. */ }
    const list=node(box,"article");
    const status=node(box,"small");
    status.setAttribute("role","status");
    function change(next) {
      settings=next;
      try {
        if(!key) throw Error();
        localStorage.setItem(key,JSON.stringify(next));
        status.textContent=t("Gemt i denne browser.","Saved in this browser.");
      } catch { status.textContent=t("Gælder kun dette vindue.","Only applied in this window."); }
      render();
      status.tabIndex=-1;
      status.focus();
    }
    function render() {
      list.replaceChildren();
      const seen=new Set();
      const rows=entries.filter(x=>x && !seen.has(x[0]) && seen.add(x[0]) && settings[x[0]]!==-1)
        .sort((a,b)=>Number(settings[b[0]]===1)-Number(settings[a[0]]===1));
      for(const [kind,title,reason] of rows.slice(0,3)) {
        const card=node(list,"article");
        card.style.marginBlock=".6rem";
        node(card,"strong",title);
        node(card,"p",reason);
        const first=settings[kind]===1;
        const pin=button(card,t("Vis først","Show first"),()=>change({...settings,[kind]:first?0:1}));
        pin.setAttribute("aria-pressed",String(first));
        if(first) pin.textContent="✓ "+pin.textContent;
        button(card,t("Skjul typen","Hide category"),()=>change({...settings,[kind]:-1}));
      }
      if(!rows.length) node(list,"p",entries.some(Boolean)?t("Forslag er skjult.","Suggestions hidden."):empty);
      if(Object.keys(settings).length) button(list,t("Nulstil forslag","Reset suggestions"),()=>change({}));
    }
    render();
    return box;
  }

  function notes(box, label, key, read = null, changed = null) {
    node(box,"p",t("Lokalt som standard. Automatisk synkronisering deler listen via din konto, mens den er åben.", "Local by default. Automatic sync shares this list through your account while open."));
    const field = read ? null : input(box,label);
    const warning = node(box,"p");
    warning.setAttribute("role","status");
    const owner = hass.user?.id;
    const id = "mate.planner."+key+"."+owner;
    const marker = id+".sync";
    const previous = id+".previous";
    let rows = [], pending = false, closed = false, generation = 0, invalid = false;
    const toggle = node(node(box,"label"),"input");
    toggle.type = "checkbox";
    node(toggle.parentNode,"span",t("Synkronisér automatisk","Sync automatically"));
    const list = node(box,"article");
    const undo = button(box,t("Fortryd seneste ændring","Undo last change"),()=>{
      try {
        const old = JSON.parse(localStorage.getItem(previous));
        if (valid(old)) save(old);
      } catch { warning.textContent=t("Kan ikke læse kopien.","Cannot read copy."); }
    });
    function render() {
      list.replaceChildren();
      rows.forEach((text,i)=>{
        const row = node(list,"div");
        node(row,"span",text);
        button(row,t("Fjern","Remove"),()=>save(rows.filter((_,j)=>i!==j)));
      });
      undo.hidden = !localStorage.getItem(previous);
      changed?.(rows);
    }
    function valid(data) {
      return Array.isArray(data) && data.every(x=>typeof x==="string" &&
        (key!=="menu.portions" || (Number(x)>0 && Number.isFinite(Number(x)))));
    }
    function unchanged() {
      return owner && hass.user?.id===owner && same(JSON.parse(localStorage.getItem(id) ?? "[]"),rows);
    }
    function replace(next) {
      localStorage.setItem(previous,JSON.stringify(rows));
      localStorage.setItem(id,JSON.stringify(next));
      rows=next;
      render();
    }
    const conflict = t("Flere ændringer. Sammenlign i ✨ → Mine data.","Conflicting changes. Compare in ✨ → My data.");
    async function sync() {
      if (closed || invalid || pending || !toggle.checked || document.hidden) return;
      const token = generation;
      const current = () => !closed && toggle.checked && token===generation && owner===hass.user?.id;
      pending=true;
      try {
        const saved = localStorage.getItem(marker);
        if (!saved) { toggle.checked=false; return; }
        const base = JSON.parse(saved);
        const request = data=>hass.callWS({type:"mates/do",action:"personal",data:{key,...data}});
        let remote = await request({});
        if (!current()) return;
        if (!unchanged() || localStorage.getItem(marker)!==saved) {
          warning.textContent=t("Åbn listen igen.","Reopen the list.");
          return;
        }
        if (!valid(remote.rows) || !Number.isSafeInteger(remote.revision)) throw Error();
        const choice = syncChoice(rows,base,remote);
        if (choice==="conflict") { warning.textContent=conflict; return; }
        if (choice==="pull") replace(remote.rows);
        if (choice==="push") {
          const sent=rows;
          remote=await request({rows:sent,revision:remote.revision});
          if (!current() || localStorage.getItem(marker)!==saved) return;
          if (!same(sent,remote.rows)) throw Error();
        }
        localStorage.setItem(marker,JSON.stringify(remote));
        warning.textContent=same(rows,remote.rows)?t("Synkroniseret","Synced"):t("Gemt lokalt","Saved locally");
      } catch (err) {
        if (current()) {
          warning.textContent=err?.code==="changed"?conflict:t("Kun lokalt. Prøver igen, mens listen er åben.","Local only. Retrying while the list is open.");
          if (err?.code==="restricted") {
            toggle.checked=false;
            warning.textContent=t("Adgang afvist","Access denied");
          }
        }
      } finally { pending=false; }
    }
    function save(next) {
      try {
        if (invalid || !valid(next) || !unchanged()) {
          warning.textContent=t("Listen er ændret. Åbn listen igen.","List changed. Reopen the list.");
          return false;
        }
        replace(next);
        warning.textContent="";
        if(field) field.value="";
        sync();
        return true;
      } catch { warning.textContent=t("Kunne ikke gemme lokalt.","Local storage unavailable."); return false; }
    }
    let raw;
    try {
      if (!owner) throw Error();
      raw=localStorage.getItem(id);
      rows=JSON.parse(raw ?? "[]");
      if (!valid(rows)) throw Error();
      toggle.checked=!!localStorage.getItem(marker);
      render();
    } catch {
      invalid=true;
      toggle.disabled=true;
      undo.hidden=true;
      warning.textContent=t("Listen kan ikke læses. Reparation gemmer den beskadigede kopi lokalt og stopper synkronisering.","Unreadable list. Repair keeps the damaged copy locally and stops sync.");
      if (owner && typeof raw==="string") button(box,t("Reparér lokal liste","Repair local list"),()=>{
        try {
          if (localStorage.getItem(id)!==raw || hass.user?.id!==owner) return;
          const old=JSON.parse(localStorage.getItem(previous)||"[]");
          localStorage.setItem(id+".damaged",raw);
          localStorage.removeItem(marker);
          localStorage.setItem(id,JSON.stringify(valid(old)?old:[]));
          dialog.close();
        } catch { warning.textContent=t("Kunne ikke reparere.","Repair failed."); }
      });
      return;
    }
    let last="", lastAt=0;
    button(box,read ? label : t("Tilføj","Add"),()=>{
      const value = read ? read() : field.value.trim();
      if(value && value===last && Date.now()-lastAt<750) return;
      if(value) {
        if(save([...rows,value])) { last=value; lastAt=Date.now(); }
      } else warning.textContent=t("Tjek felterne.","Check the fields.");
    });
    toggle.onchange=()=>{
      generation++;
      try {
        if (toggle.checked) {
          if (!localStorage.getItem(marker)) localStorage.setItem(marker,"{}");
          sync();
        } else {
          localStorage.removeItem(marker);
          warning.textContent=t("Kun lokalt. Kontokopien bevares.","Local only. Account copy kept.");
        }
      } catch { toggle.checked=false; warning.textContent=t("Tjek browserlageret.","Check browser storage."); }
    };
    const timer=setInterval(sync,30000);
    window.addEventListener("online",sync);
    document.addEventListener("visibilitychange",sync);
    dialog.addEventListener("close",()=>{
      closed=true;
      clearInterval(timer);
      window.removeEventListener("online",sync);
      document.removeEventListener("visibilitychange",sync);
    },{once:true});
    sync();
  }
  document.body.append(host);
  dialog.onclose=()=>host.remove();
  dialog.showModal();
  return {advice,node,dialog,section,button,input,select,live,notes,t};
}
