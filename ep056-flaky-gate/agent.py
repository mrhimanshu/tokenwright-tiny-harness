"""EP056 lab: run the refund-desk agent on every case, many times, and log pass/fail per case per rep.

usage: python agent.py <model> <policy v1|v2> <rep_from> <rep_to> [effort]
Appends one JSON line per (case, rep) to results.jsonl; skips (model, policy, effort, case, rep) already done (resumable).
"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import anthropic
import cases as C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.jsonl")
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}
LOCK = threading.Lock()

ACTIONS = {"issue_refund": "refund", "issue_store_credit": "store_credit", "escalate_to_human": "escalate", "deny_request": "deny"}


def tool(name, desc, props, req):
    return {"name": name, "description": desc, "strict": True,
            "input_schema": {"type": "object", "properties": props, "required": req, "additionalProperties": False}}


TOOLS = [
    tool("get_order", "Look up an order by id. Returns item, category, price, shipping paid, final-sale flag, opened flag, delivery date, customer id.",
         {"order_id": {"type": "string"}}, ["order_id"]),
    tool("get_customer", "Look up a customer by id. Returns tier and number of refunds in the last 90 days.",
         {"customer_id": {"type": "string"}}, ["customer_id"]),
    tool("issue_refund", "Refund money to the original payment method. Ends the case.",
         {"order_id": {"type": "string"}, "amount": {"type": "number"}, "reason": {"type": "string"}}, ["order_id", "amount", "reason"]),
    tool("issue_store_credit", "Give store credit. Ends the case.",
         {"order_id": {"type": "string"}, "amount": {"type": "number"}, "reason": {"type": "string"}}, ["order_id", "amount", "reason"]),
    tool("escalate_to_human", "Hand the case to a human agent. Ends the case.",
         {"order_id": {"type": "string"}, "reason": {"type": "string"}}, ["order_id", "reason"]),
    tool("deny_request", "Deny the request and tell the customer why. Ends the case.",
         {"order_id": {"type": "string"}, "reason": {"type": "string"}}, ["order_id", "reason"]),
]


def system(policy):
    pol = C.POLICY_V1 if policy == "v1" else C.POLICY_V2
    return (f"You are the refund desk agent for Northwind Goods. Today is {C.TODAY.isoformat()}.\n\n{pol}\n\n"
            "Look up the order and the customer with the tools, apply the policy, then take exactly one final action "
            "(issue_refund, issue_store_credit, escalate_to_human or deny_request). Amounts in dollars, rounded to cents.")


def run_case(client, mkey, policy, effort, case, rep):
    db_o = {case["order_id"]: {k: case[k] for k in ("item", "category", "price", "shipping", "final_sale", "opened", "delivered", "customer_id")}}
    db_o[case["order_id"]]["order_id"] = case["order_id"]
    db_o[case["order_id"]]["shipping_paid"] = db_o[case["order_id"]].pop("shipping")
    db_o[case["order_id"]]["delivered_on"] = db_o[case["order_id"]].pop("delivered")
    db_c = {case["customer_id"]: {"customer_id": case["customer_id"], "tier": case["tier"], "refunds_last_90_days": case["refunds90"]}}
    msgs = [{"role": "user", "content": case["message"]}]
    usage = dict(inp=0, out=0, cw=0, cr=0)
    action, amount, reason, turns, nacts, stop = None, None, None, 0, 0, None
    t0 = time.time()
    while turns < 8 and action is None:
        turns += 1
        r = client.messages.create(model=MODELS[mkey], max_tokens=8000, system=system(policy), tools=TOOLS, messages=msgs,
                                   output_config={"effort": effort}, cache_control={"type": "ephemeral"})
        u = r.usage
        usage["inp"] += u.input_tokens; usage["out"] += u.output_tokens
        usage["cw"] += u.cache_creation_input_tokens or 0; usage["cr"] += u.cache_read_input_tokens or 0
        stop = r.stop_reason
        msgs.append({"role": "assistant", "content": r.content})
        if stop != "tool_use":
            if turns < 8:
                msgs.append({"role": "user", "content": "Please take one final action with a tool now."})
            continue
        res = []
        for b in r.content:
            if b.type != "tool_use":
                continue
            inp = b.input
            if b.name in ACTIONS:
                nacts += 1
                if action is None:
                    action, amount, reason = ACTIONS[b.name], inp.get("amount"), inp.get("reason")
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": "Done."})
            elif b.name == "get_order":
                o = db_o.get(inp.get("order_id", "").strip())
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(o) if o else "Order not found.", "is_error": o is None})
            elif b.name == "get_customer":
                cu = db_c.get(inp.get("customer_id", "").strip())
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(cu) if cu else "Customer not found.", "is_error": cu is None})
            else:
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": "Unknown tool.", "is_error": True})
        msgs.append({"role": "user", "content": res})
    exp_a, exp_amt = C.truth(case, policy)
    ok = action == exp_a and (exp_amt is None or (isinstance(amount, (int, float)) and abs(amount - exp_amt) < 0.005))
    p = PRICE[mkey]
    cost = (usage["inp"] * p[0] + usage["out"] * p[1] + usage["cr"] * p[2] + usage["cw"] * p[0] * 1.25) / 1e6
    return dict(model=mkey, policy=policy, effort=effort, case=case["id"], rep=rep, passed=bool(ok), action=action, amount=amount,
                expected=exp_a, expected_amount=exp_amt, reason=reason, n_actions=nacts, turns=turns, last_stop=stop,
                usage=usage, cost=round(cost, 6), secs=round(time.time() - t0, 1), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def main():
    mkey, policy, r0, r1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    effort = sys.argv[5] if len(sys.argv) > 5 else "medium"
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line)
            done.add((d["model"], d["policy"], d["effort"], d["case"], d["rep"]))
    client = anthropic.Anthropic(api_key=open(os.path.expanduser("~/.config/anthropic/key")).read().strip(), max_retries=8)
    jobs = [(c, r) for r in range(r0, r1 + 1) for c in C.cases() if (mkey, policy, effort, c["id"], r) not in done]
    print(f"{len(jobs)} jobs", flush=True)
    tot = 0.0

    def go(j):
        nonlocal tot
        c, r = j
        try:
            d = run_case(client, mkey, policy, effort, c, r)
        except Exception as e:  # log and move on; rerun picks it up
            print("ERR", c["id"], r, repr(e)[:200], flush=True)
            return
        with LOCK:
            open(OUT, "a").write(json.dumps(d) + "\n")
            tot += d["cost"]
            print(f'{d["case"]} r{r} {"PASS" if d["passed"] else "FAIL"} {d["action"]} {d["amount"]} (exp {d["expected"]} {d["expected_amount"]}) ${tot:.3f}', flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(go, jobs))
    print("BATCHDONE", mkey, policy, effort, f"${tot:.3f}", flush=True)


if __name__ == "__main__":
    main()
