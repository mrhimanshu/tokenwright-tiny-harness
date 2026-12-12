// Cross-check: run Qwen's own renderAudio (copied verbatim from their sample SVG) on params parsed by codec.py.
import fs from "fs";
const svg = fs.readFileSync(process.argv[2], "utf8");
const src = svg.slice(svg.indexOf("function renderAudio"), svg.indexOf("window.addEventListener"));
const renderAudio = new Function(src + "; return renderAudio;")();
const p = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
p.bins = Int32Array.from(p.bins); p.gains = Int32Array.from(p.gains);
p.noise = p.noise.map(a => Float64Array.from(a));
const out = renderAudio(p);
fs.writeFileSync(process.argv[4], Buffer.from(out.samples.buffer));
console.log("js samples", out.samples.length);
