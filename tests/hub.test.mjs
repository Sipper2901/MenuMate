import test from "node:test";
import assert from "node:assert/strict";
globalThis.HTMLElement = class {};
const { Hub } = await import("../custom_components/menumate/frontend/hub.js");
const root = () => ({ addEventListener() {}, querySelector() { return null; } });
const make = (id = "one") => new Hub(root(), { language: "da", user: { id } }, null);
const sample = { today: [], part: "day", setup: [], can_find: true };
test("Favoritter følger brugeren og giver ingen ekstra rettigheder", () => {
  const values = new Map();
  Object.defineProperty(globalThis, "localStorage", { configurable: true, value: {
    getItem: key => values.get(key), setItem: (key, value) => values.set(key, value),
  } });
  const hub = make();
  hub.data = { ...sample, admin: true };
  hub.form = () => new Set(["large", "simple", "post", "week"]);
  hub.act("apply");
  const next = make();
  next.data = sample;
  next.draw();
  assert.match(next.root.innerHTML, /box large/);
  assert.match(next.root.innerHTML, /data-v="week".*<details>/s);
  assert.doesNotMatch(next.root.innerHTML, /data-v="post"/);
  assert.deepEqual(make("two").layout.favorites, []);
  hub.act("reset");
  assert.deepEqual(make().layout.favorites, []);
  values.set(hub.layoutKey(), "{");
  assert.equal(make().layout.large, false);
});
test("Afbrudt forbindelse skjuler handlinger indtil nyt svar", async () => {
  const hub = make();
  hub.data = sample;
  hub.hass.callWS = async () => { throw new Error("offline"); };
  await hub.load();
  assert.match(hub.root.innerHTML, /data-a="retry"/);
  assert.doesNotMatch(hub.root.innerHTML, /data-v="trip"/);
  hub.hass.callWS = async () => sample;
  await hub.act("retry");
  assert.match(hub.root.innerHTML, /data-v="trip"/);
  assert.doesNotMatch(hub.root.innerHTML, /data-a="retry"/);
});
test("Godnat lover ikke at dørene er låst", async () => {
  const hub = make();
  hub.data = sample;
  hub.hass.callWS = async ({type}) => type === "mates/hub" ? sample : {};
  await hub.act("shut");
  assert.match(hub.root.innerHTML, /Anmodning sendt/);
  assert.doesNotMatch(hub.root.innerHTML, /dørene er låst/);
});
test("Dagens plan følger hjemmets dato og markerer samtidige tider og skøn", () => {
  const hub = make();
  hub.hass.config = { time_zone: "Europe/Copenhagen" };
  assert.equal(hub.homeDate(new Date("2026-03-29T22:30:00Z")), "2026-03-30");
  const day = hub.homeDate();
  hub.data = { ...sample, week: [{day,time:"09:00",text:"<møde>"},{day,time:"09:00",text:"Tog"},{day:"2020-01-01",text:"Gammel"}], saved:[{month:10,guess:true},{month:20}] };
  assert.equal(hub.briefing(), "");
  hub.layout.agenda = hub.layout.balance = true;
  const html = hub.briefing();
  assert.match(html, /Samme tidspunkt/);
  assert.match(html, /ca\. 30/);
  assert.doesNotMatch(html, /<møde>|Gammel/);
});
test("Søgning husker feltets tekst efter at shadow DOM skifter eventets target", async () => {
  const events = {};
  const view = { ...root(), addEventListener(name, fn) { events[name] = fn; }, querySelector() { return {}; } };
  const hub = new Hub(view, { language: "da", callWS: async ({data}) => ({found:[{text:data.text,url:""}]}) }, null);
  hub.page = "find";
  const event = {target:{name:"find",value:"filter"}};
  events.input(event);
  event.target = {};
  await new Promise(resolve => setTimeout(resolve, 320));
  assert.equal(hub.hits[0].text, "filter");
});
test("En delt skærm viser kun antallet og ingen detaljer", () => {
  const hub = make();
  hub.data = {...sample,today:[{text:"Eksempel A",level:"now"},{text:"Eksempel B",level:"info"}]};
  hub.privateMode = true;
  hub.draw();
  assert.match(hub.root.innerHTML,/i dag: 1/);
  assert.doesNotMatch(hub.root.innerHTML,/Eksempel|button/);
  hub.offline = true;
  hub.draw();
  assert.doesNotMatch(hub.root.innerHTML,/Eksempel/);
});
test("Seneste svar gælder, selv når en ældre forespørgsel fejler bagefter", async () => {
  const hub = make();
  let rejectOld;
  hub.hass.callWS = () => new Promise((resolve, reject) => { rejectOld = reject; });
  const slow = hub.load();
  hub.hass.callWS = async () => sample;
  await hub.load();
  rejectOld(Error("offline"));
  await slow;
  assert.equal(hub.data, sample);
  assert.equal(hub.offline, false);
});
test("Spørgsmål besvares lokalt og tekst fra kalenderen vises som tekst", () => {
  const hub = make();
  const day = hub.homeDate();
  hub.data = {...sample, saved:[], week:[{text:"<test>",day,time:"09:00"},{text:"Demo",day,time:"09:00"}]};
  assert.match(hub.answer("Hvad sker der i dag?"),/Demo/);
  assert.match(hub.answer("Any overlaps?"),/&#60;test&#62;/);
  assert.doesNotMatch(hub.answer("Hvad sker der i morgen?"),/Demo/);
  assert.match(hub.answer("Ukendt"),/genkender/);
});
test("Indstillinger gemmes i rækkefølge og næste ændring kan gemmes efter fejl", async () => {
  const hub = make(), order = [];
  const first = hub.quietly(async () => {
    await new Promise(resolve => setTimeout(resolve, 20));
    order.push(1);
    throw Error("offline");
  });
  const second = hub.quietly(async () => { order.push(2); });
  await Promise.all([first,second]);
  assert.deepEqual(order,[1,2]);
});
test("Gendannelse kræver godkendelse og id fra den viste fil", async () => {
  const hub = make(), sent = [];
  hub.data = sample;
  hub.page = "backup";
  hub.box = {preview:"demo"};
  const form = new FormData();
  form.set("app","demo");
  hub.form = () => form;
  hub.send = async (action,data) => { sent.push({action,data}); return {did:["ok"]}; };
  hub.hass.callWS = async () => sample;
  await hub.act("restore");
  assert.equal(sent.length,0);
  form.set("approve","on");
  await hub.act("restore");
  assert.deepEqual(sent,[{action:"restore",data:{preview:"demo",apps:["demo"],settings:false}}]);
});

test("Begrænset adgang viser hverken genveje eller gamle data", async () => {
  const hub = make();
  hub.data = {...sample,today:[{text:"Demo",level:"now"}]};
  hub.hass.callWS = async () => ({access:"count", count:2, today:[]});
  await hub.load();
  assert.match(hub.root.innerHTML, /i dag: 2/);
  assert.doesNotMatch(hub.root.innerHTML, /Demo|data-v=/);
  hub.hass.callWS = async () => ({access:"blocked",count:0,today:[]});
  await hub.load();
  assert.match(hub.root.innerHTML,/ikke adgang/);
  assert.doesNotMatch(hub.root.innerHTML,/i dag:|Demo|data-v=/);
});
test("Kun administratoren ser brugerlisten og navnene behandles som tekst", async () => {
  const hub = make();
  hub.data = sample;
  assert.doesNotMatch(hub.privacyPage(), /data-v="accounts"/);
  hub.data = {...sample,admin:true};
  const calls = [];
  hub.hass.callWS = async msg => {
    calls.push(msg);
    return { accounts:[{name:"<Demo>",id:"demo",mode:"normal"}] };
  };
  await hub.act("go","accounts");
  assert.doesNotMatch(hub.root.innerHTML,/<Demo>/);
  assert.match(hub.root.innerHTML,/&#60;Demo&#62;/);
  hub.act("editAccess","demo");
  hub.form = () => new Map([["mode","8"]]);
  await hub.act("saveAccess");
  assert.deepEqual(calls[1].data, {id:"demo",mode:"guest",hours:8});
  assert.equal(calls[1].action,"access");
});
test("Øvelsen fungerer uden netværkskald eller adgang til hjemmeoplysninger", () => {
  const hub = make();
  hub.data = sample;
  hub.act("go","learn");
  hub.act("practice");
  assert.match(hub.root.innerHTML,/Begge aftaler/);
  hub.act("practice");
  assert.doesNotMatch(hub.root.innerHTML,/Begge aftaler/);
});

test("Rapporten bruger kun faste kategorier og antal", () => {
  const hub = make();
  hub.checked = [
    {icon:"📜",state:"bad",text:"Demo A",note:"Fiktiv loglinje"},
    {icon:"📜",state:"ok",note:"Demo B"},
    {icon:"Demo C",state:"info",text:"Demo D"},
  ];
  const report = hub.reportText();
  assert.match(report,/Log · 1 \/ 0 \/ 1/);
  assert.match(report,/Andet · 0 \/ 1 \/ 0/);
  assert.doesNotMatch(report,/Demo|Fiktiv/);
});

test("Planer følger bruger, dato og aktivitet uden at gemme aftaletekst", () => {
  const values = new Map();
  Object.defineProperty(globalThis, "localStorage", { configurable: true, value: {
    getItem: key => values.get(key), setItem: (key, value) => values.set(key, value),
  } });
  const plan = (id) => {
    const hub = make(id);
    hub.homeDate = () => "2026-12-30";
    hub.data = { ...sample, apps: { fixmate: { name: "FixMate", url: "/fixmate" } },
      week: [{ app: "fixmate", day: "2026-12-30", text: "<Demo>" }] };
    hub.act("go", "plans");
    return hub;
  };
  const first = plan("a");
  assert.equal(first.planDates()[2], "2027-01-01");
  assert.match(first.root.innerHTML, /&#60;Demo&#62;/);
  assert.doesNotMatch(first.root.innerHTML, /value="menumate"/);
  first.toggleStep("fixmate", true);
  assert.doesNotMatch([...values.values()].join(""), /Demo/);
  const next = plan("a");
  assert.match(next.root.innerHTML, /1 af 1 klaret/);
  assert.match(plan("b").root.innerHTML, /0 af 1 klaret/);
  next.planDate = "2026-12-31";
  assert.match(next.plansPage(), /0 af 1 klaret/);
  next.planDate = "2026-12-30";
  next.scenario = "away";
  assert.match(next.plansPage(), /0 af 1 klaret/);
  first.toggleStep("fixmate", false);
  assert.match(plan("a").root.innerHTML, /0 af 1 klaret/);
  first.data.access = "count";
  first.draw();
  assert.doesNotMatch(first.root.innerHTML, /Demo|planStep/);
});

test("Ugefilter finder samme start i forskellige apps, også med en app valgt", () => {
  const hub = make();
  const entry = { app:"postmate", day:"2026-06-02", time:"09:00", text:"Demo A" };
  hub.data = { ...sample, apps: { postmate: { name:"PostMate", url:"//invalid" } }, week: [
    entry, {...entry, app:"wattmate", text:"Demo B"},
    ...["C","D"].map(x=>({...entry, time:"10:00",text:"Demo "+x})),
    {...entry, day:"2026-06-03", text:"Demo E"},
    {...entry, time:"", text:"Demo F"}, {...entry, time:"", app:"wattmate", text:"Demo G"},
  ] };
  hub.weekClash = true;
  hub.weekSource = "postmate";
  const page = hub.weekPage();
  assert.match(page, /Demo A/);
  assert.match(page, /Samme tid i en anden app/);
  assert.doesNotMatch(page, /Demo [B-G]|invalid/);
  hub.data.week = [entry];
  assert.match(hub.weekPage(), /Demo A/);
  assert.equal(hub.weekClash, false);
});

test("Synkronisering kræver et valg, bevarer lokale trin ved fejl og sender kun det ændrede trin", async () => {
  const values = new Map(), calls = [];
  Object.defineProperty(globalThis, "localStorage", { configurable: true, value: {
    getItem: key => values.get(key), setItem: (key, value) => values.set(key, value),
    removeItem: key => values.delete(key),
  } });
  const a = "2026-12-30/evening/fixmate", b = "2026-12-30/away/postmate";
  const server = new Set([b]);
  let fail = true;
  const device = () => {
    const hub = make("demo");
    hub.homeDate = () => "2026-12-30";
    hub.data = { ...sample, plan_sync: true, apps: { fixmate: { name: "FixMate" } } };
    hub.hass.callWS = async request => {
      const { action, data } = request;
      assert.equal(action, "plan");
      calls.push(data);
      if (fail) throw Error();
      for (const step of data.add || []) server.add(step);
      if (data.step) {
        if (data.checked) server.add(data.step);
        else server.delete(data.step);
      }
      return { steps: [...server] };
    };
    return hub;
  };
  const first = device();
  await first.act("go", "plans");
  first.toggleStep("fixmate", true);
  assert.deepEqual(calls, []);
  await first.act("syncEnable");
  assert.match(first.root.innerHTML, /Kunne ikke bekræfte/);
  assert.equal(JSON.parse(values.get(first.planKey()))[a], true);
  fail = false;
  await first.act("syncEnable");
  assert.deepEqual(calls.at(-1), { add: [a] });
  assert.equal(first.progress[b], true);
  assert.deepEqual(JSON.parse(values.get(first.planKey())), { sync: true });
  const next = device();
  await next.act("go", "plans");
  assert.equal(next.progress[a], true);
  fail = true;
  await next.toggleStep("fixmate", false);
  assert.equal(next.progress[a], true);
  fail = false;
  await next.toggleStep("fixmate", false);
  assert.deepEqual(calls.at(-1), { step: a, checked: false });
  await first.act("syncRefresh");
  assert.deepEqual(first.progress, { [b]: true });
  first.act("syncOff");
  assert.equal(values.has(first.planKey()), false);
  assert.deepEqual([...server], [b]);
});

test("Åbne planer følger egne trin og ignorerer beskeder efter lukning", async () => {
  const hub = make("demo");
  const key = "2026-12-30/away/fixmate";
  hub.homeDate = () => "2026-12-30";
  hub.data = { ...sample, apps: { fixmate: { name: "FixMate" } }, plan_live: true, plan_sync: true };
  hub.page = "plans";
  hub.scenario = "away";
  hub.progress = {};
  let send, stopped = 0, subscriptions = 0;
  hub.hass.connection = { subscribeMessage: async (cb, msg) => {
    subscriptions++;
    assert.deepEqual(msg, { type: "mates/plan_watch" });
    send = cb;
    return () => { stopped++; };
  } };
  await hub.watchPlan();
  assert.equal(subscriptions, 0);
  hub.synced = true;
  hub.onlyRemaining = true;
  await hub.watchPlan();
  await hub.watchPlan();
  assert.equal(subscriptions, 1);
  send({ steps: [key] });
  assert.match(hub.plansPage(), /class="planLine" hidden/);
  assert.match(hub.plansPage(), /1 af 1 klaret/);
  send({ steps: [] });
  assert.doesNotMatch(hub.plansPage(), /class="planLine" hidden/);
  hub.act("go", "home");
  await Promise.resolve();
  send({ steps: [key] });
  assert.deepEqual(hub.progress, {});
  assert.equal(stopped, 1);
});

test("En forsinket tilmelding bliver afmeldt når vinduet allerede er lukket", async () => {
  const hub = make("demo");
  hub.data = { ...sample, plan_live: true };
  hub.page = "plans";
  hub.synced = true;
  let finish, stopped = 0;
  hub.hass.connection = { subscribeMessage: () => new Promise(resolve => { finish = resolve; }) };
  const waiting = hub.watchPlan();
  hub.stopPlanWatch();
  finish(() => { stopped++; });
  await waiting;
  await Promise.resolve();
  assert.equal(stopped, 1);
});

test("Samspil og demo holder eksempler og egne data adskilt", async () => {
  const h = make("demo");
  h.data = { ...sample, connect_tools:true, apps:{menumate:{name:"MenuMate"},fixmate:{},printmate:{}} };
  h.send = async () => ({mine:null,menu:[{day:"2027-01-01",dish:"<demo>",minutes:15,drinks:[]}],parts:["Skuffeknop"],models:["skuffeknop.stl"]});
  await h.act("go","together");
  assert.match(h.root.innerHTML,/&#60;demo&#62;/);
  assert.match(h.root.innerHTML,/skuffeknop.stl/);
  h.act("go","intro");
  h.act("introStep","1");
  assert.doesNotMatch(h.root.innerHTML,/&#60;demo&#62;/);
  assert.equal(h.root.innerHTML.match(/name="sampleStep"/g).length,7);
  h.act("preset","simple");
  assert.equal(make("demo").layout.simple,true);
});

test("Synkronisering af store lister og samtidige ændringer", async () => {
  const {syncChoice}=await import("../custom_components/menumate/frontend/planner-ui.js");
  const rows=Array.from({length:300},(_,i)=>"Demo "+i);
  const base={revision:1,rows};
  const newer={revision:2,rows:["B"]};
  assert.equal(syncChoice(rows,{},base),"equal");
  assert.equal(syncChoice([],{},base),"pull");
  assert.equal(syncChoice(rows,{},newer),"conflict");
  assert.equal(syncChoice(rows,{}, {revision:0,rows:[]}),"push");
  assert.equal(syncChoice(rows,base,newer),"pull");
  assert.equal(syncChoice([],base,base),"push");
  assert.equal(syncChoice(["A"],base,newer),"conflict");
  assert.equal(syncChoice(["C"],newer,base),"conflict");
});
