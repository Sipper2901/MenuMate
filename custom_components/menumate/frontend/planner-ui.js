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
export function panel(hass, title, da, options={}) {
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
    *{box-sizing:border-box;min-width:0}
    [hidden]{display:none!important}
    dialog{width:min(60rem,96vw);max-width:96vw;max-height:92dvh;--edge:color-mix(in srgb,currentColor 22%,transparent);--wash:color-mix(in srgb,currentColor 5%,transparent);--accent:#116b60;scroll-padding-top:6rem}
    dialog.sample::backdrop{background:#121c24}
    dialog.large{font-size:1.24rem}
    dialog.contrast{background:#090b10;color:white;--edge:#fff;--accent:#ffe69d;color-scheme:dark}
    dialog.contrast button[aria-pressed=true]{color:#111}
    header{z-index:2;gap:.5rem;border-color:var(--edge)}
    h2{font-size:1.18em}h3{font-size:1em;display:flex;align-items:center;gap:.4rem}
    h3 button:first-child{flex:1;text-align:left;background:none;border:0;padding-inline:.15rem}
    h3 button:first-child::before{content:"＋ ";font-weight:500}h3 button[aria-expanded=true]::before{content:"− "}
    h3 button:last-child{font-size:1.2em;min-width:44px}
    main{padding:.8rem 1rem 1.5rem;display:grid;gap:.85rem}
    .grid,.fields{display:grid;gap:.8rem;align-items:start}
    .grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,21em),1fr))}
    section,details{margin:0;border:1px solid var(--edge);background:var(--wash);border-radius:18px;padding:.85rem}
    summary{cursor:pointer;min-height:44px;font-weight:700;padding:.5rem 0}
    details p+*,article strong+p{margin-block:.45rem}
    nav{display:flex;gap:.45rem;flex-wrap:wrap}
    nav:empty,.status:empty{display:none}
    button{border:1px solid var(--edge);background:var(--wash);border-radius:14px;padding:.6rem .8rem;overflow-wrap:anywhere}
    button[aria-pressed=true]{background:var(--accent);color:white}
    input,select{margin-top:.25rem;border-color:currentColor;padding:.55rem}
    input[type=checkbox]{display:inline-block;width:24px;min-height:24px;vertical-align:middle;margin-inline-end:.6rem}
    label:has(input[type=checkbox]){min-height:44px;display:flex;align-items:center}
    .fields article button{margin:.25rem .25rem .25rem 0}
    .status,.offline{padding:.6rem 1rem;background:var(--wash)}
    .offline{border-inline-start:5px solid #d88a32}
    :focus-visible{outline:3px solid currentColor;outline-offset:2px;box-shadow:0 0 0 5px var(--accent)}
    @media(max-width:480px){dialog{width:100%;max-width:100%;margin:auto auto 0;border-radius:20px 20px 0 0}main{padding:.7rem}nav button{flex:1 1 43%}section{padding:.7rem}}

  `);
  const dialog = node(root,"dialog");
  dialog.setAttribute("aria-label", title);
  const head = node(dialog,"header");
  node(head,"h2",(options.sample?"Demo · ":"")+title);
  dialog.classList.toggle("sample",!!options.sample);
  const button = (parent,label,click) => {
    const b = node(parent,"button",label);
    b.onclick = click;
    return b;
  };
  const sample=options.sample;
  const memory=new Map();
  const storage=sample ? {
    getItem:k=>memory.get(k)??null,setItem:(k,v)=>memory.set(k,v),removeItem:k=>memory.delete(k),
  } : {
    getItem:k=>localStorage.getItem(k),setItem:(k,v)=>localStorage.setItem(k,v),removeItem:k=>localStorage.removeItem(k),
  };
  const key=hass.user?.id && "mate.view."+options.app+"."+hass.user.id;
  let prefs={};
  try {
    const saved=key && JSON.parse(storage.getItem(key));
    if(saved && typeof saved==="object" && !Array.isArray(saved)) prefs=saved;
  } catch { /* The planner works without browser storage. */ }
  const favorites=new Set(Array.isArray(prefs.stars)?prefs.stars:[]);
  const status=node(dialog,"p");
  status.className="status";
  status.setAttribute("role","status");
  let notifyView=()=>{};
  function saveView() {
    try {
      if(!key) throw Error();
      storage.setItem(key,JSON.stringify({...prefs,stars:[...favorites]}));
      notifyView();
      status.textContent=sample?t("Kun i demoen","Demo only"):t("Visning gemt på denne enhed","View saved on this device");
    } catch { status.textContent=t("Kun i dette vindue. Tjek browserens lager.","This window only. Check browser storage."); }
  }
  const network=node(dialog,"p");
  network.className="offline";
  network.setAttribute("role","alert");
  function connection() {
    const offline=navigator.onLine===false || hass.connected===false || hass.connection?.connected===false;
    network.hidden=sample || !offline;
    network.textContent=network.hidden?"":t("Forbindelsen mangler. Tallene kan være gamle. Tjek netværket og genåbn vinduet.","Disconnected. Values may be old. Check your network and reopen the planner.");
  }
  connection();
  window.addEventListener("online",connection);
  window.addEventListener("offline",connection);
  const links=hass.connection;
  if(links?.addEventListener && links.removeEventListener) {
    links.addEventListener("ready",connection);
    links.addEventListener("disconnected",connection);
  }
  const drafts=new Set();
  function protect(event) {
    if(!sample && drafts.size) {
      event.preventDefault();
      event.returnValue=true;
    }
  }
  window.addEventListener("beforeunload",protect);
  dialog.addEventListener("close",()=>{
    window.removeEventListener("beforeunload",protect);
    window.removeEventListener("online",connection);
    window.removeEventListener("offline",connection);
    if(links?.addEventListener && links.removeEventListener) {
      links.removeEventListener("ready",connection);
      links.removeEventListener("disconnected",connection);
    }
  },{once:true});
  dialog.addEventListener("cancel",e=>{
    if(!sample && drafts.size && !window.confirm(t("Du har ikke gemt din indtastning på listen. Luk alligevel?","Your list entry has not been saved. Close anyway?"))) {
      e.preventDefault();
      e.stopImmediatePropagation();
    }
  });
  const close=()=>{if(dialog.dispatchEvent(new Event("cancel",{cancelable:true}))) dialog.close();};
  button(head,"×",close).setAttribute("aria-label",t("Luk","Close"));
  const body=node(dialog,"main");
  const setup=node(body,"details");
  setup.className="guide";
  setup.open=sample || !prefs.started;
  node(setup,"summary",sample?t("Demo · fiktive data","Demo · fictional data"):t("Kom i gang","Get started"));
  node(setup,"p",sample?t("Prøv værktøjerne her. Alt i demoen forsvinder, når du lukker den.","Try the tools here. Everything in the demo is discarded when you close it."):options.start?.[da?0:1]);
  node(setup,"p",options.help?.[da?0:1]);
  if(!sample && options.demo) button(setup,t("Prøv demo","Try demo"),()=>options.demo(da));
  const tools=node(body,"nav");
  tools.setAttribute("aria-label",t("Visning","View"));
  const shortcuts=node(body,"nav");
  shortcuts.setAttribute("aria-label",t("Genveje","Shortcuts"));
  const grid=node(body,"article");
  grid.className="grid";
  const blocks=[];
  let beginner=prefs.mode==="basic";
  const choose=(basic)=>{
    beginner=basic;
    prefs.mode=basic?"basic":"expert";
    prefs.started=true;
    setup.open=false;
    for(const [i,b] of blocks.entries()) expand(b,!basic || i===0 || favorites.has(b.id));
    update();
    saveView();
  };
  const basic=button(tools,t("Begynder","Beginner"),()=>choose(true));
  const expert=button(tools,t("Ekspert","Expert"),()=>choose(false));
  const large=button(tools,t("Stor tekst","Large text"),()=>{prefs.large=!prefs.large;update();saveView();});
  const contrast=button(tools,t("Høj kontrast","High contrast"),()=>{prefs.contrast=!prefs.contrast;update();saveView();});
  const hint=node(body,"small");
  body.insertBefore(hint,shortcuts);
  function expand(block,open) {
    block.body.hidden=!open;
    block.handle.setAttribute("aria-expanded",String(open));
  }
  function update() {
    dialog.classList.toggle("large",!!prefs.large);
    dialog.classList.toggle("contrast",!!prefs.contrast);
    for(const [b,on] of [[basic,beginner],[expert,!beginner],[large,!!prefs.large],[contrast,!!prefs.contrast]]) b.setAttribute("aria-pressed",String(on));
    hint.textContent=beginner?t("Åbn et afsnit ad gangen. ★ giver en genvej.","Open a section when needed. ★ adds a shortcut."):t("Alle afsnit åbner som standard. ★ giver en genvej.","All sections open by default. ★ adds a shortcut.");
    shortcuts.replaceChildren();
    for(const b of blocks) {
      const pinned=favorites.has(b.id);
      b.pin.textContent=pinned?"★":"☆";
      b.pin.setAttribute("aria-pressed",String(pinned));
      if(pinned) button(shortcuts,b.label,()=>{
        expand(b,true);
        b.handle.focus({preventScroll:true});
        b.handle.scrollIntoView({block:"start"});
      });
    }
  }
  update();
  if(!sample && key) {
    const group=node(setup,"details");
    node(group,"summary",t("Flyt eller nulstil visning","Transfer or reset view"));
    node(group,"p",t("Kun genveje, tekststørrelse, kontrast og tilstand i denne planlægger. Ingen persondata eller lister.","Only shortcuts, text size, contrast and mode in this planner. No personal data or lists."));
    const snapshot=()=>({app:options.app,version:1,mode:beginner?"basic":"expert",large:!!prefs.large,contrast:!!prefs.contrast,stars:blocks.filter(b=>favorites.has(b.id)).map(b=>b.id)});
    let previous;
    const apply=view=>{
      favorites.clear();
      for(const id of view.stars) favorites.add(id);
      prefs.large=view.large;
      prefs.contrast=view.contrast;
      choose(view.mode==="basic");
      setup.open=true;
      undo.hidden=!previous;
    };
    const remoteKey="mate.view."+options.app;
    const enabled=node(node(group,"label"),"input");
    enabled.type="checkbox";
    node(enabled.parentNode,"span",t("Synkronisér visning via min konto ved åbning","Sync view via my account on open"));
    const syncStatus=node(group,"small");
    syncStatus.setAttribute("role","status");
    let base, saving=false, serial=0, dirty=false;
    const validView=v=>v?.app===options.app && v.version===1 && ["basic","expert"].includes(v.mode) &&
      typeof v.large==="boolean" && typeof v.contrast==="boolean" && Array.isArray(v.stars) &&
      v.stars.every(id=>blocks.some(b=>b.id===id));
    const request=(type,extra={})=>hass.callWS({type:"frontend/"+type+"_user_data",key:remoteKey,...extra});
    async function exchange(initial=false) {
      if(!enabled.checked || saving)return;
      saving=true;
      const run=serial;
      try{
        const start=snapshot();
        const {value}=await request("get");
        if(run!==serial || !enabled.checked)return;
        if(value && !validView(value))throw Error();
        if((initial && !same(start,snapshot())) || (!initial && !same(value,base) && !same(value,start))){
          dirty=false;
          syncStatus.textContent=t("Ændret andetsteds. Slå synkronisering fra og til for at vælge kopi.","Changed elsewhere. Turn sync off and on to choose a copy.");
          return;
        }
        if(initial && value && !same(start,value)){
          if(!dialog.open)return;
          if(window.confirm(t("Brug kontoens visning på denne enhed? Annullér for at beholde din lokale visning uden synkronisering.","Use the account view on this device? Cancel to keep this local view without sync."))){
            previous=start;
            apply(value);
          }else{
            enabled.checked=false;
            storage.removeItem(key+".auto");
            return;
          }
        }
        base=snapshot();
        if(!same(value,base))await request("set",{value:base});
        if(run!==serial)return;
        storage.setItem(key+".auto","1");
        syncStatus.textContent=t("Visning synkroniseret","View synced");
      }catch{
        syncStatus.textContent=t("Kun lokalt. Tjek forbindelsen og prøv igen.","Local only. Check the connection and retry.");
      }finally{
        saving=false;
        if(dirty){dirty=false;exchange();}
      }
    }
    enabled.onchange=()=>{
      serial++;
      if(enabled.checked)exchange(true);
      else {
        try{storage.removeItem(key+".auto");}catch{ /* optional */ }
        syncStatus.textContent=t("Synkronisering slået fra","Sync off");
      }
    };
    notifyView=()=>{if(saving)dirty=true;else exchange();};
    try{enabled.checked=storage.getItem(key+".auto")==="1";}catch{ /* optional */ }
    if(enabled.checked)queueMicrotask(()=>exchange(true));
    button(group,t("Hent visning","Download view"),()=>{
      const a=node(group,"a");
      a.download=options.app+"-view.json";
      a.href=URL.createObjectURL(new Blob([JSON.stringify(snapshot())],{type:"application/json"}));
      a.click();
      a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    });
    const file=node(group,"input");
    file.type="file";
    file.hidden=true;
    file.accept=".json";
    button(group,t("Indlæs visning","Load view"),()=>file.click());
    file.onchange=async()=>{
      const selected=file.files[0];
      if(!selected)return;
      file.value="";
      try {
        if(selected.size>16384)throw Error();
        const view=JSON.parse(await selected.text());
        if(!validView(view)) throw Error();
        if(dialog.open && window.confirm(t("Erstat visningen i ","Replace view in ")+options.app+"?")){
          previous=snapshot();
          apply(view);
        }
      } catch { status.textContent=t("Ugyldig fil. Brug en visning fra ","Invalid file. Choose a view from ")+options.app; }
    };
    button(group,t("Nulstil visning","Reset view"),()=>{
      previous=snapshot();
      apply({stars:[],mode:"expert",large:false,contrast:false});
    });
    const undo=button(group,t("Fortryd visningsskift","Undo view change"),()=>{
      const before=previous;
      previous=null;
      apply(before);
    });
    undo.hidden=true;
  }

  const section = (label,id) => {
    const card=node(grid,"section");
    const line=node(card,"h3");
    const handle=button(line,label,()=>expand(block,content.hidden));
    const pin=button(line,"☆",()=>{
      if(favorites.has(id)) favorites.delete(id); else favorites.add(id);
      update();
      saveView();
    });
    pin.setAttribute("aria-label",t("Favorit · ","Favorite · ")+label);
    const content=node(card,"article");
    content.className="fields";
    content.id="part-"+id;
    handle.setAttribute("aria-controls",content.id);
    const block={label,id,body:content,handle,pin};
    blocks.push(block);
    expand(block,!beginner || blocks.length===1 || favorites.has(id));
    update();
    return content;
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
    result.setAttribute("aria-live","polite");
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
    const box=section(t("Forslag til dig","Suggestions for you"),"tips");
    const key=hass.user?.id && "mate.tips."+app+"."+hass.user.id;
    let settings={};
    try {
      const saved=key && JSON.parse(storage.getItem(key));
      if(saved && typeof saved==="object" && !Array.isArray(saved)) settings=saved;
    } catch { /* Optional on this browser. */ }
    const list=node(box,"article");
    const status=node(box,"small");
    status.setAttribute("role","status");
    function change(next) {
      settings=next;
      try {
        if(!key) throw Error();
        storage.setItem(key,JSON.stringify(next));
        status.textContent=sample?t("Kun i demoen","Demo only"):t("Gemt i denne browser.","Saved in this browser.");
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
    if(!sample) node(box,"p",t("Kladder gemmes i denne browser. Lokalt som standard. Automatisk synkronisering deler listen via din konto, mens den er åben.", "Drafts saved in this browser. Local by default. Automatic sync shares this list through your account while open."));
    const field = read ? null : input(box,label);
    const tracked=field?[field]:[...box.querySelectorAll("input")].filter(x=>x.type!=="checkbox");
    const defaults=tracked.map(x=>x.value);
    const edited=()=>tracked.some((x,i)=>x.value!==defaults[i])?drafts.add(box):drafts.delete(box);
    tracked.forEach(x=>x.addEventListener("input",edited));
    const warning = node(box,"p");
    warning.setAttribute("role","status");
    const owner = hass.user?.id;
    const id = "mate.planner."+key+"."+owner;
    const draftKey=id+".draft";
    const discard=button(box,t("Slet kladde","Discard draft"),()=>{
      tracked.forEach((x,i)=>{x.value=defaults[i];});
      try{storage.removeItem(draftKey);}catch{warning.textContent=t("Kunne ikke slette kladden.","Could not discard draft.");return;}
      drafts.delete(box);
      discard.hidden=true;
      tracked[0]?.dispatchEvent(new Event("input",{bubbles:true}));
    });
    discard.hidden=true;
    if(owner && !sample){
      try{
        const draft=JSON.parse(storage.getItem(draftKey));
        if(Array.isArray(draft)&&draft.length===tracked.length&&draft.every(v=>typeof v==="string")){
          tracked.forEach((x,i)=>{x.value=draft[i];});
          edited();
          tracked[0]?.dispatchEvent(new Event("input",{bubbles:true}));
          discard.hidden=false;
          warning.textContent=t("Lokal kladde gendannet. Tjek felterne.","Local draft recovered. Review fields.");
        }
      }catch{ /* optional */ }
      tracked.forEach(x=>x.addEventListener("input",()=>{
        try{
          if(drafts.has(box))storage.setItem(draftKey,JSON.stringify(tracked.map(el=>el.value)));
          else storage.removeItem(draftKey);
          discard.hidden=!drafts.has(box);
        }catch{warning.textContent=t("Kladde ikke gemt. Tjek browserlageret.","Draft not saved. Check browser storage.");}
      }));
    }
    const marker = id+".sync";
    const previous = id+".previous";
    let rows = [], pending = false, closed = false, generation = 0, invalid = false;
    const toggle = node(node(box,"label"),"input");
    toggle.type = "checkbox";
    toggle.parentNode.hidden=!!sample;
    node(toggle.parentNode,"span",t("Synkronisér automatisk","Sync automatically"));
    const list = node(box,"article");
    const undo = button(box,t("Fortryd seneste ændring","Undo last change"),()=>{
      try {
        const old = JSON.parse(storage.getItem(previous));
        if (valid(old)) save(old);
      } catch { warning.textContent=t("Kan ikke læse kopien.","Cannot read copy."); }
    });
    function render() {
      list.replaceChildren();
      if(!rows.length) node(list,"small",t("Listen er tom. Udfyld felterne ovenfor og vælg ","Empty list. Fill in the fields above and choose ")+(read?label:t("Tilføj","Add"))+".");
      rows.forEach((text,i)=>{
        const row = node(list,"div");
        node(row,"span",text);
        button(row,t("Fjern","Remove"),()=>save(rows.filter((_,j)=>i!==j)));
      });
      undo.hidden = !storage.getItem(previous);
      changed?.(rows);
    }
    function valid(data) {
      return Array.isArray(data) && data.every(x=>typeof x==="string" &&
        (key!=="menu.portions" || (Number(x)>0 && Number.isFinite(Number(x)))));
    }
    function unchanged() {
      return owner && hass.user?.id===owner && same(JSON.parse(storage.getItem(id) ?? "[]"),rows);
    }
    function replace(next) {
      storage.setItem(previous,JSON.stringify(rows));
      storage.setItem(id,JSON.stringify(next));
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
        const saved = storage.getItem(marker);
        if (!saved) { toggle.checked=false; return; }
        const base = JSON.parse(saved);
        const request = data=>hass.callWS({type:"mates/do",action:"personal",data:{key,...data}});
        let remote = await request({});
        if (!current()) return;
        if (!unchanged() || storage.getItem(marker)!==saved) {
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
          if (!current() || storage.getItem(marker)!==saved) return;
          if (!same(sent,remote.rows)) throw Error();
        }
        storage.setItem(marker,JSON.stringify(remote));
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
        warning.textContent=sample?t("Kun i demoen","Demo only"):t("Gemt på denne enhed","Saved on this device");
        sync();
        return true;
      } catch { warning.textContent=t("Kunne ikke gemme lokalt.","Local storage unavailable."); return false; }
    }
    let raw;
    try {
      if (!owner) throw Error();
      raw=storage.getItem(id);
      rows=JSON.parse(raw ?? "[]");
      if (!valid(rows)) throw Error();
      toggle.checked=!!storage.getItem(marker);
      render();
    } catch {
      invalid=true;
      toggle.disabled=true;
      undo.hidden=true;
      warning.textContent=t("Listen kan ikke læses. Reparation gemmer den beskadigede kopi lokalt og stopper synkronisering.","Unreadable list. Repair keeps the damaged copy locally and stops sync.");
      if (owner && typeof raw==="string") button(box,t("Reparér lokal liste","Repair local list"),()=>{
        try {
          if (storage.getItem(id)!==raw || hass.user?.id!==owner) return;
          const old=JSON.parse(storage.getItem(previous)||"[]");
          storage.setItem(id+".damaged",raw);
          storage.removeItem(marker);
          storage.setItem(id,JSON.stringify(valid(old)?old:[]));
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
        if(save([...rows,value])) { if(field) field.value=""; drafts.delete(box); discard.hidden=true; try{storage.removeItem(draftKey);}catch{ /* optional */ } last=value; lastAt=Date.now(); }
      } else warning.textContent=t("Tjek felterne.","Check the fields.");
    });
    toggle.onchange=()=>{
      generation++;
      try {
        if (toggle.checked) {
          if (!storage.getItem(marker)) storage.setItem(marker,"{}");
          sync();
        } else {
          storage.removeItem(marker);
          warning.textContent=t("Kun lokalt. Kontokopien bevares.","Local only. Account copy kept.");
        }
      } catch { toggle.checked=false; warning.textContent=t("Tjek browserlageret.","Check browser storage."); }
    };
    if(sample) return;
    if(!sample && owner){
      const backup=node(box,"details");
      node(backup,"summary",t("Lokal sikkerhedskopi","Local backup"));
      node(backup,"small",t("Filen indeholder listens tekst. Gem den privat. Kladder følger ikke med.","File contains list text. Keep it private. Drafts are excluded."));
      button(backup,t("Gem liste som fil","Download list"),()=>{
        const a=node(backup,"a");
        a.download=key+".json";
        a.href=URL.createObjectURL(new Blob([JSON.stringify({key,rows})],{type:"application/json"}));
        a.click();a.remove();
        setTimeout(()=>URL.revokeObjectURL(a.href),30000);
      });
      const upload=node(backup,"input");
      upload.type="file";
      upload.accept=".json";
      upload.hidden=true;
      button(backup,t("Gendan liste fra fil","Restore list"),()=>upload.click());
      upload.onchange=async()=>{
        const selected=upload.files[0];
        upload.value="";
        if(!selected)return;
        try{
          if(selected.size>1000000)throw Error();
          const copy=JSON.parse(await selected.text());
          if(copy.key!==key || !valid(copy.rows) || copy.rows.length>300 ||
              copy.rows.some(v=>!v || v.length>500))throw Error();
          if(!dialog.open || !window.confirm(t("Erstat listen og slå synkronisering fra? Antal linjer · ","Replace list and disable sync? Lines · ")+copy.rows.length))return;
          toggle.checked=false;
          toggle.onchange();
          save(copy.rows);
        }catch{warning.textContent=t("Tjek filen. Vælg en kopi af samme liste.","Check file. Choose a copy of this list.");}
      };
    }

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
  if(!sample && key){
    const family=section(t("Familieprofiler","Family profiles"),"family");
    node(family,"p",t("Valgfri profiler på tværs af Mate-appene for din bruger. Kladder gemmes i browseren.","Optional profiles across Mate apps for your account. Drafts are stored in this browser."));
    const nickname=input(family,t("Kaldenavn","Nickname"));
    const likes=input(family,t("Interesser (valgfrit)","Interests (optional)"));
    const food=input(family,t("Smag (valgfrit)","Taste (optional)"));
    notes(family,t("Gem profil","Save profile"),"family.profiles",()=>nickname.value.trim()&&[nickname,likes,food].map(x=>x.value.trim()).filter(Boolean).join(" · "));
  }
  document.body.append(host);
  dialog.onclose=()=>host.remove();
  dialog.showModal();
  return {advice,node,dialog,section,button,input,select,live,notes,t};
}
