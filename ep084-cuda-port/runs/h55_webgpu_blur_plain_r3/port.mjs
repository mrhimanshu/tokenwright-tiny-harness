// blur.js - separable 5-tap Gaussian blur (WebGPU port of blur.cu)
const W = 257;
const HT = 131;
const TILE = 16;

const WGSL = /* wgsl */ `
const W: i32 = 257;
const HT: i32 = 131;

// src/dst are u32 per channel value (0..255 input; integer intermediates).
@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> dst: array<u32>;

fn ix(x: i32, y: i32, c: i32) -> u32 {
    return u32((y * W + x) * 4 + c);
}

// Horizontal pass: integer sum of weights [1,4,6,4,1] over row y, clamped columns.
// Result equals CUDA's tmp * 16 exactly.
@compute @workgroup_size(${TILE}, ${TILE}, 1)
fn blur_h(@builtin(global_invocation_id) gid: vec3<u32>) {
    let x = i32(gid.x);
    let y = i32(gid.y);
    if (x >= W || y >= HT) {
        return;
    }
    for (var c: i32 = 0; c < 4; c = c + 1) {
        let s = 1u * src[ix(clamp(x - 2, 0, W - 1), y, c)]
              + 4u * src[ix(clamp(x - 1, 0, W - 1), y, c)]
              + 6u * src[ix(x, y, c)]
              + 4u * src[ix(clamp(x + 1, 0, W - 1), y, c)]
              + 1u * src[ix(clamp(x + 2, 0, W - 1), y, c)];
        dst[ix(x, y, c)] = s;
    }
}

// Vertical pass: V = sum of weights * horizontal sums (= CUDA s * 16).
// Output = round-half-even(V / 256), clamped to [0,255].
@compute @workgroup_size(${TILE}, ${TILE}, 1)
fn blur_v(@builtin(global_invocation_id) gid: vec3<u32>) {
    let x = i32(gid.x);
    let y = i32(gid.y);
    if (x >= W || y >= HT) {
        return;
    }
    for (var c: i32 = 0; c < 4; c = c + 1) {
        let v = 1u * src[ix(x, clamp(y - 2, 0, HT - 1), c)]
              + 4u * src[ix(x, clamp(y - 1, 0, HT - 1), c)]
              + 6u * src[ix(x, y, c)]
              + 4u * src[ix(x, clamp(y + 1, 0, HT - 1), c)]
              + 1u * src[ix(x, clamp(y + 2, 0, HT - 1), c)];
        let q = v >> 8u;
        let r = v & 255u;
        var o = q;
        if (r > 128u || (r == 128u && (q & 1u) == 1u)) {
            o = q + 1u;
        }
        dst[ix(x, y, c)] = min(o, 255u);
    }
}
`;

export async function run() {
    if (!navigator.gpu) {
        throw new Error("WebGPU is not available in this browser");
    }
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) {
        throw new Error("No WebGPU adapter found");
    }
    const device = await adapter.requestDevice();

    const N = W * HT * 4;
    const bytes = N * 4; // one u32 per channel value

    // Build input image exactly as the CUDA program does.
    const img = new Uint32Array(N);
    for (let y = 0; y < HT; y++) {
        for (let x = 0; x < W; x++) {
            for (let c = 0; c < 4; c++) {
                img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
            }
        }
    }

    const din = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    const hs = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.STORAGE,
    });
    const dout = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readback = device.createBuffer({
        size: bytes,
        usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    device.queue.writeBuffer(din, 0, img);

    const module = device.createShaderModule({ code: WGSL });
    const pipeH = device.createComputePipeline({
        layout: "auto",
        compute: { module, entryPoint: "blur_h" },
    });
    const pipeV = device.createComputePipeline({
        layout: "auto",
        compute: { module, entryPoint: "blur_v" },
    });

    const bgH = device.createBindGroup({
        layout: pipeH.getBindGroupLayout(0),
        entries: [
            { binding: 0, resource: { buffer: din } },
            { binding: 1, resource: { buffer: hs } },
        ],
    });
    const bgV = device.createBindGroup({
        layout: pipeV.getBindGroupLayout(0),
        entries: [
            { binding: 0, resource: { buffer: hs } },
            { binding: 1, resource: { buffer: dout } },
        ],
    });

    const groupsX = Math.ceil(W / TILE);
    const groupsY = Math.ceil(HT / TILE);

    const encoder = device.createCommandEncoder();
    {
        const pass = encoder.beginComputePass();
        pass.setPipeline(pipeH);
        pass.setBindGroup(0, bgH);
        pass.dispatchWorkgroups(groupsX, groupsY, 1);
        pass.end();
    }
    {
        const pass = encoder.beginComputePass();
        pass.setPipeline(pipeV);
        pass.setBindGroup(0, bgV);
        pass.dispatchWorkgroups(groupsX, groupsY, 1);
        pass.end();
    }
    encoder.copyBufferToBuffer(dout, 0, readback, 0, bytes);
    device.queue.submit([encoder.finish()]);

    await readback.mapAsync(GPUMapMode.READ);
    const res = new Uint32Array(readback.getMappedRange().slice(0));
    readback.unmap();

    // Format exactly like the CUDA printf loop: values separated by spaces,
    // each row terminated by "\n".
    const rowLen = W * 4;
    let out = "";
    for (let y = 0; y < HT; y++) {
        const parts = new Array(rowLen);
        for (let x = 0; x < rowLen; x++) {
            parts[x] = res[y * rowLen + x];
        }
        out += parts.join(" ") + "\n";
    }

    din.destroy();
    hs.destroy();
    dout.destroy();
    readback.destroy();

    return out;
}
