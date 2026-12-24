// node runner.mjs <run dir>: loads <dir>/port.mjs in headless Chrome (WebGPU on SwiftShader), calls run(), writes stdout.txt
import { chromium } from "playwright-core";
import fs from "fs"; import path from "path";
const dir = path.resolve(process.argv[2]);
fs.writeFileSync(path.join(dir, "page.html"), `<!doctype html><html><body><script type="module">
import * as m from "./port.mjs";
window.__done = (async () => { try { const f = m.run || m.default; const out = await f(); return {ok: true, out: String(out)}; }
  catch (e) { return {ok: false, err: String(e && e.stack || e)}; } })();
</script></body></html>`);
const b = await chromium.launch({ executablePath: "/opt/ms-playwright/chromium-1254/chrome-linux64/chrome", headless: true,
  args: ["--enable-unsafe-webgpu", "--enable-features=Vulkan", "--use-vulkan=swiftshader", "--use-webgpu-adapter=swiftshader", "--disable-vulkan-surface", "--no-sandbox", "--allow-file-access-from-files"] });
const p = await b.newPage(); const logs = [];
p.on("console", m => logs.push(`[${m.type()}] ${m.text()}`.slice(0, 500))); p.on("pageerror", e => logs.push("[pageerror] " + String(e).slice(0, 500)));
const t0 = Date.now();
await p.goto("file://" + path.join(dir, "page.html"));
let r;
try { r = await p.evaluate(() => window.__done, null); } catch (e) { r = { ok: false, err: String(e) }; }
const secs = (Date.now() - t0) / 1000;
fs.writeFileSync(path.join(dir, "stdout.txt"), r && r.ok ? r.out : "");
fs.writeFileSync(path.join(dir, "stderr.txt"), (r && !r.ok ? r.err + "\n" : "") + logs.join("\n"));
console.log(JSON.stringify({ ok: !!(r && r.ok), secs }));
await b.close();
