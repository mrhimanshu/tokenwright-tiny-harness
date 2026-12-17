"""Step 1: write how a developer would SAY each typed spec out loud (two styles), with Claude Sonnet 5.5.
  dictated = a careful developer reading their request aloud: every rule kept, in order, no symbols, code said in words.
  ramble   = a developer thinking out loud into the mic: fillers, rules in a natural (not list) order, one self-correction
             whose FINAL version matches the spec. Every rule still present.
Then a second Sonnet call checks each spoken text against the spec (KEPT / MISSING: ...). Output: spoken.json"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS
C = anthropic.Anthropic()
M = "claude-sonnet-5-5"
OUT = os.path.join(HERE, "spoken.json")

STYLE = {
 "dictated": ("Rewrite this coding request exactly as a careful developer would SAY it out loud to a voice assistant, reading it from their notes. "
              "Keep every rule, example and number, in the same order. No markdown, no bullet points, no backticks, no symbols: say symbols as words the way people "
              "speak them (for example 'a hash sign', 'three asterisks', 'K I B', 'underscore', 'a semicolon'). Say the function name naturally (for example "
              "'a function called format bytes' or 'format underscore bytes', whichever a developer would say). Plain spoken sentences only."),
 "ramble": ("Rewrite this coding request as a developer thinking out loud into a microphone while asking a voice coding assistant for it. "
            "Natural speech: a few fillers (um, so, okay, like), sentences that restart, rules mentioned in a natural order rather than a list. Include exactly ONE "
            "self-correction where the speaker first says a detail wrong and then corrects it ('no wait, make that ...'); the corrected version must match the spec. "
            "Every rule, example and number from the spec must still be said somewhere. No markdown, no symbols: say symbols as words. Say the function name naturally."),
}


def text(r):
    return "".join(getattr(b, "text", "") for b in r.content).strip()


def ask(prompt, mt=3000):
    r = C.messages.create(model=M, max_tokens=mt, messages=[{"role": "user", "content": prompt}])
    return text(r), r.usage


def main():
    data = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for t in TASKS:
        for style, instr in STYLE.items():
            key = f"{t['id']}:{style}"
            if key in data and data[key].get("check", "").startswith("KEPT"):
                continue
            for attempt in range(3):
                spoken, u1 = ask(f"{instr}\n\nReply with ONLY the spoken words, nothing else.\n\nREQUEST:\n{t['spec']}")
                chk, u2 = ask("Here is a written coding spec and a spoken version of it. Does the spoken version still state EVERY rule, example and number of the "
                              "spec (ignoring self-corrections whose final version matches)? Answer 'KEPT' or 'MISSING: <what>' on the first line.\n\n"
                              f"SPEC:\n{t['spec']}\n\nSPOKEN:\n{spoken}", 1500)
                ok = re.match(r"\W*KEPT", chk) is not None
                data[key] = dict(spoken=spoken, check=("KEPT" if ok else chk[:300]), attempt=attempt)
                print(key, "attempt", attempt, "KEPT" if ok else chk[:120].replace("\n", " "), flush=True)
                json.dump(data, open(OUT, "w"), indent=1)
                if ok:
                    break


if __name__ == "__main__":
    main()
