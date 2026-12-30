// The 7 app descriptions (what a person would type on a phone) + the test ids our robot needs + hidden checks.
// Each check gets a helper object h and returns {ok, saw}. `act` and `want` are the plain-English bug report for the fix round.
export const APPS = {
  tip: {
    desc: "Tip calculator. I enter the bill, the tip percent and how many people, and it shows what each person pays.",
    ids: { bill: "bill amount input", tip: "tip percent input (a number like 20)", people: "number of people input",
           each: "the amount each person pays", calc: "OPTIONAL: a calculate button, only if your app needs one" },
    checks: [
      { id: "basic", kind: "happy", act: "entered a $100 bill, 20% tip, 4 people", want: "30.00 each",
        run: async h => { await h.fill("bill", "100"); await h.fill("tip", "20"); await h.fill("people", "4"); await h.maybe("calc");
          const v = await h.num("each"); return { ok: h.near(v, 30, 0.006), saw: await h.text("each") }; } },
      { id: "basic2", kind: "happy", act: "entered $85.50, 18% tip, 3 people", want: "33.63 each",
        run: async h => { await h.fill("bill", "85.50"); await h.fill("tip", "18"); await h.fill("people", "3"); await h.maybe("calc");
          const v = await h.num("each"); return { ok: h.near(v, 33.63, 0.006), saw: await h.text("each") }; } },
      { id: "cents", kind: "edge", act: "entered a $10 bill, 15% tip, 3 people", want: "3.83 each (or 3.84 rounded up), shown as money (two decimals)",
        run: async h => { await h.fill("bill", "10"); await h.fill("tip", "15"); await h.fill("people", "3"); await h.maybe("calc");
          const t = await h.text("each"); const v = h.parse(t); const dec = (t.match(/\d+\.(\d+)/) || [, ""])[1].length;
          return { ok: (h.near(v, 3.83, 0.006) || h.near(v, 3.84, 0.006)) && dec <= 2, saw: t }; } },  // rounding up on purpose is fine
      { id: "zero_people", kind: "edge", act: "entered a $60 bill, 20% tip and 0 people", want: "a sensible message or nothing, not NaN or Infinity",
        run: async h => { await h.fill("bill", "60"); await h.fill("tip", "20"); await h.fill("people", "0"); await h.maybe("calc");
          const t = await h.text("each"); return { ok: !/nan|infinity|undefined/i.test(t) && !h.errors.length, saw: t + (h.errors.length ? " | page error: " + h.errors[0] : "") }; } },
      { id: "change", kind: "edge", act: "entered $100, 20%, 4 people, then changed people to 2", want: "60.00 each after the change",
        run: async h => { await h.fill("bill", "100"); await h.fill("tip", "20"); await h.fill("people", "4"); await h.maybe("calc");
          await h.fill("people", "2"); await h.maybe("calc"); const v = await h.num("each"); return { ok: h.near(v, 60, 0.006), saw: await h.text("each") }; } },
    ],
  },
  list: {
    desc: "Shopping list. I add items, tick them off when they're in the basket, delete ones I don't need, and it shows how many are left. It should still be there when I open it again tomorrow.",
    ids: { "new-item": "text input for a new item", add: "add button", item: "each item row (one element per item)",
           toggle: "inside each item row: the control that ticks it off", delete: "inside each item row: the delete control",
           left: "how many items are not ticked off yet" },
    checks: [
      { id: "add3", kind: "happy", act: "added milk, eggs and bread", want: "3 items and 3 left",
        run: async h => { for (const x of ["milk", "eggs", "bread"]) { await h.fill("new-item", x); await h.click("add"); }
          const n = await h.count("item"), l = await h.num("left"); return { ok: n === 3 && l === 3, saw: `${n} items, left shows "${await h.text("left")}"` }; } },
      { id: "tick", kind: "happy", act: "added milk, eggs, bread and ticked off eggs", want: "3 items and 2 left",
        run: async h => { for (const x of ["milk", "eggs", "bread"]) { await h.fill("new-item", x); await h.click("add"); }
          await h.inRow("item", "eggs", "toggle"); const n = await h.count("item"), l = await h.num("left");
          return { ok: n === 3 && l === 2, saw: `${n} items, left shows "${await h.text("left")}"` }; } },
      { id: "delete", kind: "happy", act: "added milk, eggs, bread, ticked eggs, then deleted milk", want: "eggs and bread left in the list, 1 left to buy",
        run: async h => { for (const x of ["milk", "eggs", "bread"]) { await h.fill("new-item", x); await h.click("add"); }
          await h.inRow("item", "eggs", "toggle"); await h.inRow("item", "milk", "delete");
          const rows = await h.texts("item"), l = await h.num("left");
          const ok = rows.length === 2 && rows.some(r => /eggs/i.test(r)) && rows.some(r => /bread/i.test(r)) && l === 1;
          return { ok, saw: `rows [${rows.map(r => r.trim().slice(0, 20)).join(", ")}], left "${await h.text("left")}"` }; } },
      { id: "reopen", kind: "edge", act: "added milk, eggs, bread, ticked eggs, closed the app and opened it again", want: "the same 3 items with eggs still ticked (2 left)",
        run: async h => { for (const x of ["milk", "eggs", "bread"]) { await h.fill("new-item", x); await h.click("add"); }
          await h.inRow("item", "eggs", "toggle"); await h.reopen();
          const n = await h.count("item"), l = await h.num("left"); return { ok: n === 3 && l === 2, saw: `${n} items, left shows "${await h.text("left")}"` }; } },
      { id: "blank", kind: "edge", act: "added milk, then pressed add with an empty box and with only spaces", want: "still just 1 item, no blank rows",
        run: async h => { await h.fill("new-item", "milk"); await h.click("add"); await h.fill("new-item", ""); await h.click("add");
          await h.fill("new-item", "   "); await h.click("add"); const n = await h.count("item"); return { ok: n === 1, saw: `${n} items` }; } },
    ],
  },
  stopwatch: {
    desc: "Stopwatch with start, pause, reset, and a lap button that lists the lap times.",
    ids: { time: "the running time display", start: "start button (also resumes after pause)", pause: "pause button",
           reset: "reset button", lap: "lap button", "lap-row": "each recorded lap (one element per lap)" },
    clock: true,
    checks: [
      { id: "runs", kind: "happy", act: "pressed start and waited 3.2 seconds", want: "about 3.2 seconds on the display",
        run: async h => { await h.click("start"); await h.wait(3200); const v = h.secs(await h.text("time")); return { ok: h.near(v, 3.2, 0.15), saw: await h.text("time") }; } },
      { id: "pause", kind: "happy", act: "started, paused at 3.2 seconds, then waited 5 seconds", want: "the time to stay at about 3.2",
        run: async h => { await h.click("start"); await h.wait(3200); await h.click("pause"); const a = h.secs(await h.text("time")); await h.wait(5000);
          const b = h.secs(await h.text("time")); return { ok: h.near(b, 3.2, 0.15) && h.near(a, b, 0.05), saw: await h.text("time") }; } },
      { id: "resume", kind: "edge", act: "started, paused at 3.2 s, waited 5 s, pressed start again and waited 1 s", want: "about 4.2 seconds (carry on, not restart)",
        run: async h => { await h.click("start"); await h.wait(3200); await h.click("pause"); await h.wait(5000); await h.click("start"); await h.wait(1000);
          const v = h.secs(await h.text("time")); return { ok: h.near(v, 4.2, 0.15), saw: await h.text("time") }; } },
      { id: "double_start", kind: "edge", act: "tapped start twice by accident and waited 2 seconds", want: "about 2 seconds, not faster",
        run: async h => { await h.click("start"); await h.click("start"); await h.wait(2000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 2, 0.15), saw: await h.text("time") }; } },
      { id: "laps_reset", kind: "edge", act: "started, pressed lap at 2 s and 3.5 s, paused, pressed reset", want: "2 laps listed before reset, then 0 time and no laps",
        run: async h => { await h.click("start"); await h.wait(2000); await h.click("lap"); await h.wait(1500); await h.click("lap");
          const n1 = await h.count("lap-row"); await h.click("pause"); await h.click("reset"); const n2 = await h.count("lap-row"); const v = h.secs(await h.text("time"));
          return { ok: n1 === 2 && n2 === 0 && h.near(v, 0, 0.01), saw: `${n1} laps before reset; after reset ${n2} laps, time "${await h.text("time")}"` }; } },
      { id: "minutes", kind: "edge", act: "started it and let it run for 75 seconds", want: "1 minute 15 seconds",
        run: async h => { await h.click("start"); await h.wait(75000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 75, 0.3), saw: await h.text("time") }; } },
    ],
  },
  convert: {
    desc: "Kilometres to miles converter that works both ways: type in either box and the other one updates.",
    ids: { km: "kilometres input", miles: "miles input" },
    checks: [
      { id: "km", kind: "happy", act: "typed 10 in kilometres", want: "6.21 miles",
        run: async h => { await h.type("km", "10"); const v = await h.num("miles"); return { ok: h.near(v, 6.21, 0.006), saw: await h.text("miles") }; } },
      { id: "miles", kind: "happy", act: "typed 26.2 in miles", want: "42.16 km",
        run: async h => { await h.type("miles", "26.2"); const v = await h.num("km"); return { ok: h.near(v, 42.16, 0.006), saw: await h.text("km") }; } },
      { id: "decimal", kind: "edge", act: "typed 1.5 in kilometres", want: "0.93 miles",
        run: async h => { await h.type("km", "1.5"); const v = await h.num("miles"); return { ok: h.near(v, 0.93, 0.006), saw: await h.text("miles") }; } },
      { id: "clear", kind: "edge", act: "typed 10 in kilometres, then deleted it", want: "the miles box to clear too (not NaN, not the old 6.21)",
        run: async h => { await h.type("km", "10"); await h.clear("km"); const t = await h.text("miles"); const v = h.parse(t);
          return { ok: !/nan/i.test(t) && (t.trim() === "" || v === 0), saw: JSON.stringify(t) }; } },
      { id: "switch", kind: "edge", act: "typed 10 in km, then typed 1 in miles", want: "1.61 km, and my 1 in the miles box left as I typed it",
        run: async h => { await h.type("km", "10"); await h.type("miles", "1"); const k = await h.num("km"), m = await h.text("miles");
          return { ok: h.near(k, 1.61, 0.006) && m.trim() === "1", saw: `km "${await h.text("km")}", miles "${m}"` }; } },
    ],
  },
  water: {
    desc: "Water tracker: tap plus for each glass, minus if I tapped by mistake. Goal is 8 glasses a day. Show my progress, and remember today's count if I close it.",
    ids: { plus: "plus button", minus: "minus button", count: "glasses drunk today", progress: "progress toward the goal, as a percent" },
    clock: true,
    checks: [
      { id: "count", kind: "happy", act: "tapped plus 3 times", want: "3 glasses",
        run: async h => { await h.tap("plus", 3); const v = await h.num("count"); return { ok: v === 3, saw: await h.text("count") }; } },
      { id: "progress", kind: "happy", act: "tapped plus 4 times", want: "50% progress",
        run: async h => { await h.tap("plus", 4); const v = await h.num("progress"); return { ok: h.near(v, 50, 0.5), saw: await h.text("progress") }; } },
      { id: "below_zero", kind: "edge", act: "tapped minus with 0 glasses", want: "still 0, not -1",
        run: async h => { await h.tap("minus", 1); const v = await h.num("count"); return { ok: v === 0, saw: await h.text("count") }; } },
      { id: "reopen", kind: "edge", act: "tapped plus 5 times, closed it and opened it again", want: "5 glasses",
        run: async h => { await h.tap("plus", 5); await h.reopen(); const v = await h.num("count"); return { ok: v === 5, saw: await h.text("count") }; } },
      { id: "over_goal", kind: "edge", act: "drank 10 glasses (tapped plus 10 times)", want: "10 glasses counted",
        run: async h => { await h.tap("plus", 10); const v = await h.num("count"); return { ok: v === 10, saw: await h.text("count") }; } },
      { id: "new_day", kind: "edge", act: "logged 3 glasses at 11:58 pm, then opened the app the next morning", want: "0 glasses for the new day",
        run: async h => { await h.tap("plus", 3); await h.nextMorning(); const v = await h.num("count"); return { ok: v === 0, saw: await h.text("count") }; } },
    ],
  },
  split: {
    desc: "Split trip costs between friends: add who paid how much and for what, then show what each person owes or gets back so it's even.",
    ids: { payer: "name of who paid", amount: "how much they paid", what: "OPTIONAL: what it was for", add: "add button",
           balance: "one row per person; give each row data-name=\"<person's name>\" and data-amount=\"<their balance as a plain number: positive = gets money back, negative = owes>\"" },
    checks: [
      { id: "basic", kind: "happy", act: "added Ann paid 90 for the hotel, Ben 30 for food, Cat 30 for fuel", want: "Ann gets back 40, Ben owes 20, Cat owes 20",
        run: async h => { await h.pay("Ann", "90", "hotel"); await h.pay("Ben", "30", "food"); await h.pay("Cat", "30", "fuel");
          const b = await h.balances(); return { ok: h.bal(b, { Ann: 40, Ben: -20, Cat: -20 }), saw: JSON.stringify(b) }; } },
      { id: "same_payer", kind: "edge", act: "added Ann 90, Ben 30, then Ann paid another 30", want: "two people: Ann gets back 45, Ben owes 45",
        run: async h => { await h.pay("Ann", "90", "hotel"); await h.pay("Ben", "30", "food"); await h.pay("Ann", "30", "fuel");
          const b = await h.balances(); return { ok: h.bal(b, { Ann: 45, Ben: -45 }), saw: JSON.stringify(b) }; } },
      { id: "thirds", kind: "edge", act: "added Ann paid 100, Ben 0.01, Cat 0.01", want: "balances that add up to zero, to the cent (Ann about +66.66)",
        run: async h => { await h.pay("Ann", "100", "boat"); await h.pay("Ben", "0.01", "gum"); await h.pay("Cat", "0.01", "gum");
          const b = await h.balances(); const s = Object.values(b).reduce((a, x) => a + x, 0);
          const ok = Object.keys(b).length === 3 && Math.abs(s) <= 0.011 && h.near(b.Ann, 66.66, 0.011) && Object.values(b).every(x => Math.abs(x * 100 - Math.round(x * 100)) < 1e-6);
          return { ok, saw: JSON.stringify(b) }; } },
      { id: "bad_amount", kind: "edge", act: "added Ann paid 90, then tried Ben with the amount left empty and with 'abc'", want: "only Ann's 90 counted, no NaN",
        run: async h => { await h.pay("Ann", "90", "hotel"); await h.pay("Ben", "", "food"); await h.pay("Ben", "abc", "food");
          const b = await h.balances(); const raw = await h.texts("balance");
          const ok = !raw.some(t => /nan/i.test(t)) && Object.values(b).every(Number.isFinite) && (h.bal(b, { Ann: 0 }) || h.bal(b, { Ann: 45, Ben: -45 }));
          return { ok, saw: JSON.stringify(b) + " " + JSON.stringify(raw).slice(0, 120) }; } },
    ],
  },
  timer: {
    desc: "A 25-minute focus timer with start, pause and reset. When it reaches zero it should say Done.",
    ids: { time: "the time left display (minutes:seconds)", start: "start button (also resumes after pause)", pause: "pause button", reset: "reset button" },
    clock: true,
    checks: [
      { id: "initial", kind: "happy", act: "opened it", want: "25:00",
        run: async h => { const v = h.secs(await h.text("time")); return { ok: h.near(v, 1500, 0.5), saw: await h.text("time") }; } },
      { id: "counts", kind: "happy", act: "pressed start and waited one minute", want: "24:00",
        run: async h => { await h.click("start"); await h.wait(60000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 1440, 1.01), saw: await h.text("time") }; } },
      { id: "pause", kind: "happy", act: "started, paused after a minute, waited 30 seconds", want: "still 24:00",
        run: async h => { await h.click("start"); await h.wait(60000); await h.click("pause"); await h.wait(30000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 1440, 1.01), saw: await h.text("time") }; } },
      { id: "done", kind: "edge", act: "started it and waited 25 minutes 10 seconds", want: "00:00 and the word Done (no negative time)",
        run: async h => { await h.click("start"); await h.wait(1510000); const t = await h.text("time"); const v = h.secs(t); const done = /done/i.test(await h.bodyText());
          return { ok: done && (h.near(v, 0, 0.01) || !/\d/.test(t)) && !/-/.test(t), saw: `time "${t}", Done shown: ${done}` }; } },
      { id: "double_start", kind: "edge", act: "tapped start twice by accident and waited 10 seconds", want: "24:50, not faster",
        run: async h => { await h.click("start"); await h.click("start"); await h.wait(10000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 1490, 1.01), saw: await h.text("time") }; } },
      { id: "reset", kind: "edge", act: "started, waited 10 seconds, pressed reset, then waited 5 more seconds", want: "back to 25:00 and staying there",
        run: async h => { await h.click("start"); await h.wait(10000); await h.click("reset"); await h.wait(5000); const v = h.secs(await h.text("time")); return { ok: h.near(v, 1500, 0.5), saw: await h.text("time") }; } },
    ],
  },
};

// Follow-up change requests (the "tell Codex what to change" loop). A = a feature for this app, B = the same generic ask for every app.
const DARK = { ask: "Add a dark mode toggle button (data-testid=\"theme\") and remember my choice next time I open the app.", id: "dark",
  act: "tapped the dark mode toggle, closed the app and opened it again", want: "a dark background that stays dark after reopening",
  run: async h => { const a = await h.bg(); await h.click("theme"); const b = await h.bg(); await h.reopen(); const c = await h.bg();
    return { ok: a > 0.5 && b < 0.3 && c < 0.3 || (a < 0.3 && b > 0.5 && c > 0.5), saw: `background luminance before ${a.toFixed(2)}, after tap ${b.toFixed(2)}, after reopening ${c.toFixed(2)}` }; } };
export const CHANGES = {
  tip: { ask: "Add quick buttons for 10%, 15% and 20% tips (data-testid \"tip-10\", \"tip-15\", \"tip-20\"). I should still be able to type my own percent.", id: "quick_tip",
    act: "entered a $100 bill, 1 person and tapped the 15% button", want: "115.00",
    run: async h => { await h.fill("bill", "100"); await h.fill("people", "1"); await h.click("tip-15"); await h.maybe("calc"); const v = await h.num("each"); return { ok: h.near(v, 115, 0.006), saw: await h.text("each") }; } },
  list: { ask: "Add a button that clears all ticked items at once (data-testid \"clear-done\").", id: "clear_done",
    act: "added milk, eggs, bread, ticked eggs, tapped clear ticked, then reopened the app", want: "milk and bread left, 2 left, still after reopening",
    run: async h => { for (const x of ["milk", "eggs", "bread"]) { await h.fill("new-item", x); await h.click("add"); }
      await h.inRow("item", "eggs", "toggle"); await h.click("clear-done"); const n1 = await h.count("item"); await h.reopen(); const n = await h.count("item"), l = await h.num("left");
      return { ok: n1 === 2 && n === 2 && l === 2, saw: `${n1} items after clearing, ${n} after reopening, left "${await h.text("left")}"` }; } },
  stopwatch: { ask: "Each lap row should show that lap's own time (time since the previous lap), not the running total.", id: "lap_split",
    act: "started, pressed lap at 2 s and again at 3.5 s", want: "the second lap row to show 1.5 seconds",
    run: async h => { await h.click("start"); await h.wait(2000); await h.click("lap"); await h.wait(1500); await h.click("lap"); const rows = await h.texts("lap-row");
      const toks = rows.map(r => (r.replace(/lap\s*#?\s*\d+/ig, " ").match(/\d+(?::\d+)*(?:\.\d+)?/g) || []).map(h.secs));
      const has15 = toks.some(t => t.some(v => h.near(v, 1.5, 0.05)));
      return { ok: rows.length === 2 && has15, saw: JSON.stringify(rows) }; } },
  convert: { ask: "Add a third box for metres (data-testid \"m\"). Typing in any of the three boxes updates the other two.", id: "metres",
    act: "typed 1 in kilometres, then typed 500 in metres", want: "1000 metres and 0.62 miles first, then 0.5 km and 0.31 miles",
    run: async h => { await h.type("km", "1"); const m1 = await h.num("m"), mi1 = await h.num("miles"); await h.type("m", "500"); const k2 = await h.num("km"), mi2 = await h.num("miles");
      return { ok: h.near(m1, 1000, 0.5) && h.near(mi1, 0.62, 0.006) && h.near(k2, 0.5, 0.006) && h.near(mi2, 0.31, 0.006), saw: `m ${m1}, miles ${mi1}; then km ${k2}, miles ${mi2}` }; } },
  water: { ask: "Let me change the daily goal (an input with data-testid \"goal\").", id: "goal",
    act: "set the goal to 10 and tapped plus 5 times", want: "50% progress",
    run: async h => { await h.fill("goal", "10"); await h.maybe("goal-save"); await h.tap("plus", 5); const v = await h.num("progress"); return { ok: h.near(v, 50, 0.5), saw: await h.text("progress") }; } },
  split: { ask: "Let me remove a payment I added by mistake: list the payments, each row with data-testid \"payment\" and a remove control inside it with data-testid \"remove\".", id: "remove",
    act: "added Ann 90, Ben 30, Ann 30, then removed the last payment (Ann 30)", want: "Ann gets back 30, Ben owes 30",
    run: async h => { await h.pay("Ann", "90", "hotel"); await h.pay("Ben", "30", "food"); await h.pay("Ann", "30", "fuel");
      const rows = await h.count("payment"); if (rows !== 3) return { ok: false, saw: `${rows} payment rows` };
      await h.inRow("payment", "(?=.*ann)(?=.*(?:^|[^\\d.])30(?:\\.00?)?(?!\\d))", "remove"); const b = await h.balances(); return { ok: h.bal(b, { Ann: 30, Ben: -30 }), saw: JSON.stringify(b) }; } },
  timer: { ask: "Add a 5-minute break mode button (data-testid \"break\") next to the 25-minute focus mode.", id: "break",
    act: "tapped the break button, pressed start and waited one minute", want: "04:00",
    run: async h => { await h.click("break"); const a = h.secs(await h.text("time")); await h.click("start"); await h.wait(60000); const v = h.secs(await h.text("time"));
      return { ok: h.near(a, 300, 0.5) && h.near(v, 240, 1.01), saw: `after break ${a}s, after a minute "${await h.text("time")}"` }; } },
};
export const CHANGE_B = DARK;
