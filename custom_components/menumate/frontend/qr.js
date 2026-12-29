// En lille QR-kode uden afhængigheder: tekst som bytes, fejlretning M, op til version 10 (213 tegn).
const EC = [, [10, 1, 16], [16, 1, 28], [26, 1, 44], [18, 2, 32], [24, 2, 43], [16, 4, 27], [18, 4, 31], [22, 2, 38, 2], [22, 3, 36, 2], [26, 4, 43, 1]];
const ALIGN = [, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]];
const EXP = [], LOG = [];
for (let i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x > 255) x ^= 285; }
const mul = (a, b) => (a && b ? EXP[(LOG[a] + LOG[b]) % 255] : 0);
function remainder(data, n) {
  let gen = [1];
  for (let i = 0; i < n; i++) { const next = [...gen, 0]; gen.forEach((g, j) => { next[j + 1] ^= mul(g, EXP[i]); }); gen = next; }
  const out = [...data, ...Array(n).fill(0)];
  for (let i = 0; i < data.length; i++) { const f = out[i]; if (f) gen.forEach((g, j) => { out[i + j] ^= mul(g, f); }); }
  return out.slice(data.length);
}
const blocks = ([, a, da, b = 0]) => [...Array(a).fill(da), ...Array(b).fill(da + 1)];
const MASK = [(r, c) => (r + c) % 2, (r) => r % 2, (r, c) => c % 3, (r, c) => (r + c) % 3, (r, c) => (Math.floor(r / 2) + Math.floor(c / 3)) % 2, (r, c) => ((r * c) % 2) + ((r * c) % 3), (r, c) => (((r * c) % 2) + ((r * c) % 3)) % 2, (r, c) => (((r + c) % 2) + ((r * c) % 3)) % 2];
function bch(value, poly, bits) { let v = value << bits; const top = 31 - Math.clz32(poly); while (v && 31 - Math.clz32(v) >= top) v ^= poly << (31 - Math.clz32(v) - top); return (value << bits) | v; }
function penalty(m) {
  const n = m.length; let p = 0, dark = 0;
  for (const line of [...m, ...m.map((_, c) => m.map((r) => r[c]))]) {
    let run = 1; for (let i = 1; i <= n; i++) { if (i < n && line[i] === line[i - 1]) run++; else { if (run >= 5) p += run - 2; run = 1; } }
    const s = line.join(""); for (let i = 0; i + 11 <= n; i++) { const x = s.slice(i, i + 11); if (x === "10111010000" || x === "00001011101") p += 40; }
  }
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) { dark += m[r][c]; if (r && c && m[r][c] === m[r - 1][c] && m[r][c] === m[r][c - 1] && m[r][c] === m[r - 1][c - 1]) p += 3; }
  return p + 10 * Math.floor(Math.abs((dark * 20) / (n * n) - 10));
}
// Giver rækker af 0 og 1
export function qr(text) {
  const bytes = [...new TextEncoder().encode(text)], v = EC.findIndex((e, i) => i && blocks(e).reduce((a, b) => a + b, 0) >= bytes.length + (i > 9 ? 3 : 2));
  if (v < 1) throw new Error("too long");
  const sizes = blocks(EC[v]), room = sizes.reduce((a, b) => a + b, 0), n = 17 + 4 * v, bits = [];
  const put = (x, k) => { for (let i = k - 1; i >= 0; i--) bits.push((x >> i) & 1); };
  put(4, 4); put(bytes.length, v > 9 ? 16 : 8); bytes.forEach((b) => put(b, 8)); put(0, Math.min(4, room * 8 - bits.length)); while (bits.length % 8) bits.push(0);
  const data = []; for (let i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(""), 2)); for (let i = 0; data.length < room; i++) data.push(i % 2 ? 17 : 236);
  let at = 0; const parts = sizes.map((s) => data.slice(at, (at += s))), checks = parts.map((d) => remainder(d, EC[v][0])), all = [];
  for (let i = 0; i < Math.max(...sizes); i++) for (const d of parts) if (i < d.length) all.push(d[i]);
  for (let i = 0; i < EC[v][0]; i++) for (const c of checks) all.push(c[i]);
  const m = Array.from({ length: n }, () => Array(n).fill(null)), set = (r, c, x) => { if (r >= 0 && c >= 0 && r < n && c < n) m[r][c] = x; };
  for (const [R, C] of [[0, 0], [0, n - 7], [n - 7, 0]]) for (let r = -1; r < 8; r++) for (let c = -1; c < 8; c++) { const d = Math.max(Math.abs(r - 3), Math.abs(c - 3)); set(R + r, C + c, d < 2 || d === 3 ? 1 : 0); }
  const last = ALIGN[v].at(-1); for (const R of ALIGN[v]) for (const C of ALIGN[v]) if (!((R === 6 && C === 6) || (R === 6 && C === last) || (R === last && C === 6))) for (let r = -2; r < 3; r++) for (let c = -2; c < 3; c++) set(R + r, C + c, Math.max(Math.abs(r), Math.abs(c)) === 1 ? 0 : 1);
  for (let i = 8; i < n - 8; i++) m[6][i] = m[i][6] = (i + 1) % 2;
  const format = (x) => { for (let i = 0; i < 15; i++) { const b = (x >> i) & 1; set(i < 6 ? i : i < 8 ? i + 1 : n - 15 + i, 8, b); set(8, i < 8 ? n - 1 - i : i < 9 ? 7 : 14 - i, b); } m[n - 8][8] = 1; };
  format(0); if (v > 6) { const x = bch(v, 0x1f25, 12); for (let i = 0; i < 18; i++) { const b = (x >> i) & 1, a = Math.floor(i / 3), c = n - 11 + (i % 3); m[a][c] = m[c][a] = b; } }
  const free = m.map((r) => r.map((x) => x === null)); let k = 0;
  for (let c = n - 1, up = true; c > 0; c -= 2, up = !up) { if (c === 6) c--; for (let i = 0; i < n; i++) { const r = up ? n - 1 - i : i; for (const x of [c, c - 1]) if (free[r][x]) { m[r][x] = ((all[k >> 3] ?? 0) >> (7 - (k % 8))) & 1; k++; } } }
  let best = null, low = Infinity; const base = m.map((r) => [...r]);
  MASK.forEach((f, i) => { base.forEach((row, r) => row.forEach((x, c) => { m[r][c] = free[r][c] && !f(r, c) ? 1 - x : x; })); format(bch(i, 0x537, 10) ^ 0x5412); const p = penalty(m); if (p < low) { low = p; best = m.map((r) => [...r]); } });
  return best;
}
export const qrSvg = (text, label = "") => { const m = qr(text), n = m.length + 8; return `<svg class="qr" viewBox="0 0 ${n} ${n}" role="img" aria-label="${label}" shape-rendering="crispEdges"><rect width="${n}" height="${n}" fill="#fff"/><path fill="#1a0820" d="${m.flatMap((row, r) => row.map((x, c) => (x ? `M${c + 4} ${r + 4}h1v1h-1z` : ""))).join("")}"/></svg>`; };
