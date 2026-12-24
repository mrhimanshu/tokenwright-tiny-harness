// blur.mjs - WebGPU port of the separable 5-tap Gaussian blur (RGBA, 257x131).
// Both passes run as WGSL compute shaders; JS only creates buffers, dispatches,
// and reads the result back to format the text output.

const W = 257;
const HT = 131;
const CHANNELS = 4;
const N = W * HT * CHANNELS;
const TILE = 16;

// Horizontal pass: tmp[y][x][c] = sum_t w[t] * in[y][clamp(x+t-2)][c]  (exact integer sum, weights 1 4 6 4 1)
const SHADER_H = `
const W : i32 = ${W};
const HT : i32 = ${HT};

fn wgt(t: i32) -> u32 {
    if (t == 0 || t == 4) { return 1u; }
    if (t == 2) { return 6u; }
    return 4u;
}

@group(0) @binding(0) var<storage, read> inp : array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp : array<u32>;

@compute @workgroup_size(${TILE}, ${TILE})
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let x = i32(gid.x);
    let y = i32(gid.y);
    if (x >= W || y >= HT) { return; }
    for (var c: i32 = 0; c < 4; c++) {
        var s: u32 = 0u;
        for (var t: i32 = 0; t < 5; t++) {
            let sx = clamp(x + t - 2, 0, W - 1);
            s += wgt(t) * inp[u32((y * W + sx) * 4 + c)];
        }
        tmp[u32((y * W + x) * 4 + c)] = s;
    }
}
`;

// Vertical pass: N = sum_t w[t] * tmp_h[clamp(y+t-2)][x][c]; out = round_half_even(N / 256), clamped to [0,255].
const SHADER_V = `
const W : i32 = ${W};
const HT : i32 = ${HT};

fn wgt(t: i32) -> u32 {
    if (t == 0 || t == 4) { return 1u; }
    if (t == 2) { return 6u; }
    return 4u;
}

@group(0) @binding(0) var<storage, read> tmp : array<u32>;
@group(0) @binding(1) var<storage, read_write> outp : array<u32>;

@compute @workgroup_size(${TILE}, ${TILE})
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let x = i32(gid.x);
    let y = i32(gid.y);
    if (x >= W || y >= HT) { return; }
    for (var c: i32 = 0; c < 4; c++) {
        var n: u32 = 0u;
        for (var t: i32 = 0; t < 5; t++) {
            let sy = clamp(y + t - 2, 0, HT - 1);
            n += wgt(t) * tmp[u32((sy * W + x) * 4 + c)];
        }
        // round-half-to-even of n/256 (matches __float2int_rn on the exact value)
        let q = n >> 8u;
        let r = n & 255u;
        var v = q;
        if (r > 128u || (r == 128u && (q & 1u) == 1u)) {
            v = q + 1u;
        }
        outp[u32((y * W + x) * 4 + c)] = min(v, 255u);
    }
}
`;

export async function run() {
    if (!navigator.gpu) throw new Error("WebGPU not available");
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) throw new Error("No WebGPU adapter found");
    const device = await adapter.requestDevice();

    // Input image, generated exactly as in the CUDA main().
    const img = new Uint32Array(N);
    for (let y = 0; y < HT; y++) {
        for (let x = 0; x < W; x++) {
            for (let c = 0; c < CHANNELS; c++) {
                img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
            }
        }
    }

    const BYTES = N * 4;
    const inBuf = device.createBuffer({
        size: BYTES,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    const tmpBuf = device.createBuffer({
        size: BYTES,
        usage: GPUBufferUsage.STORAGE,
    });
    const outBuf = device.createBuffer({
        size: BYTES,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const staging = device.createBuffer({
        size: BYTES,
        usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    device.queue.writeBuffer(inBuf, 0, img);

    const modH = device.createShaderModule({ code: SHADER_H });
    const modV = device.createShaderModule({ code: SHADER_V });
    const pipeH = await device.createComputePipelineAsync({
        layout: "auto",
        compute: { module: modH, entryPoint: "main" },
    });
    const pipeV = await device.createComputePipelineAsync({
        layout: "auto",
        compute: { module: modV, entryPoint: "main" },
    });

    const bgH = device.createBindGroup({
        layout: pipeH.getBindGroupLayout(0),
        entries: [
            { binding: 0, resource: { buffer: inBuf } },
            { binding: 1, resource: { buffer: tmpBuf } },
        ],
    });
    const bgV = device.createBindGroup({
        layout: pipeV.getBindGroupLayout(0),
        entries: [
            { binding: 0, resource: { buffer: tmpBuf } },
            { binding: 1, resource: { buffer: outBuf } },
        ],
    });

    const groupsX = Math.ceil(W / TILE);
    const groupsY = Math.ceil(HT / TILE);

    const encoder = device.createCommandEncoder();
    const passH = encoder.beginComputePass();
    passH.setPipeline(pipeH);
    passH.setBindGroup(0, bgH);
    passH.dispatchWorkgroups(groupsX, groupsY, 1);
    passH.end();

    const passV = encoder.beginComputePass();
    passV.setPipeline(pipeV);
    passV.setBindGroup(0, bgV);
    passV.dispatchWorkgroups(groupsX, groupsY, 1);
    passV.end();

    encoder.copyBufferToBuffer(outBuf, 0, staging, 0, BYTES);
    device.queue.submit([encoder.finish()]);

    await staging.mapAsync(GPUMapMode.READ);
    const res = new Uint32Array(staging.getMappedRange().slice(0));
    staging.unmap();

    // Format exactly like the CUDA program: space-separated values per row, newline after each row.
    let text = "";
    for (let y = 0; y < HT; y++) {
        const row = new Array(W * 4);
        for (let x = 0; x < W * 4; x++) {
            row[x] = res[y * W * 4 + x];
        }
        text += row.join(" ") + "\n";
    }

    inBuf.destroy();
    tmpBuf.destroy();
    outBuf.destroy();
    staging.destroy();
    device.destroy();

    return text;
}
