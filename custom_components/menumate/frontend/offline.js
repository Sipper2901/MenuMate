/** Indkøbslisten uden forbindelse. Krydser og nye varer gemmes på telefonen og sendes, når
 * forbindelsen er tilbage. Alt kan sendes to gange uden skade: et kryds er stadig et kryds, og en
 * vare, der allerede står på listen, bliver ikke til to. */

const ROWS = "menumate-offline";
const LISTS = "menumate-lists";
const KEEP = 7 * 864e5; // en ændring fra sidste uge passer ikke længere på listen
export const WAIT = "wait:"; // foran nøglen på en vare, der endnu ikke er sendt

/** Røg forbindelsen? Home Assistant melder det på tre måder. */
export const lost = (err) => err === 3 || !!err && (err.code === 3 || !!err.error && err.error.code === 3);

export class Outbox {
  constructor(storage, now = () => Date.now()) {
    this.storage = storage;
    this.now = now;
    this.memory = {}; // fx i et privat vindue, hvor intet kan gemmes
    this.busy = false;
  }

  _get(key) {
    if (key in this.memory) return this.memory[key];
    try {
      return JSON.parse(this.storage.getItem(key) || "null");
    } catch {
      return null;
    }
  }

  _set(key, value) {
    try {
      this.storage.setItem(key, JSON.stringify(value));
      delete this.memory[key];
    } catch {
      this.memory[key] = value;
    }
  }

  rows() {
    const rows = this._get(ROWS);
    return Array.isArray(rows) ? rows.filter((r) => r && r.id && this.now() - r.at < KEEP) : [];
  }

  _put(row, but = () => false) {
    const id = `${this.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
    this._set(ROWS, [...this.rows().filter((r) => !but(r)), { ...row, id, at: this.now() }]);
  }

  tick(key, done) {
    if (key.startsWith(WAIT)) return this.drop(key.slice(WAIT.length)); // købt, før den nåede listen
    return this._put({ kind: "tick", key, done }, (r) => r.kind === "tick" && r.key === key);
  }

  add(text, store = "") {
    for (const line of text.split("\n").map((x) => x.trim()).filter(Boolean))
      this._put({ kind: "add", text: line, store }, (r) => r.kind === "add" && r.store === store && r.text.toLowerCase() === line.toLowerCase());
  }

  drop(id) {
    this._set(ROWS, this.rows().filter((r) => r.id !== id));
  }

  /** Husk listerne, som de så ud sidst. */
  keep(lists) {
    this._set(LISTS, lists);
  }

  kept() {
    const lists = this._get(LISTS);
    return Array.isArray(lists) ? lists : [];
  }

  /** Listerne med det, der endnu ikke er sendt. */
  over(lists, label) {
    const rows = this.rows();
    if (!rows.length) return lists;
    const ticks = new Map(rows.filter((r) => r.kind === "tick").map((r) => [r.key, r.done]));
    const out = lists.map((l) => ({ ...l, items: l.items.map((i) => (ticks.has(i.key) ? { ...i, done: ticks.get(i.key) } : i)) }));
    for (const r of rows.filter((x) => x.kind === "add")) {
      let to = out.find((l) => (r.store ? l.store === r.store : l.generic));
      if (!to) out.push(to = { store: r.store || label, generic: !r.store, items: [] });
      to.items.push({ key: WAIT + r.id, text: r.text, done: false, own: true, waiting: true });
    }
    return out;
  }

  /** Send i den rækkefølge, det skete. Ryger forbindelsen, bliver resten liggende. */
  async send(call) {
    if (this.busy) return null;
    this.busy = true;
    const failed = [];
    let sent = 0;
    try {
      for (let row = this.rows()[0]; row; row = this.rows()[0]) {
        try {
          await call(row);
          sent += 1;
        } catch (err) {
          if (lost(err)) return { sent, failed, lost: true };
          failed.push({ row, err });
        }
        this.drop(row.id);
      }
      return { sent, failed, lost: false };
    } finally {
      this.busy = false;
    }
  }
}
