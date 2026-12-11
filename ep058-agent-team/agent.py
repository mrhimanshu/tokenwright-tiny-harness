"""EP058 lab: one Claude agent vs a team of 16 on the same toy-car drag puzzle, same simulation budget.

usage: python agent.py <arm> <model> <rep_from> <rep_to>
arms: solo (1 agent, 48 sims), specialists (4 region agents, local metric only, 12 local sims each, then combined),
      crowd16 (16 agents x 3 sims, no sharing), team16 (16 agents in 4 teams, 3 rounds, shared board = 48 sims),
      surrogate (1 agent, 100 free surrogate predictions + 4 real sims)
Appends one JSON line per run to results.jsonl (resumable: skips (arm, model, rep) already done)."""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import anthropic
from car import evaluate, KNOBS, REGIONS
import surrogate as S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.jsonl")
TRACE = os.path.join(HERE, "traces"); os.makedirs(TRACE, exist_ok=True)
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
PRICE = {"haiku": (0.10, 0.50, 0.01, 0.125), "sonnet": (2.0, 10.0, 0.10, 2.5), "opus": (4.0, 20.0, 0.20, 5.0)}  # in, out, cache read, cache write per M
LOCK = threading.Lock()
BUDGET = 48

CAR = ("You are an aerodynamics engineer optimising the body shape of a car in a drag simulator.\n"
       "The shape has 8 knobs in 4 regions, each a number from -1 to 1 (0 = the current production car):\n"
       "- nose: nose_slope, nose_radius\n- wheels: arch_lip, wheel_spat\n- corners: pillar_round, rear_taper\n"
       "- rear: spoiler_angle, diffuser_angle\n"
       "The production car (all knobs 0) has 350 drag counts (Cd x 1000). Lower is better. A full-car simulation returns the "
       "total drag and each region's local pressure loss (the 4 local numbers are 87.5 each on the production car). "
       "Regions can interact: the airflow off one region reaches the next. Simulations are expensive, so plan each one.")

def knob_props(keys):
    return {k: {"type": "number", "description": "from -1 to 1"} for k in keys}

def tool(name, desc, props, req):
    return {"name": name, "description": desc, "strict": True,
            "input_schema": {"type": "object", "properties": props, "required": req, "additionalProperties": False}}

SIM = tool("run_sim", "Run one full-car simulation of a design. Returns total drag (counts), the 4 local pressure losses and simulations left.",
           knob_props(KNOBS), KNOBS)
FINISH = tool("finish", "Stop and report your best design (the one you want built).", knob_props(KNOBS), KNOBS)
PRED = tool("predict_drag", "Instant drag prediction from a fast surrogate model (a fitted approximation of the simulator). Free to call.",
            knob_props(KNOBS), KNOBS)

def text_of(r): return "".join(getattr(b, "text", "") for b in r.content)

class Meter:
    def __init__(s, mkey): s.mkey, s.u = mkey, dict(inp=0, out=0, cr=0, cw=0, calls=0)
    def add(s, r):
        u = r.usage
        with LOCK:
            s.u["inp"] += u.input_tokens; s.u["out"] += u.output_tokens; s.u["calls"] += 1
            s.u["cr"] += getattr(u, "cache_read_input_tokens", 0) or 0; s.u["cw"] += getattr(u, "cache_creation_input_tokens", 0) or 0
    def cost(s):
        p = PRICE[s.mkey]; u = s.u
        return round((u["inp"]*p[0] + u["out"]*p[1] + u["cr"]*p[2] + u["cw"]*p[3]) / 1e6, 5)

def call(client, meter, **kw):
    for i in range(6):
        try:
            r = client.messages.create(model=MODELS[meter.mkey], max_tokens=16000, **kw)
            meter.add(r); return r
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            if isinstance(e, anthropic.BadRequestError): raise
            time.sleep(5 * (i + 1))
    raise RuntimeError("API failed 6 times")

def clamp(d, keys=KNOBS): return {k: max(-1.0, min(1.0, float(d.get(k, 0.0)))) for k in keys}

def tool_loop(client, meter, system, user, tools, budget, handlers, max_turns):
    """Generic agent loop. handlers[name](input) -> (result_dict, counts_as_sim). Returns log of sims and final design."""
    msgs = [{"role": "user", "content": user}]
    sims, final, turns, stop = 0, None, 0, None
    while turns < max_turns:
        turns += 1
        r = call(client, meter, system=system, tools=tools, messages=msgs)
        msgs.append({"role": "assistant", "content": r.content})
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses: stop = "no_tool"; break
        res = []
        for b in uses:
            if b.name == "finish":
                final = clamp(b.input); res.append({"type": "tool_result", "tool_use_id": b.id, "content": "ok"}); continue
            out, is_sim = handlers[b.name](b.input)
            if is_sim:
                if sims >= budget:
                    out = {"error": "no simulations left; call finish"}
                else:
                    sims += 1; out["simulations_left"] = budget - sims
            res.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(out)})
        msgs.append({"role": "user", "content": res})
        if final is not None: stop = "finish"; break
    return dict(sims=sims, final=final, turns=turns, stop=stop, msgs=msgs)

def sim_handler(log, who):
    def h(inp):
        x = clamp(inp); e = evaluate(x)
        with LOCK: log.append(dict(who=who, x=x, drag=e["drag"], local=e["local"], t=time.time()))
        return {"drag": e["drag"], "local_pressure_loss": e["local"]}, True
    return h

def run_solo(client, meter, budget=BUDGET, who="solo", log=None):
    log = [] if log is None else log
    user = (f"You have {budget} full-car simulations. Find the lowest-drag design you can. "
            "Call run_sim to test designs, then call finish with your best design.")
    o = tool_loop(client, meter, CAR, user, [SIM, FINISH], budget, {"run_sim": sim_handler(log, who)}, budget + 12)
    return o, log

def run_specialists(client, meter):
    log, picks, outs = [], {}, {}
    def one(region):
        keys = REGIONS[region]
        loc_tool = tool("run_local_sim", f"Simulate your {region} region only (the rest of the car stays production). Returns the {region} local pressure loss and simulations left.",
                        knob_props(keys), keys)
        best = [None]
        def h(inp):
            x = clamp(inp, keys); full = {k: 0.0 for k in KNOBS}; full.update(x)
            e = evaluate(full); val = e["local"][region]
            with LOCK: log.append(dict(who=region, x=full, local=val, drag_hidden=e["drag"], t=time.time()))
            if best[0] is None or val < best[0][0]: best[0] = (val, x)
            return {f"{region}_local_pressure_loss": val}, True
        system = (CAR + f"\n\nYou are the {region} specialist on a team of four (nose, wheels, corners, rear). You only control "
                  f"{', '.join(keys)} and your simulator only reports the {region} local pressure loss (87.5 on the production car). "
                  "Your edits will be combined with the other specialists' edits into one car.")
        user = "You have 12 local simulations. Minimise your region's local pressure loss, then call finish with your best knob values (other knobs 0)."
        o = tool_loop(client, meter, system, user, [loc_tool, FINISH], 12, {"run_local_sim": h}, 24)
        pick = {k: (o["final"] or {}).get(k) for k in keys} if o["final"] else None
        if pick is None or any(v is None for v in pick.values()): pick = best[0][1] if best[0] else {k: 0.0 for k in keys}
        return region, pick, o
    with ThreadPoolExecutor(4) as ex:
        for region, pick, o in ex.map(one, REGIONS):
            picks[region] = pick; outs[region] = dict(sims=o["sims"], turns=o["turns"], stop=o["stop"])
    combined = {}
    for p in picks.values(): combined.update(p)
    combined = clamp(combined)
    e = evaluate(combined)
    log.append(dict(who="combined", x=combined, drag=e["drag"], local=e["local"], t=time.time()))
    return dict(final=combined, final_drag=e["drag"], final_local=e["local"], sims=sum(v["sims"] for v in outs.values()) + 1, agents=outs), log

def run_crowd(client, meter):
    log, outs = [], []
    with ThreadPoolExecutor(16) as ex:
        futs = [ex.submit(run_solo, client, meter, 3, f"a{i}", log) for i in range(16)]
        for f in futs: o, _ = f.result(); outs.append(dict(sims=o["sims"], stop=o["stop"], final=o["final"]))
    return dict(sims=len(log), agents=outs), log

TEAM_ROLES = []
for t in range(4):
    TEAM_ROLES.append((f"T{t+1}-lead", t, "lead", "the whole car: combine your team's and other teams' best ideas"))
    for focus in ["nose", "wheels + corners", "rear"]:
        TEAM_ROLES.append((f"T{t+1}-{focus.split()[0]}", t, "member", f"the {focus} knobs (you may still set any knob)"))

SUBMIT = tool("submit_design", "Submit the one design you want simulated this round, plus a one-line note for the shared board.",
              dict(knob_props(KNOBS), note={"type": "string", "description": "one short finding or plan for the other agents"}), KNOBS + ["note"])

DIVERSE = ("\n\nRULES FOR THE TEAM: each of the 16 slots per round is precious. Never submit a design that is already on the board, "
           "and assume your teammates will copy the current best, so don't: start from the best design and change something nobody has tried yet "
           "(use your agent name to pick a different direction or step size from your teammates). Leads may combine two good changes.")

def run_team(client, meter, rounds=3, diverse=False):
    log, board = [], []
    def one(role, rnd):
        name, team, kind, focus = role
        system = (CAR + f"\n\nYou are agent {name}, one of 16 agents in 4 teams of 4 (a lead + 3 region agents) working on the same car. "
                  f"You focus on {focus}. Every round each agent submits ONE design; all 16 are simulated in parallel and posted to a shared "
                  f"message board that every agent reads. There are {rounds} rounds ({rounds*16} simulations in total). The team's result is the "
                  "best design anyone finds." + (DIVERSE if diverse else ""))
        if board:
            rows = "\n".join(f"r{b['round']} {b['who']}: drag {b['drag']} local {json.dumps(b['local'])} knobs {json.dumps({k: round(v, 3) for k, v in b['x'].items()})} note: {b['note']}"
                             for b in sorted(board, key=lambda b: b["drag"]))
            user = f"Round {rnd} of {rounds}. Shared board, all {len(board)} results so far, best first:\n{rows}\n\nSubmit your design for this round."
        else:
            user = f"Round 1 of {rounds}. The board is empty. Submit your first design."
        # Haiku 5.5 accepts a forced tool call; Sonnet/Opus 5.5 (adaptive thinking) only take tool_choice auto
        tc = {"type": "tool", "name": "submit_design"} if meter.mkey == "haiku" else {"type": "auto"}
        b = None
        for _ in range(3):
            r = call(client, meter, system=system, tools=[SUBMIT], tool_choice=tc,
                     messages=[{"role": "user", "content": user + "\nCall submit_design now."}])
            b = next((b for b in r.content if b.type == "tool_use"), None)
            if b: break
        inp = b.input if b else {}
        x = clamp(inp); e = evaluate(x)
        return dict(who=name, round=rnd, x=x, drag=e["drag"], local=e["local"], note=str(inp.get("note", ""))[:200], t=time.time())
    for rnd in range(1, rounds + 1):
        with ThreadPoolExecutor(16) as ex:
            res = list(ex.map(lambda ro: one(ro, rnd), TEAM_ROLES))
        board.extend(res); log.extend(res)
    return dict(sims=len(log)), log

def run_surrogate(client, meter):
    log, preds = [], []
    def ph(inp):
        x = clamp(inp); p = S.predict(x)
        with LOCK: preds.append(dict(x=x, pred=p, true_hidden=evaluate(x)["drag"]))
        if len(preds) > 100: return {"error": "surrogate call limit reached"}, False
        return {"predicted_drag": p}, False
    user = ("You have a fast surrogate model (predict_drag, free, up to 100 calls) fitted to earlier simulations, and only 4 real "
            "full-car simulations (run_sim). Find the lowest-drag design you can, then call finish with the design you want built.")
    o = tool_loop(client, meter, CAR, user, [PRED, SIM, FINISH], 4, {"run_sim": sim_handler(log, "surrogate"), "predict_drag": ph}, 140)
    return dict(sims=o["sims"], final=o["final"], stop=o["stop"], turns=o["turns"], n_preds=len(preds), preds=preds), log

def main():
    arm, mkey, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line); done.add((d["arm"], d["model"], d["rep"]))
    client = anthropic.Anthropic(api_key=open(os.path.expanduser("~/.config/anthropic/key")).read().strip())
    for rep in range(a, b):
        if (arm, mkey, rep) in done: continue
        meter = Meter(mkey); t0 = time.time()
        if arm == "solo":
            o, log = run_solo(client, meter); info = dict(sims=o["sims"], stop=o["stop"], turns=o["turns"], final=o["final"])
        elif arm == "specialists": info, log = run_specialists(client, meter)
        elif arm == "crowd16": info, log = run_crowd(client, meter)
        elif arm == "team16": info, log = run_team(client, meter)
        elif arm == "team16x": info, log = run_team(client, meter, diverse=True)
        elif arm == "team16r6": info, log = run_team(client, meter, rounds=6)
        elif arm == "surrogate": info, log = run_surrogate(client, meter)
        else: raise SystemExit("unknown arm")
        wall = time.time() - t0
        sims = [l for l in log if "drag" in l]
        best = min(sims, key=lambda l: l["drag"]) if sims else None
        final = info.get("final")
        final_drag = info.get("final_drag") or (evaluate(final)["drag"] if final else None)
        row = dict(arm=arm, model=mkey, rep=rep, wall_s=round(wall, 1), best_drag=best["drag"] if best else None,
                   best_x=best["x"] if best else None, final_drag=final_drag, usage=meter.u, cost=meter.cost(),
                   info={k: v for k, v in info.items() if k != "preds"}, ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        if arm == "surrogate" and final: row["final_pred"] = S.predict(final)
        with open(os.path.join(TRACE, f"{arm}_{mkey}_{rep}.json"), "w") as f:
            json.dump(dict(row=row, log=log, preds=info.get("preds")), f)
        with LOCK, open(OUT, "a") as f: f.write(json.dumps(row) + "\n")
        print(arm, mkey, rep, "best", row["best_drag"], "final", final_drag, "wall", row["wall_s"], "cost", row["cost"], flush=True)

if __name__ == "__main__":
    main()
