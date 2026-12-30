// node shots.mjs <out.png> <app.html> '<json steps>'  steps: [["fill",id,v],["click",id],["wait",ms],["reload"]]
import { chromium } from "/data/projects/scratch/engine3d/node_modules/playwright-core/index.mjs";
const [out, file, steps = "[]", clock = ""] = process.argv.slice(2);
const b = await chromium.launch({ executablePath: "/opt/ms-playwright/chromium-1254/chrome-linux64/chrome", args: ["--no-sandbox"] });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, timezoneId: "Europe/London", locale: "en-GB" });
if (clock) await ctx.clock.install({ time: new Date("2027-01-05T09:00:00Z") });
const p = await ctx.newPage(); await p.goto("file://" + file); if (clock) await p.clock.pauseAt(new Date("2027-01-05T09:00:05Z"));
const L = id => p.locator(`[data-testid="${id}"]`).first();
for (const [op, a, v] of JSON.parse(steps)) {
  if (op === "fill") { await L(a).fill(v); await L(a).evaluate(e => e.dispatchEvent(new Event("change", { bubbles: true }))); }
  if (op === "click") await L(a).click();
  if (op === "wait") { if (clock) await p.clock.runFor(a); else await p.waitForTimeout(a); }
  if (op === "reload") await p.reload();
}
await p.waitForTimeout(900); await p.screenshot({ path: out }); await b.close(); process.exit(0);
