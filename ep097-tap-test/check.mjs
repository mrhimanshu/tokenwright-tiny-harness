// node check.mjs <app> <dir>: loads <dir>/app.html in a phone-sized headless Chromium, runs every hidden check in a fresh
// browser context, writes <dir>/checks.json and <dir>/shot.png (screen after the first check). Prints the JSON summary.
import { chromium } from "/data/projects/scratch/engine3d/node_modules/playwright-core/index.mjs";
import fs from "fs"; import path from "path";
import { APPS, CHANGES, CHANGE_B } from "./apps.mjs";

const [appName, dirArg, extra = ""] = process.argv.slice(2);
const dir = path.resolve(dirArg); const app0 = APPS[appName];
const app = { ...app0, checks: [...app0.checks, ...(extra.includes("A") ? [{ ...CHANGES[appName], kind: "changeA" }] : []), ...(extra.includes("B") ? [{ ...CHANGE_B, kind: "changeB" }] : [])] };
const url = "file://" + path.join(dir, "app.html");
const T0 = new Date("2027-01-05T23:58:00Z"); // London = UTC in January

const parse = t => { if (t == null) return NaN; const m = String(t).replace(/[\u2212\u2013]/g, "-").replace(/(\d),(?=\d{3}\b)/g, "$1").match(/-?\d+(?:\.\d+)?|-?\.\d+/); return m ? parseFloat(m[0]) : NaN; };
const secs = t => {
  const m = String(t ?? "").match(/(\d+(?::\d+)*)(\.\d+)?/); if (!m) return NaN;
  const parts = m[1].split(":").map(Number); let v;
  if (parts.length === 3 && !m[2] && appName === "stopwatch") v = parts[0] * 60 + parts[1] + parts[2] / Math.pow(10, m[1].split(":")[2].length);
  else v = parts.reduce((a, x) => a * 60 + x, 0) + (m[2] ? parseFloat(m[2]) : 0);
  return v;
};

async function runCheck(browser, chk, shotPath) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, timezoneId: "Europe/London", locale: "en-GB" });
  ctx.setDefaultTimeout(2500);
  if (app.clock || chk.id === "new_day") await ctx.clock.install({ time: T0 });
  const page = await ctx.newPage(); const errors = [];
  page.on("pageerror", e => errors.push(String(e).slice(0, 200)));
  page.on("dialog", d => d.dismiss().catch(() => {}));
  const L = id => page.locator(`[data-testid="${id}"]`);
  const need = async id => { const l = L(id).first(); if (await L(id).count() === 0) throw new Error(`no element with data-testid="${id}"`); return l; };
  const isField = async l => l.evaluate(e => ["INPUT", "TEXTAREA", "SELECT"].includes(e.tagName));
  const fireChange = l => l.evaluate(e => e.dispatchEvent(new Event("change", { bubbles: true }))).catch(() => {});
  const h = {
    errors, parse, secs,
    near: (v, x, tol) => Number.isFinite(v) && Math.abs(v - x) <= tol + 1e-9,
    async fill(id, v) { const l = await need(id);
      try { await l.fill(v); } catch { await l.click(); await page.keyboard.press("Control+A"); await page.keyboard.press("Backspace"); if (v) await page.keyboard.type(v); }
      await fireChange(l); },
    async type(id, v) { const l = await need(id); await l.click(); await page.keyboard.press("Control+A"); await page.keyboard.press("Backspace"); await l.pressSequentially(v, { delay: 30 }); await fireChange(l); },
    async clear(id) { const l = await need(id); await l.click(); await page.keyboard.press("Control+A"); await page.keyboard.press("Backspace"); await fireChange(l); },
    async click(id) { const l = await need(id); if (await l.isDisabled().catch(() => false)) return; await l.click(); },
    async maybe(id) { if (await L(id).count()) await h.click(id); },
    async tap(id, n) { const l = await need(id); for (let i = 0; i < n; i++) { if (await l.isDisabled().catch(() => false)) continue; await l.click(); } },
    async text(id) { const l = await need(id); return (await isField(l)) ? await l.inputValue() : (await l.innerText()).trim(); },
    async num(id) { return parse(await h.text(id)); },
    async count(id) { return await L(id).count(); },
    async texts(id) { return await L(id).allInnerTexts(); },
    async bodyText() { return await page.locator("body").innerText(); },
    async inRow(rowId, match, childId) {
      const rows = L(rowId); const n = await rows.count();
      for (let i = 0; i < n; i++) { const r = rows.nth(i); const txt = (await r.innerText()) + " " + (await r.locator("input").evaluateAll(es => es.map(e => e.value).join(" ")));
        if (new RegExp(match, "i").test(txt.replace(/\s+/g, " "))) { const c = r.locator(`[data-testid="${childId}"]`); if (await c.count() === 0) throw new Error(`row "${match}" has no data-testid="${childId}"`); await c.first().click(); return; } }
      throw new Error(`no ${rowId} row containing "${match}"`); },
    async wait(ms) { if (app.clock) { let left = ms; while (left > 0) { const s = Math.min(left, 20000); await page.clock.runFor(s); left -= s; } } else await page.waitForTimeout(ms); },
    async reopen() { await page.reload(); await page.waitForTimeout(150); },
    async nextMorning() { await page.clock.setSystemTime(new Date("2027-01-06T08:00:00Z")); await page.reload(); await page.waitForTimeout(150); },
    async pay(name, amount, what) { await h.fill("payer", name); await h.fill("amount", amount); if (await L("what").count()) await h.fill("what", what); await h.click("add"); },
    async inRowNth(rowId, i, childId) { const c = L(rowId).nth(i).locator(`[data-testid="${childId}"]`); if (await c.count() === 0) throw new Error(`row ${i} has no data-testid="${childId}"`); await c.first().click(); },
    async bg() { await page.waitForTimeout(900); return await page.evaluate(() => { const lum = c => { const m = c.match(/[\d.]+/g); if (!m) return null; const [r, g, b, a = 1] = m.map(Number); if (a < 0.5) return null; return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; };
      const at = (x, y) => { let e = document.elementFromPoint(x, y); while (e) { const v = lum(getComputedStyle(e).backgroundColor); if (v !== null) return v; e = e.parentElement; } const bv = lum(getComputedStyle(document.body).backgroundColor); return bv === null ? 1 : bv; };
      const pts = [[5, 5], [385, 5], [5, 839], [385, 839], [195, 830]]; const v = pts.map(([x, y]) => at(x, y)); return v.reduce((s, x) => s + x, 0) / v.length; }); },
    async balances() { const rows = L("balance"); const n = await rows.count(); const b = {};
      for (let i = 0; i < n; i++) { const r = rows.nth(i); const nm = ((await r.getAttribute("data-name")) || "").trim(); const a = parseFloat(await r.getAttribute("data-amount")); if (nm) b[nm] = a; }
      return b; },
    bal(b, exp) { const ks = Object.keys(b); const norm = k => k.toLowerCase();
      if (ks.length !== Object.keys(exp).length) return false;
      return Object.entries(exp).every(([k, v]) => { const kk = ks.find(x => norm(x) === norm(k)); return kk !== undefined && Number.isFinite(b[kk]) && Math.abs(b[kk] - v) <= 0.011; }); },
  };
  let res;
  try {
    await page.goto(url); await page.waitForTimeout(100);
    if (app.clock) { await page.clock.pauseAt(new Date(T0.getTime() + 5000)); await page.clock.runFor(50); }
    res = await Promise.race([chk.run(h), new Promise((_, rej) => setTimeout(() => rej(new Error("check timed out")), 90000))]);
  } catch (e) { res = { ok: false, saw: "ERROR: " + String(e.message || e).split("\n")[0].slice(0, 200) }; }
  if (shotPath) await page.screenshot({ path: shotPath }).catch(() => {});
  await ctx.close();
  return { id: chk.id, kind: chk.kind, ok: !!res.ok, saw: String(res.saw ?? "").slice(0, 300), act: chk.act, want: chk.want, page_errors: errors.slice(0, 3) };
}

const browser = await chromium.launch({ executablePath: "/opt/ms-playwright/chromium-1254/chrome-linux64/chrome", headless: true, args: ["--no-sandbox", "--allow-file-access-from-files"] });
const out = await Promise.all(app.checks.map((chk, i) => runCheck(browser, chk, i === 0 ? path.join(dir, "shot.png") : null)));
await browser.close();
const summary = { app: appName, extra, passed: out.filter(r => r.ok).length, total: out.length, checks: out };
fs.writeFileSync(path.join(dir, "checks.json"), JSON.stringify(summary, null, 1));
console.log(JSON.stringify({ app: appName, passed: summary.passed, total: summary.total, failed: out.filter(r => !r.ok).map(r => r.id) }));
process.exit(0);
