import { chromium } from "/data/projects/scratch/engine3d/node_modules/playwright-core/index.mjs";
const b = await chromium.launch({ executablePath: "/opt/ms-playwright/chromium-1254/chrome-linux64/chrome", headless: true,
  args: ["--enable-unsafe-webgpu", "--enable-features=Vulkan", "--use-vulkan=swiftshader", "--use-webgpu-adapter=swiftshader", "--disable-vulkan-surface", "--no-sandbox"] });
const p = await b.newPage();
await p.goto("file:///tmp/wgpu/x.html");
const r = await p.evaluate(async () => {
  if (!navigator.gpu) return "no navigator.gpu";
  const a = await navigator.gpu.requestAdapter(); if (!a) return "no adapter";
  const info = a.info || {}; const d = await a.requestDevice();
  const code = `@group(0) @binding(0) var<storage, read_write> o: array<u32>; @compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u){ o[g.x] = g.x * 2654435761u; }`;
  const m = d.createShaderModule({ code }); const pl = d.createComputePipeline({ layout: "auto", compute: { module: m, entryPoint: "main" } });
  const buf = d.createBuffer({ size: 256, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const rb = d.createBuffer({ size: 256, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const bg = d.createBindGroup({ layout: pl.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: buf } }] });
  const e = d.createCommandEncoder(); const c = e.beginComputePass(); c.setPipeline(pl); c.setBindGroup(0, bg); c.dispatchWorkgroups(1); c.end();
  e.copyBufferToBuffer(buf, 0, rb, 0, 256); d.queue.submit([e.finish()]); await rb.mapAsync(GPUMapMode.READ);
  return JSON.stringify({ vendor: info.vendor, arch: info.architecture, desc: info.description, v: Array.from(new Uint32Array(rb.getMappedRange())).slice(0, 4), f: [...a.features] });
});
console.log(r); await b.close();
