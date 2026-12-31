import { panel } from "./planner-ui.js";
export function portion(values) {
  const samples=values.map(Number).filter(x=>Number.isFinite(x) && x>0);
  return samples.length? Math.ceil(samples.reduce((a,b)=>a+b)/samples.length):null;
}

export function kitchen(dinners,items,today) {
  const valid=dinners.filter(x=>x.date>=today && !x.skipped && !x.cooked && x.verdict!=="dislike" && !x.allergy?.length && !x.leftovers_from);
  const hits=new Set(dinners.filter(x=>x.verdict==="hit").map(x=>x.dish));
  const ranked=valid.map(m=>{
    const lines=(m.ingredients||[]).join(" ").toLowerCase();
    const matches=items.filter(i=>i.name && i.expires>=m.date && lines.includes(i.name.toLowerCase()));
    return {m,matches,liked:hits.has(m.dish)};
  }).sort((a,b)=>b.matches.length-a.matches.length || Number(b.liked)-Number(a.liked));
  const cheap=valid.filter(m=>Number.isFinite(m.estimated_cost) && m.estimated_cost>=0).sort((a,b)=>a.estimated_cost-b.estimated_cost);
  return {best:ranked[0],cheap:cheap.length>1?cheap[0]:null};
}

export function example(da) {
  const t=(dk,en)=>da?dk:en;
  const h={states:{},user:{id:"example"},config:{time_zone:"UTC"}};
  const today="2028-04-03";

  h.states.menu={attributes:{dinners:[
    {date:today,dish:t("Tomatsuppe","Tomato soup"),minutes:25,estimated_cost:46,ingredients:["4 "+t("tomater","tomatoes")],verdict:"hit"},
    {date:"2028-04-04",dish:t("Grøntsagstærte","Vegetable tart"),minutes:45,estimated_cost:68}]}};
  h.states.pantry={attributes:{items:[{name:t("Tomat","Tomato"),expires:today}]}};
  return {sample:true,_hass:h,_lang:()=>da?"da":"en",_ids:()=>({menu:"menu",pantry:"pantry"}),_todayIso:()=>today,
    _addDay:d=>new Date(Date.parse(d)+86400000).toISOString().slice(0,10),_fmtPrice:n=>n.toFixed(2)+" kr."};
}

export function openPlanner(app) {
  const h=app._hass, ids=app._ids(), today=app._todayIso();
  const {section,t,node,dialog,input,live,notes,button,advice}=panel(h,app._lang()==="da"?"Køkkenpilot":"Kitchen pilot",app._lang()==="da", {app:"MenuMate",sample:!!app.sample,start:["Lav en madplan og tilføj udløbsdatoer på lageret.","Create a meal plan and enter pantry expiry dates."],help:["Prøv et budget på 150 kr. Beløbet fordeles på de resterende middage.","Try a budget of 150 kr. It is split across the remaining dinners."],demo:danish=>openPlanner(example(danish))});
  const meals=(h.states[ids.menu]?.attributes.dinners||[]).filter(x=>x.date>=today&&!x.skipped && !x.cooked);
  const box=section(t("Madbudget","Food budget"),"box");
  const budget=input(box,t("Budget for planen (kr.)","Plan budget (kr.)"),"","number");
  const spent=input(box,t("Allerede brugt (kr.)","Already spent (kr.)"),0,"number");
  live(box,()=>{
    const left=budget.value-spent.value;
    const known=meals.filter(m=>Number.isFinite(m.estimated_cost) && !m.leftovers_from);
    const total=known.reduce((sum,m)=>sum+m.estimated_cost,0);
    const gap=total>left && left>=0 && known.length ? t(" · Kendte skøn overstiger resten med "," · Available estimates exceed remaining budget by ")+app._fmtPrice(total-left) : "";
    return left<0?t("Over budget · ","Over budget · ")+app._fmtPrice(-left): meals.length ? app._fmtPrice(left/meals.length)+t(" pr. resterende middag"," per remaining dinner")+gap:t("Ingen resterende middage.","No remaining dinners.");
  });
  const day=section(t("Brug først","Use first"),"day");
  const soon=app._addDay(app._addDay(today));
  const items=(h.states[ids.pantry]?.attributes.items||[]).filter(x=>x.expires && x.expires<=soon).sort((a,b)=>a.expires.localeCompare(b.expires));
  const dinners=h.states[ids.menu]?.attributes.dinners||[];
  const {best,cheap}=kitchen(dinners,items,today);
  const rest=meals.find(m=>m.leftovers_from && !m.allergy?.length && m.verdict!=="dislike");
  advice("menu",[
    rest && ["rest",rest.dish,t("Planlagte rester fra ","Planned leftovers from ")+rest.leftovers_from+t(". Tjek opbevaring og holdbarhed.",". Check storage and shelf life.")],
    best?.matches.length && ["pantry",best.m.dish,t("Mulige match blandt varer tæt på udløb · ","Possible near-expiry matches · ")+best.matches.map(x=>x.name).join(", ")],
    cheap && ["budget",cheap.dish,t("Laveste kendte skøn i planen · ","Lowest available plan estimate · ")+app._fmtPrice(cheap.estimated_cost)],
    best?.liked && ["taste",best.m.dish,t("Samme ret er vurderet som et hit.","This dish has a positive rating.")],
  ],t("Tilføj priser eller varer med udløbsdato.","Add prices or dated pantry items."));
  for(const item of items) {
    const match=meals.find(m=>m.date<=item.expires && m.dish?.toLowerCase().includes(item.name.toLowerCase()));
    node(day,"p",[item.expires,item.name,item.expires<today?t("Dato overskredet","Past date"):match?.dish||t("Planlæg inden datoen","Plan before date")].join(" · "));
  }
  if(!items.length) node(day,"p",t("Ingen registrerede varer tæt på udløb.","No recorded items near expiry."));
  const dates=new Set(Object.values(h.states).filter(x=>x.entity_id?.startsWith("calendar.")).map(x=>x.attributes.start_time?.slice(0,10)));
  const quick=meals.filter(m=>m.minutes>0).sort((a,b)=>a.minutes-b.minutes)[0];
  const busy=section(t("Næste aftale fra hver kalender","Next event from each calendar"),"busy");
  const clashes=meals.filter(m=>dates.has(m.date));
  for(const m of clashes) node(busy,"p",m.date+" · "+m.dish+(quick && quick.minutes<m.minutes?t(" · Hurtigere valg · "," · Faster option · ")+quick.dish+" ("+quick.minutes+" min)":""));
  if(!clashes.length) node(busy,"p",t("Ingen sammenfald i planen.","No overlap with meals."));
  const portions=section(t("Portioner spist pr. middag","Servings eaten per dinner"),"portions");
  const amount=input(portions,t("Antal","Count"),1,"number");
  amount.min="0.1";
  const tip=node(portions,"output");
  notes(portions,t("Gem måling","Save sample"),"menu.portions",()=>amount.checkValidity() && amount.value,rows=>{
    tip.textContent=t("Forslag fra gennemsnittet · ","Based on average · ")+(portion(rows)??"–");
  });
  const timers=section(t("Minuture · hold vinduet åbent","Timers · keep this dialog open"),"timers");
  const name=input(timers,t("Navn","Name"));
  const minutes=input(timers,t("Minutter","Minutes"),5,"number");
  minutes.min="0.1";
  const active=new Map();
  button(timers,t("Start","Start"),()=>{
    if(!minutes.value || !minutes.reportValidity()) return;
    const row=node(timers,"div");
    row.style.flexWrap="wrap";
    node(row,"span",name.value||t("Ur","Timer")).style.flexBasis="100%";
    const clock=node(row,"span");
    const state={end:Date.now()+minutes.value*60000, remaining:null, pause:null};
    state.pause=button(row,t("Pause","Pause"),()=>{
      const now=Date.now();
      if(state.remaining===null) {
        if(now>=state.end) return tick();
        state.remaining=state.end-now;
        state.pause.textContent=t("Fortsæt","Resume");
      } else {
        state.end=now+state.remaining;
        state.remaining=null;
        state.pause.textContent=t("Pause","Pause");
      }
      tick();
    });
    active.set(clock,state);
    button(row,t("Stop","Stop"),()=>{active.delete(clock);row.remove();});
    tick();
  });
  function tick() {
    for(const [clock,state] of active) {
      const n=Math.ceil((state.remaining ?? (state.end-Date.now()))/1000);
      if(n<=0) {state.pause.remove(); clock.setAttribute("role","alert"); active.delete(clock);}
      clock.textContent=n>0?Math.floor(n/60)+":"+String(n%60).padStart(2,"0"):t("Færdig","Done");
    }
  }
  dialog.addEventListener("cancel", event => {
    tick();
    if (active.size && !window.confirm(t(
      "Der er stadig aktive eller pausede minuture. Vil du stoppe dem og lukke køkkenpiloten?",
      "Timers are running or paused. Stop them and close the kitchen pilot?"
    ))) event.preventDefault();
  });
  const timer=setInterval(tick,500);
  dialog.addEventListener("close",()=>clearInterval(timer));
}
