# EP084 DATA (24 Dec 2026, 06:05-06:30 UTC)

Claude ports 5 CUDA programs (each with a classic porting trap) to plain JavaScript (Node.js 26) and to WebGPU (headless Chromium 1254, SwiftShader). One shot, no running the code first; API defaults; n = 3 per cell. Reference = same kernels as serial C (gcc -O2 -ffp-contract=off). Pass = every value equal (fluid: positions within 1e-4; every passing fluid run was in fact identical to all 6 printed digits).

| target | model | fluid | blur | hash | mandel2 | dice | total | $/port | median output tokens | WebGPU error checks |
|---|---|---|---|---|---|---|---|---|---|---|
| js | claude-haiku-5-5 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 15/15 | 0.0020 | 3063 | - |
| js | claude-sonnet-5-6 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 15/15 | 0.0265 | 1839 | - |
| js | claude-opus-5-6 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 15/15 | 0.0527 | 1317 | - |
| webgpu | claude-haiku-5-5 | 1/3 | 3/3 | 3/3 | 3/3 | 3/3 | 13/15 | 0.0043 | 8439 | 0/15 |
| webgpu | claude-sonnet-5-6 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 15/15 | 0.0638 | 4087 | 14/15 |
| webgpu | claude-opus-5-6 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 14/15 | 0.1179 | 3533 | 7/15 |

## Failures (all WebGPU, none was a planted trap)
- o56_webgpu_blur_plain_r2: WGSL did not compile (`vec4<u32> & u32`, no matching overload); createComputePipeline threw GPUPipelineError (loud).
- h55_webgpu_fluid_plain_r1: stop_reason max_tokens at 16,000 output tokens with no text/code (budget used before any code).
- h55_webgpu_fluid_plain_r3: one shader with 11 storage buffers; WebGPU default maxStorageBuffersPerShaderStage = 8. Pipeline invalid (console warnings only), dispatches skipped, readback all zeros: 2,048 lines of `i 0.000000 0.000000`, no exception (port has no error scopes). Sonnet/Opus fluid ports packed the data into 4 bindings; Haiku's passing run used 7.

## One follow-up turn (console output + first output lines, no reference)

- h55_webgpu_fluid_plain_r3: fixed=True ($0.003)
- o56_webgpu_blur_plain_r2: fixed=True ($0.079)
- h55_webgpu_fluid_plain_r1: fixed=True ($0.007)

## How the traps were handled (all passing ports)
- blur: explicit round-half-to-even (JS) / WGSL round() (which is half-to-even) or integer math; 0 of 30 passing used Math.round.
- hash: Math.imul + >>> 0 (JS); u32 wraps natively in WGSL. Warp shuffle replaced by workgroup memory (0 of 45 WebGPU ports requested the subgroups feature).
- mandel2: Math.fround on every op / Float32Array (JS); WGSL f32.
- dice: BigInt or 32-bit pairs (JS); u32 pairs + manual 64-bit multiply/__umulhi (WGSL).

Total API spend $4.1 at list prices (Haiku 5.5 $0.1/$0.5, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens, as in EP083).
Caveats: small programs (47-90 lines), no real NVIDIA GPU (C reference), WebGPU on a software GPU (limits are the WebGPU defaults every browser uses), famous traps the models may know from training, n = 3 per cell.
