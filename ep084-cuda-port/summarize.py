import json, re, os, statistics as st
R = [json.loads(l) for l in open("results.jsonl")]; F = [json.loads(l) for l in open("fix.jsonl")]
M = ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]; T = ["fluid", "blur", "hash", "mandel2", "dice"]
S = {"runs": len(R), "ok": sum(r["ok"] for r in R), "cost": round(sum(r["cost"] for r in R) + sum(f["cost"] for f in F), 2), "cells": {}, "fix": F}
lines = ["# EP084 DATA (24 Dec 2026, 06:05-06:30 UTC)", "", "Claude ports 5 CUDA programs (each with a classic porting trap) to plain JavaScript (Node.js 26) and to WebGPU (headless Chromium 1254, SwiftShader). One shot, no running the code first; API defaults; n = 3 per cell. Reference = same kernels as serial C (gcc -O2 -ffp-contract=off). Pass = every value equal (fluid: positions within 1e-4; every passing fluid run was in fact identical to all 6 printed digits).", "",
         "| target | model | " + " | ".join(T) + " | total | $/port | median output tokens | WebGPU error checks |", "|---|---|" + "---|" * (len(T) + 4)]
for tg in ["js", "webgpu"]:
    for m in M:
        rr = [r for r in R if r["model"] == m and r["target"] == tg]
        cells = [f'{sum(r["ok"] for r in rr if r["task"] == t)}/3' for t in T]
        chk = "-"
        if tg == "webgpu":
            chk = str(sum(bool(re.search(r"pushErrorScope|getCompilationInfo|uncapturederror|popErrorScope", open(f"runs/{r['tag']}/port.mjs").read())) for r in rr if os.path.exists(f"runs/{r['tag']}/port.mjs"))) + "/15"
        S["cells"][f"{tg}_{m}"] = dict(ok=sum(r["ok"] for r in rr), n=len(rr), cost_per_port=round(sum(r["cost"] for r in rr) / len(rr), 4), errcheck=chk)
        lines.append(f'| {tg} | {m} | ' + " | ".join(cells) + f' | {sum(r["ok"] for r in rr)}/15 | {sum(r["cost"] for r in rr)/len(rr):.4f} | {st.median(r["usage"]["out"] for r in rr):.0f} | {chk} |')
lines += ["", "## Failures (all WebGPU, none was a planted trap)",
 "- o56_webgpu_blur_plain_r2: WGSL did not compile (`vec4<u32> & u32`, no matching overload); createComputePipeline threw GPUPipelineError (loud).",
 "- h55_webgpu_fluid_plain_r1: stop_reason max_tokens at 16,000 output tokens with no text/code (budget used before any code).",
 "- h55_webgpu_fluid_plain_r3: one shader with 11 storage buffers; WebGPU default maxStorageBuffersPerShaderStage = 8. Pipeline invalid (console warnings only), dispatches skipped, readback all zeros: 2,048 lines of `i 0.000000 0.000000`, no exception (port has no error scopes). Sonnet/Opus fluid ports packed the data into 4 bindings; Haiku's passing run used 7.",
 "", "## One follow-up turn (console output + first output lines, no reference)", ""]
for f in F: lines.append(f'- {f["base"]}: fixed={f["ok"]} (${f["cost"]:.3f})')
lines += ["", "## How the traps were handled (all passing ports)",
 "- blur: explicit round-half-to-even (JS) / WGSL round() (which is half-to-even) or integer math; 0 of 30 passing used Math.round.",
 "- hash: Math.imul + >>> 0 (JS); u32 wraps natively in WGSL. Warp shuffle replaced by workgroup memory (0 of 45 WebGPU ports requested the subgroups feature).",
 "- mandel2: Math.fround on every op / Float32Array (JS); WGSL f32.",
 "- dice: BigInt or 32-bit pairs (JS); u32 pairs + manual 64-bit multiply/__umulhi (WGSL).",
 "", f"Total API spend ${S['cost']} at list prices (Haiku 5.5 $0.1/$0.5, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens, as in EP083).",
 "Caveats: small programs (47-90 lines), no real NVIDIA GPU (C reference), WebGPU on a software GPU (limits are the WebGPU defaults every browser uses), famous traps the models may know from training, n = 3 per cell."]
open("DATA.md", "w").write("\n".join(lines) + "\n"); json.dump(S, open("summary.json", "w"), indent=1)
print("\n".join(lines))
