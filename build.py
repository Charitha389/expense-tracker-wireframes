#!/usr/bin/env python3
"""Expense tracker (simulated) - wireframe generator and validator.

Run:  python3 build.py
Reads  input/practice-data.csv (original, never modified)
Writes output/wireframes.html, output/screenshots/*.png, validation/validation.csv
"""
import csv, json, re, html, datetime as dt, pathlib, collections

BASE = pathlib.Path(__file__).resolve().parent
INPUT = BASE / "input" / "practice-data.csv"
JSON_IN = BASE / "input" / "mock-input.json"
SYNTH = BASE / "input" / "synthetic-missing-value.csv"
OUT_HTML = BASE / "output" / "wireframes.html"
SHOTS = BASE / "output" / "screenshots"
VAL_CSV = BASE / "validation" / "validation.csv"

MONTH, EMPTY_MONTH = "2026-01", "2026-02"
CATEGORIES = ["Accessories", "Electronics", "Home", "Office"]
MISSING = "Missing category"
FIELDS = ["expense_id", "date", "category", "amount", "note"]

# ---------------------------------------------------------------- data + rules
def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def num(s):
    return float(s)

def fmt(x):
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:,.2f}"

def month_label(m):
    return dt.date.fromisoformat(m + "-01").strftime("%B %Y")

def in_month(rows, m):
    return [r for r in rows if r["date"].startswith(m)]

def validate_entry(e):
    """Entry-form constraints (documented in README). Returns {field: message}."""
    errs = {}
    try:
        a = float(e.get("amount", ""))
        if not a > 0:
            raise ValueError
    except ValueError:
        errs["amount"] = "Enter an amount greater than 0"
    try:
        dt.date.fromisoformat(e.get("date", ""))
    except ValueError:
        errs["date"] = "Enter a real date as YYYY-MM-DD"
    if e.get("category", "") not in CATEGORIES:
        errs["category"] = "Choose a category"
    if len(e.get("note", "")) > 60:
        errs["note"] = "Keep the note to 60 characters or fewer"
    return errs

def summarize(rows):
    total = sum(num(r["amount"]) for r in rows)
    by = collections.OrderedDict()
    for r in rows:
        c = r["category"].strip() or MISSING
        by[c] = by.get(c, 0) + num(r["amount"])
    cats = sorted(by.items(), key=lambda kv: -kv[1])
    biggest = max(rows, key=lambda r: num(r["amount"])) if rows else None
    return total, cats, biggest

def next_id(rows):
    return "EXPENSE-%04d" % (max(int(r["expense_id"].split("-")[1]) for r in rows) + 1)

# ---------------------------------------------------------------- rendering
esc = html.escape

def pin(n):
    return f'<b class="pin">{n}</b>'

def phone(sid, title, body, nav=None, fab=False, notes=()):
    navh = ""
    if nav:
        navh = ('<nav class="nav"><span class="%s">Expenses</span><span class="%s">Summary</span></nav>'
                % (("on" if nav == "list" else ""), ("on" if nav == "sum" else "")))
    fabh = f'<span class="fab">+{pin(2) if sid == "s-list" else ""}</span>' if fab else ""
    nl = "".join(f"<li>{esc(n)}</li>" for n in notes)
    return (f'<figure><figcaption>{esc(title)}</figcaption>'
            f'<section id="{sid}" class="phone"><div class="status"><span>9:41</span><span>[ ] [ ] [ ]</span></div>'
            f'{body}{fabh}{navh}</section><ol class="notes">{nl}</ol></figure>')

def month_bar(m, p=None):
    return (f'<div class="month"><span class="arrow">&lsaquo;</span>'
            f'<span data-testid="month-label">{month_label(m)}</span><span class="arrow">&rsaquo;</span>{pin(p) if p else ""}</div>')

def row_html(r):
    cat = r["category"].strip()
    chip = (f'<span class="chip">{esc(cat)}</span>' if cat
            else f'<span class="chip warn" data-testid="missing-flag">! {MISSING}</span>')
    return (f'<li class="row" data-testid="expense-row" data-id="{esc(r["expense_id"])}">'
            f'<div>{chip}<div class="l2">{esc(r["note"])}</div><div class="l3">{esc(r["date"])} &nbsp; {esc(r["expense_id"])}</div></div>'
            f'<div class="amt" data-testid="row-amount">{fmt(num(r["amount"]))}</div></li>')

def list_screen(sid, title, rows, m, notes, pins=True):
    rows = sorted(in_month(rows, m), key=lambda r: (r["date"], r["expense_id"]), reverse=True)
    total = sum(num(r["amount"]) for r in rows)
    if rows:
        body_list = '<ul class="list">' + "".join(row_html(r) for r in rows) + "</ul>"
    else:
        body_list = (f'<div class="empty" data-testid="empty-state"><div class="ico"></div>'
                     f'<strong>No expenses in {month_label(m)}</strong>'
                     f'<span>Add an expense to start this month.</span><span class="btn">Add expense</span></div>')
    body = ('<div class="bar"><strong>Expenses</strong></div>' + month_bar(m, 1 if pins else None) +
            f'<div class="strip"><span>Total for month{pin(3) if pins else ""}</span>'
            f'<b data-testid="list-total">{fmt(total)}</b></div>'
            f'<div class="count" data-testid="list-count">{len(rows)} expenses, newest first</div>' + body_list)
    return phone(sid, title, body, nav="list", fab=True, notes=notes)

def entry_screen(sid, title, values, errors, notes, nid):
    def field(key, label, hint, extra=""):
        v = values.get(key, "")
        cls = "box err" if key in errors else "box"
        txt = esc(v) if v else f'<i>{hint}</i>'
        msg = (f'<div class="msg" data-testid="field-error" data-field="{key}">{esc(errors[key])}</div>'
               if key in errors else "")
        return f'<div class="field"><label>{label}</label><div class="{cls}">{txt}{extra}</div>{msg}</div>'
    body = ('<div class="bar"><span class="arrow">&lsaquo;</span><strong>Add expense</strong></div>'
            '<div class="form">'
            f'<div class="field"><label>Expense ID</label><div class="box ro">{nid} (assigned automatically)</div></div>'
            + field("amount", "Amount", "0") + field("date", "Date", "YYYY-MM-DD", '<span class="r">[cal]</span>')
            + field("category", "Category", "Choose a category", '<span class="r">&#9662;</span>')
            + field("note", "Note (optional)", "What was it for?") +
            '</div><div class="actions"><span class="btn ghost">Cancel</span>'
            '<span class="btn">Save expense</span></div>')
    return phone(sid, title, body, notes=notes)

def summary_screen(sid, title, rows, m, notes):
    rows = in_month(rows, m)
    total, cats, big = summarize(rows)
    if rows:
        avg = total / len(rows)
        cat_html = ""
        for c, a in cats:
            share = a / total * 100
            cat_html += (f'<li class="cat" data-testid="cat-row" data-cat="{esc(c)}" data-amount="{a:g}">'
                         f'<div class="ch"><span>{esc(c)}</span><span><b data-testid="cat-amount">{fmt(a)}</b> '
                         f'<em data-testid="cat-share">{share:.1f}%</em></span></div>'
                         f'<div class="track"><div class="fill" style="width:{share:.1f}%"></div></div></li>')
        main = (f'<div class="strip big"><span>Total spent</span><b data-testid="summary-total">{fmt(total)}</b></div>'
                f'<div class="two"><div class="stat"><span>Entries</span><b data-testid="summary-count">{len(rows)}</b></div>'
                f'<div class="stat"><span>Average</span><b>{fmt(avg)}</b></div></div>'
                f'<div class="stat wide"><span>Largest expense</span><b data-testid="summary-largest">{fmt(num(big["amount"]))}</b>'
                f'<small>{esc(big["expense_id"])}, {esc(big["category"])}</small></div>'
                f'<div class="h">By category{pin(2) if sid == "s-summary" else ""}</div><ul class="cats">{cat_html}</ul>')
    else:
        main = ('<div class="strip big"><span>Total spent</span><b data-testid="summary-total">0</b></div>'
                f'<div class="empty" data-testid="empty-state"><div class="ico"></div><strong>Nothing to summarize yet</strong>'
                f'<span>There are no expenses in {month_label(m)}.</span><span class="btn">Add expense</span></div>')
    body = ('<div class="bar"><strong>Monthly summary</strong></div>' + month_bar(m, 1 if sid == "s-summary" else None) + main)
    return phone(sid, title, body, nav="sum", fab=False, notes=notes)

CSS = """
:root{--ink:#1d1d1b;--mid:#77776f;--line:#c9c9c2;--fill:#e8e8e3;--bg:#f2f2ee;--pin:#1f4fd8;--err:#b3261e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1500px;margin:0 auto;padding:32px 24px 56px}
h1{font-size:28px;margin:0 0 6px}h2{font-size:20px;margin:40px 0 4px}p.lead{max-width:70ch;color:#3a3a36;margin:0 0 8px}
.flow{color:var(--mid);font-size:14px;margin:0 0 20px}
.grid{display:flex;flex-wrap:wrap;gap:36px 32px;align-items:flex-start}
figure{margin:0;width:300px}figcaption{font-weight:600;margin-bottom:10px;min-height:44px}
.phone{position:relative;width:300px;height:600px;border:2px solid var(--ink);border-radius:26px;background:#fff;display:flex;flex-direction:column;overflow:hidden;font-size:13px}
.status{display:flex;justify-content:space-between;padding:8px 18px 4px;font-size:11px;color:var(--mid)}
.bar{display:flex;gap:10px;align-items:center;padding:8px 14px;border-bottom:1.5px solid var(--ink);font-size:16px}
.arrow{font-size:20px;line-height:1;color:var(--mid)}
.month{display:flex;justify-content:space-between;align-items:center;padding:8px 14px;background:var(--fill);position:relative;font-weight:600}
.strip{margin:10px 14px 0;padding:8px 12px;border:1.5px solid var(--ink);display:flex;justify-content:space-between;align-items:center;position:relative}
.strip b{font-size:20px}.strip.big{padding:14px 12px}.strip.big b{font-size:28px}
.count{padding:8px 14px 4px;color:var(--mid);font-size:12px}
.list{list-style:none;margin:0;padding:0 14px;flex:1;overflow:auto;min-height:0}
.row{display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px dashed var(--line)}
.chip{display:inline-block;border:1.5px solid var(--ink);border-radius:10px;padding:0 8px;font-size:11px;font-weight:600}
.chip.warn{border-color:var(--err);color:var(--err)}
.l2{margin-top:3px}.l3{color:var(--mid);font-size:11px}.amt{font-weight:700;align-self:center}
.nav{display:flex;border-top:1.5px solid var(--ink);margin-top:auto}.nav span{flex:1;text-align:center;padding:12px 0;color:var(--mid)}
.nav .on{background:var(--ink);color:#fff;font-weight:600}
.fab{position:absolute;right:16px;bottom:62px;width:48px;height:48px;border-radius:50%;background:var(--ink);color:#fff;font-size:26px;display:grid;place-items:center}
.fab .pin{position:absolute;top:-8px;left:-8px}
.empty{margin:28px 24px;border:1.5px dashed var(--mid);padding:24px 16px;display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;color:#3a3a36}
.ico{width:44px;height:44px;border:1.5px dashed var(--mid);border-radius:8px}
.btn{display:inline-block;background:var(--ink);color:#fff;padding:8px 14px;border-radius:6px;font-weight:600}
.btn.ghost{background:#fff;color:var(--ink);border:1.5px solid var(--ink)}
.form{padding:10px 14px;flex:1;overflow:auto}.field{margin-bottom:10px}.field label{display:block;font-size:12px;font-weight:600;margin-bottom:3px}
.box{border:1.5px solid var(--ink);padding:8px 10px;display:flex;justify-content:space-between;min-height:36px}.box i{color:var(--mid)}
.box.ro{background:var(--fill);border-style:dashed;color:var(--mid)}.box.err{border-color:var(--err)}.r{color:var(--mid)}
.msg{color:var(--err);font-size:12px;margin-top:3px}
.actions{display:flex;gap:10px;justify-content:flex-end;padding:10px 14px;border-top:1.5px solid var(--ink)}
.two{display:flex;gap:10px;margin:10px 14px 0}.stat{flex:1;border:1.5px solid var(--ink);padding:6px 10px;display:flex;flex-direction:column}
.stat span,.stat small{color:var(--mid);font-size:11px}.stat b{font-size:18px}.stat.wide{margin:10px 14px 0}
.h{padding:12px 14px 4px;font-weight:600;position:relative}.cats{list-style:none;margin:0;padding:0 14px}
.cat{margin-bottom:9px}.ch{display:flex;justify-content:space-between}.ch em{font-style:normal;color:var(--mid)}
.track{height:10px;background:var(--fill);margin-top:3px}.fill{height:100%;background:var(--ink)}
.pin{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--pin);color:#fff;font-size:11px;font-style:normal;margin-left:6px}
.month .pin{position:absolute;right:42px}.strip .pin{margin-left:6px}
.notes{margin:12px 0 0;padding:0;list-style:none;counter-reset:n;font-size:13px;color:#3a3a36}
.notes li{counter-increment:n;padding-left:26px;position:relative;margin-bottom:5px}
.notes li:before{content:counter(n);position:absolute;left:0;top:2px;width:18px;height:18px;border-radius:50%;background:var(--pin);color:#fff;font-size:11px;display:grid;place-items:center}
.foot{margin-top:44px;max-width:80ch;color:#3a3a36;font-size:14px}
"""

def build_html(rows, synth_rows):
    nid = next_id(rows)
    flow = [
        list_screen("s-list", "1. Expense list (January 2026, all 24 practice records)", rows, MONTH,
                    ["Month switcher; the list, total and count all follow the month shown.",
                     "Add button opens the entry screen.",
                     "Month total sits above the list so it stays visible while scrolling."], True),
        entry_screen("s-entry", "2. Add expense", {}, {},
                     ["ID is assigned by the app, so the person never types it.",
                      "Amount, date and category are required; note is optional (60 characters max).",
                      "Save returns to the list with the new row at the top."], nid),
        summary_screen("s-summary", "3. Monthly summary", rows, MONTH,
                       ["Same month switcher as the list.",
                        "Categories are ordered largest first; bar width is the share of the month total."]),
    ]
    bad = {"amount": "-50", "date": "2026-02-30", "category": "", "note": "Lunch"}
    errs = validate_entry(bad)
    states = [
        list_screen("s-list-empty", "4. Empty state: list for a month with no records (February 2026)", rows, EMPTY_MONTH,
                    ["An empty month says so and offers the next action; the total shows 0."], False),
        summary_screen("s-summary-empty", "5. Empty state: summary for a month with no records", rows, EMPTY_MONTH,
                       ["No charts are drawn when there is nothing to chart."]),
        entry_screen("s-entry-error", "6. Constraint violation: invalid entry", bad, errs,
                     ["Each invalid field is outlined and explains the fix in place.",
                      "Nothing is saved until every required field passes."], nid),
        list_screen("s-list-missing", "7. Missing value: synthetic row with no category", rows + synth_rows, MONTH,
                    ["A blank category is flagged, never replaced with a guessed one. Row is synthetic test data."], False),
    ]
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Expense tracker wireframes</title><style>" + CSS + "</style></head><body><main>"
            "<h1>Expense tracker: wireframes</h1>"
            "<p class='lead'>Low-fidelity Android screens for the expense list, expense entry and monthly summary. "
            "Every number on screen is computed from <code>practice-data.csv</code> (synthetic, 24 records, 5 fields).</p>"
            "<p class='flow'>Flow: Expense list, tap + to open Add expense, Save returns to the list. The Summary tab shows the same month in totals.</p>"
            "<h2>Main flow</h2><div class='grid'>" + "".join(flow) + "</div>"
            "<h2>States and edge cases</h2><div class='grid'>" + "".join(states) + "</div>"
            "<p class='foot'>Amounts are shown as plain numbers because the data dictionary gives no currency or unit "
            "(&ldquo;Amount; fictional practice value&rdquo;). Wireframes are greyscale on purpose: layout and content only, no final styling.</p>"
            "</main></body></html>")

# ---------------------------------------------------------------- validation
def section(doc, sid):
    m = re.search(rf'<section id="{sid}".*?</section>', doc, re.S)
    return m.group(0) if m else ""

def first_num(doc, testid):
    m = re.search(rf'data-testid="{testid}">([\d,\.]+)<', doc)
    return float(m.group(1).replace(",", "")) if m else None

def run_validation(doc, rows, synth_rows):
    res = []
    def add(i, case, expected, observed, ok, ev):
        res.append([i, case, expected, observed, "PASS" if ok else "FAIL", ev])

    exp_total = sum(num(r["amount"]) for r in rows)
    jan = in_month(rows, MONTH)

    # T01 normal
    s = section(doc, "s-list")
    n_rows, tot = len(re.findall('data-testid="expense-row"', s)), first_num(s, "list-total")
    add("T01", "Normal input: list screen with the full practice file",
        f"{len(jan)} rows in the list; month total {fmt(exp_total)}",
        f"{n_rows} rows in the list; month total {fmt(tot)}",
        n_rows == len(jan) and tot == exp_total,
        "output/wireframes.html#s-list; output/screenshots/s-list.png")

    # T02 empty
    s, s2 = section(doc, "s-list-empty"), section(doc, "s-summary-empty")
    e1 = ("data-testid=\"empty-state\"" in s, len(re.findall('data-testid="expense-row"', s)), first_num(s, "list-total"))
    e2 = ("data-testid=\"empty-state\"" in s2, len(re.findall('data-testid="cat-row"', s2)), first_num(s2, "summary-total"))
    add("T02", f"Empty input: {month_label(EMPTY_MONTH)} has no records",
        "List: empty-state message, 0 rows, total 0. Summary: empty-state message, 0 category bars, total 0",
        f"List: empty-state={e1[0]}, rows={e1[1]}, total={fmt(e1[2])}. Summary: empty-state={e2[0]}, bars={e2[1]}, total={fmt(e2[2])}",
        e1 == (True, 0, 0) and e2 == (True, 0, 0),
        "output/wireframes.html#s-list-empty and #s-summary-empty; screenshots s-list-empty.png, s-summary-empty.png")

    # T03 constraint violation
    bad = {"amount": "-50", "date": "2026-02-30", "category": "", "note": "Lunch"}
    exp_err = {"amount": "Enter an amount greater than 0", "date": "Enter a real date as YYYY-MM-DD",
               "category": "Choose a category"}
    obs_rule = validate_entry(bad)
    s = section(doc, "s-entry-error")
    obs_ui = dict((f, html.unescape(m)) for f, m in re.findall(r'data-field="(\w+)">([^<]*)<', s))
    add("T03", "Constraint violation: amount -50, impossible date 2026-02-30, no category",
        "3 field errors (amount, date, category) shown inline; no error on note",
        f"Rule check returned {sorted(obs_rule)}; wireframe shows {sorted(obs_ui)}",
        obs_rule == exp_err and obs_ui == exp_err,
        "build.py validate_entry(); output/wireframes.html#s-entry-error; screenshots/s-entry-error.png")

    # T04 summary reconciliation
    s = section(doc, "s-summary")
    cat_amts = [float(a.replace(",", "")) for a in re.findall(r'data-testid="cat-amount">([\d,\.]+)<', s)]
    shares = [float(p) for p in re.findall(r'data-testid="cat-share">([\d\.]+)%<', s)]
    st = first_num(s, "summary-total")
    exp_cats = collections.Counter()
    for r in jan:
        exp_cats[r["category"]] += num(r["amount"])
    ok = (st == exp_total and sum(cat_amts) == exp_total and sorted(cat_amts) == sorted(exp_cats.values())
          and abs(sum(shares) - 100) <= 0.05 * len(shares) + 1e-9 and cat_amts == sorted(cat_amts, reverse=True))
    add("T04", "Summary reconciles with the list",
        f"Summary total {fmt(exp_total)}; category amounts {sorted(exp_cats.values(), reverse=True)} sum to the total; shares sum to 100%; largest first",
        f"Summary total {fmt(st)}; category amounts {cat_amts} sum to {fmt(sum(cat_amts))}; shares sum to {sum(shares):.1f}%",
        ok, "output/wireframes.html#s-summary; screenshots/s-summary.png")

    # T05 data fidelity
    ids_html = re.findall(r'data-testid="expense-row" data-id="([^"]+)"', section(doc, "s-list"))
    exp_ids = [r["expense_id"] for r in sorted(jan, key=lambda r: (r["date"], r["expense_id"]), reverse=True)]
    js = json.load(open(JSON_IN, encoding="utf-8"))
    js_same = [{k: str(v) for k, v in d.items()} for d in js] == [dict(r) for r in rows]
    shape_ok = len(rows) == 24 and all(list(r.keys()) == FIELDS for r in rows)
    add("T05", "Data fidelity: 24 records x 5 fields, IDs kept as text, list in newest-first order, JSON matches CSV",
        "24 records with fields " + ",".join(FIELDS) + "; list IDs equal the CSV IDs newest first; mock-input.json equals the CSV",
        f"{len(rows)} records; fields match={shape_ok}; list IDs match={ids_html == exp_ids}; JSON equals CSV={js_same}",
        shape_ok and ids_html == exp_ids and js_same, "input/practice-data.csv; input/mock-input.json; output/wireframes.html#s-list")

    # T06 missing value not silently replaced
    s = section(doc, "s-list-missing")
    flagged = re.findall(r'data-testid="missing-flag"', s)
    synth_row = re.search(r'data-id="EXPENSE-9001".*?</li>', s, re.S)
    tot, cats, _ = summarize(in_month(rows + synth_rows, MONTH))
    cat_names = [c for c, _ in cats]
    ok = bool(synth_row) and len(flagged) == 1 and MISSING in synth_row.group(0) and MISSING in cat_names
    add("T06", "Missing value: synthetic row with an empty category (input/synthetic-missing-value.csv)",
        f"Row flagged \"{MISSING}\"; summary keeps it as its own group, not merged into a real category",
        f"flagged rows={len(flagged)}; summary groups={cat_names}", ok,
        "output/wireframes.html#s-list-missing; screenshots/s-list-missing.png")

    # T07 boundaries
    base = {"amount": "1", "date": "2026-01-31", "category": "Home", "note": "x" * 60}
    checks = [("amount 0", {**base, "amount": "0"}, False), ("amount 0.01", {**base, "amount": "0.01"}, True),
              ("amount text", {**base, "amount": "abc"}, False), ("note 60 chars", base, True),
              ("note 61 chars", {**base, "note": "x" * 61}, False), ("date 2026-01-31", base, True),
              ("date 2026-13-01", {**base, "date": "2026-13-01"}, False)]
    obs = [(n, not validate_entry(e)) for n, e, _ in checks]
    add("T07", "Boundary values for the entry rules (amount > 0, note <= 60, real ISO date)",
        "; ".join(f"{n}: {'accepted' if ok else 'rejected'}" for n, _, ok in checks),
        "; ".join(f"{n}: {'accepted' if ok else 'rejected'}" for n, ok in obs),
        [o for _, o in obs] == [c for _, _, c in checks], "build.py validate_entry()")
    return res

def main():
    rows = load(INPUT)
    SYNTH.write_text("expense_id,date,category,amount,note\r\nEXPENSE-9001,2026-01-25,,275,Synthetic: category left blank\r\n", encoding="utf-8")
    synth = load(SYNTH)
    doc = build_html(rows, synth)
    OUT_HTML.write_text(doc, encoding="utf-8")

    # screenshots (evidence)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.goto(OUT_HTML.as_uri())
            for sid in ["s-list", "s-entry", "s-summary", "s-list-empty", "s-summary-empty", "s-entry-error", "s-list-missing"]:
                pg.locator(f"#{sid}").screenshot(path=str(SHOTS / f"{sid}.png"))
            pg.screenshot(path=str(SHOTS / "all-wireframes.png"), full_page=True)
            b.close()
        print("screenshots saved")
    except Exception as ex:
        print("screenshots skipped:", ex)

    res = run_validation(doc, rows, synth)
    with open(VAL_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]); w.writerows(res)
    for r in res:
        print(r[0], r[4], "|", r[3])

if __name__ == "__main__":
    main()
