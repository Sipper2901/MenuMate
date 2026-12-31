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
  button(head,"×",()=>{
    if (dialog.dispatchEvent(new Event("cancel", {cancelable:true}))) dialog.close();
  }).setAttribute("aria-label",t("Luk","Close"));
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
  function notes(box, label, key, read = null, changed = null) {
    node(box,"p",t("Gemmes i din browser. Kopiér manuelt via ✨ → Mine data.","Saved in your browser. Copy manually via ✨ → My data."));
    const field = read ? null : input(box,label);
    const warning = node(box,"p");
    warning.setAttribute("role","status");
    const id = "mate.planner."+key+"."+hass.user?.id;
    let rows = [];
    const list = node(box,"article");
    function render() {
      list.replaceChildren();
      rows.forEach((text,i)=>{
        const row = node(list,"div");
        node(row,"span",text);
        button(row,t("Fjern","Remove"),()=>save(rows.filter((_,j)=>i!==j)));
      });
      changed?.(rows);
    }
    function save(next) {
      try {
        if(!hass.user?.id) throw Error();
        const current = JSON.parse(localStorage.getItem(id) || "[]");
        if (JSON.stringify(current) !== JSON.stringify(rows)) {
          warning.textContent=t("Listen er ændret. Åbn listen igen.","List changed. Reopen the list.");
          return;
        }
        localStorage.setItem(id,JSON.stringify(next));
        rows=next;
        warning.textContent="";
        if(field) field.value="";
        render();
      } catch { warning.textContent=t("Kunne ikke gemme lokalt.","Local storage unavailable."); }
    }
    try {
      const data = hass.user?.id && JSON.parse(localStorage.getItem(id)||"[]");
      if(Array.isArray(data) && data.every(x=>typeof x==="string")) rows=data;
    } catch { warning.textContent=t("Kan ikke læse listen.","Cannot read list."); }
    render();
    button(box,read ? label : t("Tilføj","Add"),()=>{
      const value = read ? read() : field.value.trim();
      if(value) save([...rows,value]);
      else warning.textContent=t("Tjek felterne.","Check the fields.");
    });
  }
  document.body.append(host);
  dialog.onclose=()=>host.remove();
  dialog.showModal();
  return {node,dialog,section,button,input,select,live,notes,t};
}
