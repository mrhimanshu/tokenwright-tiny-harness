// dice.js - WebGPU port of dice.cu (PCG32 Monte Carlo dice rolls)
// All random generation and histogram work runs in a WGSL compute shader.
// 64-bit PCG arithmetic is emulated with vec2<u32> (x = low word, y = high word).

const WGSL = /* wgsl */`
const M_LO: u32 = 0x4C957F2Du;   // low  32 bits of 6364136223846793005
const M_HI: u32 = 0x5851F42Du;   // high 32 bits of 6364136223846793005
const ROLLS: u32 = 64u;
const SIDES: u32 = 100u;

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, 100>;
@group(0) @binding(1) var<storage, read_write> totals: array<u32>;

// Full 32x32 -> 64 bit product, returned as (lo, hi).
fn mul32(a: u32, b: u32) -> vec2<u32> {
    let a0 = a & 0xffffu;
    let a1 = a >> 16u;
    let b0 = b & 0xffffu;
    let b1 = b >> 16u;
    let p00 = a0 * b0;
    let p01 = a0 * b1;
    let p10 = a1 * b0;
    let p11 = a1 * b1;
    let mid = (p00 >> 16u) + (p01 & 0xffffu) + (p10 & 0xffffu);
    let lo = (p00 & 0xffffu) | (mid << 16u);
    let hi = p11 + (p01 >> 16u) + (p10 >> 16u) + (mid >> 16u);
    return vec2<u32>(lo, hi);
}

// 64-bit addition modulo 2^64.
fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
    let lo = a.x + b.x;
    let carry = select(0u, 1u, lo < a.x);
    let hi = a.y + b.y + carry;
    return vec2<u32>(lo, hi);
}

// One PCG32 step, identical to pcg32_next in the CUDA source.
fn pcg_next(st: ptr<function, vec2<u32>>, inc: vec2<u32>) -> u32 {
    let old = *st;

    // state = old * M + inc (mod 2^64)
    let p = mul32(old.x, M_LO);
    let mhi = p.y + old.x * M_HI + old.y * M_LO;
    *st = add64(vec2<u32>(p.x, mhi), inc);

    // x = (old >> 18) ^ old  (64-bit)
    let sh_lo = (old.x >> 18u) | (old.y << 14u);
    let sh_hi = old.y >> 18u;
    let x_lo = sh_lo ^ old.x;
    let x_hi = sh_hi ^ old.y;

    // xorshifted = (uint32)(x >> 27)
    let xs = (x_lo >> 27u) | (x_hi << 5u);

    // rot = (uint32)(old >> 59)
    let rot = old.y >> 27u;

    return (xs >> rot) | (xs << ((0u - rot) & 31u));
}

// (u32)(((uint64)x * 100) >> 32), exact, via 16-bit split.
fn umulhi100(x: u32) -> u32 {
    let xh = x >> 16u;
    let xl = x & 0xffffu;
    let a = xh * 100u;
    let b = xl * 100u;
    return (a + (b >> 16u)) >> 16u;
}

@compute @workgroup_size(256)
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
    let t = gid.x;

    // pcg32_seed(&r, 0x853c49e6748fea9b ^ t, t * 2654435761)
    let seed = vec2<u32>(0x748fea9bu ^ t, 0x853c49e6u);
    let seq = mul32(t, 2654435761u);
    let inc = vec2<u32>((seq.x << 1u) | 1u, (seq.y << 1u) | (seq.x >> 31u));

    var st = vec2<u32>(0u, 0u);
    _ = pcg_next(&st, inc);
    st = add64(st, seed);
    _ = pcg_next(&st, inc);

    var sum: u32 = 0u;
    for (var k: u32 = 0u; k < ROLLS; k = k + 1u) {
        let face = umulhi100(pcg_next(&st, inc));
        atomicAdd(&hist[face], 1u);
        sum = sum + face;
    }
    totals[t] = sum;
}
`;

export async function run() {
    if (!navigator.gpu) throw new Error("WebGPU is not available in this browser.");
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) throw new Error("No WebGPU adapter found.");
    const device = await adapter.requestDevice();

    const THREADS = 1 << 16;
    const BLOCK = 256;
    const SIDES = 100;

    const histBytes = SIDES * 4;
    const totBytes = THREADS * 4;

    const GPU_STORAGE = GPUBufferUsage.STORAGE;
    const histBuf = device.createBuffer({
        size: histBytes,
        usage: GPU_STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
    });
    const totBuf = device.createBuffer({
        size: totBytes,
        usage: GPU_STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const histRead = device.createBuffer({
        size: histBytes,
        usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });
    const totRead = device.createBuffer({
        size: totBytes,
        usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });

    // Storage buffers are zero-initialised by WebGPU, matching cudaMemset(0).
    const module = device.createShaderModule({ code: WGSL });
    const pipeline = device.createComputePipeline({
        layout: "auto",
        compute: { module, entryPoint: "roll" },
    });
    const bindGroup = device.createBindGroup({
        layout: pipeline.getBindGroupLayout(0),
        entries: [
            { binding: 0, resource: { buffer: histBuf } },
            { binding: 1, resource: { buffer: totBuf } },
        ],
    });

    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bindGroup);
    pass.dispatchWorkgroups(THREADS / BLOCK);
    pass.end();
    encoder.copyBufferToBuffer(histBuf, 0, histRead, 0, histBytes);
    encoder.copyBufferToBuffer(totBuf, 0, totRead, 0, totBytes);
    device.queue.submit([encoder.finish()]);

    await histRead.mapAsync(GPUMapMode.READ);
    const hist = new Uint32Array(histRead.getMappedRange().slice(0));
    histRead.unmap();

    await totRead.mapAsync(GPUMapMode.READ);
    const totals = new Uint32Array(totRead.getMappedRange().slice(0));
    totRead.unmap();

    // Reproduce the printf output of the CUDA program, one line per printf.
    const lines = [];
    for (let f = 0; f < SIDES; f++) {
        lines.push(`face ${f} ${hist[f]}`);
    }
    for (let t = 0; t < THREADS; t++) {
        lines.push(`thread ${t} ${totals[t]}`);
    }

    histBuf.destroy();
    totBuf.destroy();
    histRead.destroy();
    totRead.destroy();

    return lines.join("\n") + "\n";
}
