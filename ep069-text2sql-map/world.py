"""EP069 world: a fake 'legacy' warehouse (SQLite) for Brightline Tools, a B2B tools distributor.
~240 tables in 12 schemas (table-name prefixes), opaque names, meaning only in comments,
deprecated copies / backups / staging tables / a stale aggregate. 12 questions with reference SQL.
build() writes warehouse.db + catalog.json (deterministic, seed 69)."""
import json, math, os, random, re, sqlite3
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "warehouse.db")
CAT = os.path.join(HERE, "catalog.json")

SCHEMAS = {
    "crm": "Customer master data, accounts, contacts, account ownership",
    "ops": "Orders, order lines, fulfilment, shipping",
    "inv": "Products (SKUs), categories, brands, stock levels, warehouses",
    "fin": "Invoices, payments, credit notes, ledger extracts",
    "hr": "Employees, departments, payroll extracts, benefits",
    "sup": "Customer support tickets, SLAs, satisfaction surveys",
    "mkt": "Campaigns, leads, web analytics, email sends",
    "ref": "Reference data: regions, currencies, FX rates, calendars, code lists",
    "log": "Logistics partners, carriers, routes, freight costs",
    "bi": "Pre-built reporting aggregates (refreshed by legacy batch jobs)",
    "stg": "Raw staging copies loaded by ETL before cleaning (may contain duplicates)",
    "arc": "Archived snapshots and backups of retired tables",
}

# ---------------------------------------------------------------- core tables (real data)
# (name, table comment, [(col, type, comment)], fks [(col, ref_table, ref_col)])
CORE = [
    ("crm_cst_mstr", "Customer master. One row per customer account (current, authoritative).",
     [("cst_id", "INTEGER", "Customer id (primary key)"), ("cst_nm", "TEXT", "Customer legal name"),
      ("rgn_cd", "TEXT", "Sales region code, see ref_rgn"), ("seg_cd", "TEXT", "Segment: E = enterprise, S = small business, P = partner/reseller"),
      ("sts_cd", "TEXT", "Account status: A = active, X = churned (cancelled), T = trial"), ("crt_dt", "TEXT", "Account created date (YYYY-MM-DD)"),
      ("am_emp_id", "INTEGER", "Account manager, employee id in hr_emp_mstr")],
     [("rgn_cd", "ref_rgn", "rgn_cd"), ("am_emp_id", "hr_emp_mstr", "emp_id")]),
    ("ref_rgn", "Sales regions.",
     [("rgn_cd", "TEXT", "Region code (primary key)"), ("rgn_nm", "TEXT", "Region display name"),
      ("ctry_iso", "TEXT", "ISO country code"), ("zn", "TEXT", "Sales zone: EMEA, AMER or APAC")], []),
    ("ops_ord_hdr_v3", "Order header, current version (all orders since 2024-01-01). Use this table for orders.",
     [("ord_id", "INTEGER", "Order id (primary key)"), ("cst_id", "INTEGER", "Customer id, see crm_cst_mstr"),
      ("ord_dt", "TEXT", "Order date (YYYY-MM-DD)"), ("chn_cd", "TEXT", "Sales channel: W = web shop, R = sales rep, D = distributor EDI"),
      ("sts_cd", "TEXT", "Order status: C = completed, R = returned, P = pending, N = cancelled"),
      ("cur_cd", "TEXT", "Order currency (ISO), prices on lines are in this currency")],
     [("cst_id", "crm_cst_mstr", "cst_id")]),
    ("ops_ord_hdr_v2", "DEPRECATED order header v2. Frozen on 2025-06-30, not updated since. Use ops_ord_hdr_v3.",
     [("ord_id", "INTEGER", "Order id"), ("cst_id", "INTEGER", "Customer id"), ("ord_dt", "TEXT", "Order date"),
      ("chn_cd", "TEXT", "Sales channel code"), ("sts_cd", "TEXT", "Order status code"), ("cur_cd", "TEXT", "Currency")],
     [("cst_id", "crm_cst_mstr", "cst_id")]),
    ("ops_ord_ln", "Order lines. One row per SKU on an order.",
     [("ord_id", "INTEGER", "Order id, see ops_ord_hdr_v3"), ("ln_no", "INTEGER", "Line number"),
      ("sku_id", "INTEGER", "Product SKU id, see inv_sku_mstr"), ("qty", "INTEGER", "Units ordered"),
      ("unit_prc_c", "INTEGER", "Unit list price in CENTS of the order currency"),
      ("disc_pct", "REAL", "Line discount in percent (0-100). Net line amount = qty * unit_prc_c * (1 - disc_pct/100)")],
     [("ord_id", "ops_ord_hdr_v3", "ord_id"), ("sku_id", "inv_sku_mstr", "sku_id")]),
    ("inv_sku_mstr", "Product master (SKUs).",
     [("sku_id", "INTEGER", "SKU id (primary key)"), ("sku_desc", "TEXT", "Product description"),
      ("cat_cd", "TEXT", "Product category code, see inv_cat_ref"), ("brd_id", "INTEGER", "Brand id, see inv_brd_ref"),
      ("std_cost_c", "INTEGER", "Standard unit cost in US dollar CENTS")],
     [("cat_cd", "inv_cat_ref", "cat_cd"), ("brd_id", "inv_brd_ref", "brd_id")]),
    ("inv_cat_ref", "Product categories.", [("cat_cd", "TEXT", "Category code"), ("cat_nm", "TEXT", "Category name")], []),
    ("inv_brd_ref", "Product brands.", [("brd_id", "INTEGER", "Brand id"), ("brd_nm", "TEXT", "Brand name")], []),
    ("ref_fx_dly", "Daily FX rates. usd_rt = US dollars per 1 unit of cur_cd on fx_dt (USD rows have usd_rt = 1).",
     [("cur_cd", "TEXT", "Currency ISO code"), ("fx_dt", "TEXT", "Rate date (YYYY-MM-DD), one row per calendar day"),
      ("usd_rt", "REAL", "US dollars per 1 unit of the currency")], []),
    ("fin_inv_hdr", "Customer invoices (one per order).",
     [("inv_id", "INTEGER", "Invoice id (primary key)"), ("ord_id", "INTEGER", "Order id, see ops_ord_hdr_v3"),
      ("inv_dt", "TEXT", "Invoice date"), ("due_dt", "TEXT", "Payment due date"),
      ("amt_c", "INTEGER", "Invoice total in CENTS of cur_cd"), ("cur_cd", "TEXT", "Invoice currency"),
      ("sts_cd", "TEXT", "Invoice status: O = open (unpaid), P = paid, V = void")],
     [("ord_id", "ops_ord_hdr_v3", "ord_id")]),
    ("fin_pmt_txn", "Payments received against invoices.",
     [("pmt_id", "INTEGER", "Payment id"), ("inv_id", "INTEGER", "Invoice id, see fin_inv_hdr"),
      ("pmt_dt", "TEXT", "Date the money arrived"), ("amt_c", "INTEGER", "Amount in CENTS of cur_cd"),
      ("cur_cd", "TEXT", "Payment currency"), ("mth_cd", "TEXT", "Method: CC = card, BT = bank transfer, DD = direct debit")],
     [("inv_id", "fin_inv_hdr", "inv_id")]),
    ("hr_emp_mstr", "Employee master.",
     [("emp_id", "INTEGER", "Employee id"), ("emp_nm", "TEXT", "Full name"), ("dpt_cd", "TEXT", "Department code, see hr_dpt_ref"),
      ("mgr_emp_id", "INTEGER", "Manager's employee id"), ("hire_dt", "TEXT", "Hire date"),
      ("term_dt", "TEXT", "Termination date, NULL while still employed")],
     [("dpt_cd", "hr_dpt_ref", "dpt_cd"), ("mgr_emp_id", "hr_emp_mstr", "emp_id")]),
    ("hr_dpt_ref", "Departments.", [("dpt_cd", "TEXT", "Department code"), ("dpt_nm", "TEXT", "Department name")], []),
    ("sup_tkt", "Support tickets.",
     [("tkt_id", "INTEGER", "Ticket id"), ("cst_id", "INTEGER", "Customer id, see crm_cst_mstr"),
      ("opn_ts", "TEXT", "Opened timestamp (YYYY-MM-DD HH:MM)"), ("cls_ts", "TEXT", "Closed timestamp, NULL if still open"),
      ("pri_cd", "INTEGER", "Priority 1 (urgent) to 4 (low)"), ("csat", "INTEGER", "Satisfaction score 1-5 from the closing survey, NULL if no answer")],
     [("cst_id", "crm_cst_mstr", "cst_id")]),
    # traps
    ("bi_cst_rev_mth", "Monthly revenue per customer (legacy batch). Last refreshed 2025-09-30.",
     [("cst_id", "INTEGER", "Customer id"), ("mth", "TEXT", "Month (YYYY-MM)"), ("rev_usd", "REAL", "Revenue in USD")],
     [("cst_id", "crm_cst_mstr", "cst_id")]),
    ("stg_ops_ord_hdr", "Raw staging load of order headers from the web shop and EDI feeds. Contains duplicate rows.",
     [("ord_id", "INTEGER", "Order id"), ("cst_id", "INTEGER", "Customer id"), ("ord_dt", "TEXT", "Order date"),
      ("chn_cd", "TEXT", "Channel"), ("sts_cd", "TEXT", "Status"), ("cur_cd", "TEXT", "Currency"), ("ld_ts", "TEXT", "Load timestamp")], []),
    ("arc_crm_cst_2024", "Backup snapshot of the customer master taken 2024-12-31.",
     [("cst_id", "INTEGER", "Customer id"), ("cst_nm", "TEXT", "Customer name"), ("rgn_cd", "TEXT", "Region code"),
      ("seg_cd", "TEXT", "Segment code"), ("sts_cd", "TEXT", "Status code"), ("crt_dt", "TEXT", "Created"), ("am_emp_id", "INTEGER", "Account manager")], []),
    ("crm_cst_mstr_bkp", "Copy of the customer master made before the 2025 migration.",
     [("cst_id", "INTEGER", "Customer id"), ("cst_nm", "TEXT", "Customer name"), ("rgn_cd", "TEXT", "Region"),
      ("seg_cd", "TEXT", "Segment"), ("sts_cd", "TEXT", "Status"), ("crt_dt", "TEXT", "Created"), ("am_emp_id", "INTEGER", "Account manager")], []),
    ("arc_fin_inv_hdr_2024", "Archived invoices up to 2024-12-31.",
     [("inv_id", "INTEGER", "Invoice id"), ("ord_id", "INTEGER", "Order id"), ("inv_dt", "TEXT", "Invoice date"), ("due_dt", "TEXT", "Due date"),
      ("amt_c", "INTEGER", "Amount in cents"), ("cur_cd", "TEXT", "Currency"), ("sts_cd", "TEXT", "Status")], []),
]
DEPRECATED = {"ops_ord_hdr_v2", "bi_cst_rev_mth", "stg_ops_ord_hdr", "arc_crm_cst_2024", "crm_cst_mstr_bkp", "arc_fin_inv_hdr_2024"}

# ---------------------------------------------------------------- filler vocabulary
FILL = {
    "crm": ["ctc", "ctc_role", "acct_hier", "acct_note", "opp", "opp_stg", "opp_ln", "qte_hdr", "qte_ln", "terr", "terr_asgn", "cst_addr", "cst_attr",
            "cst_merge_log", "cst_flag", "cst_tier_hist", "cst_nps", "ptnr_prog", "ptnr_tier", "cst_doc"],
    "ops": ["shp_hdr", "shp_ln", "pick_lst", "pack_lst", "rtn_hdr", "rtn_ln", "rtn_rsn_ref", "bo_lst", "ord_hold", "ord_note", "ord_chg_log", "edi_msg",
            "edi_err", "web_cart", "web_cart_ln", "drop_shp", "ord_prm", "prm_ref", "ord_sla", "chn_ref"],
    "inv": ["stk_lvl", "stk_mvmt", "whs_ref", "bin_loc", "cyc_cnt", "sku_attr", "sku_img", "sku_bom", "sku_sup", "sup_ref", "po_hdr", "po_ln", "grn_hdr",
            "grn_ln", "sku_prc_hist", "sku_lifecyc", "kit_def", "lot_trk", "srl_trk", "uom_ref"],
    "fin": ["cr_note", "cr_note_ln", "gl_ext", "gl_acct_ref", "cc_ref", "bud_ln", "tax_ref", "tax_ln", "dun_lvl", "dun_log", "wr_off", "pmt_plan", "bank_stmt",
            "bank_ref", "ap_inv", "ap_pmt", "exp_clm", "fx_reval", "rev_sched", "intco_txn"],
    "hr": ["pay_ext", "pay_cmp", "bnf_enrl", "bnf_plan", "lv_req", "lv_bal", "perf_rev", "goal", "trng_rec", "trng_ref", "pos_ref", "job_hist", "comp_hist",
           "loc_ref", "emp_ctc", "rcrt_req", "cand", "intv", "offr", "onbd_tsk"],
    "sup": ["tkt_cmt", "tkt_evt", "tkt_tag", "tag_ref", "sla_ref", "sla_brch", "kb_art", "kb_view", "agt_shift", "agt_ref", "csat_srv", "csat_ans", "esc_log",
            "macro_ref", "chat_sess", "chat_msg", "call_log", "q_ref", "tkt_link", "bug_ref"],
    "mkt": ["cmp", "cmp_mbr", "cmp_rsp", "lead", "lead_scr", "lead_src_ref", "web_sess", "web_pv", "web_evt", "eml_send", "eml_evt", "eml_tpl", "seg_def",
            "seg_mbr", "utm_ref", "evt_reg", "evt_ref", "ad_spnd", "ad_grp", "ab_tst"],
    "ref": ["cur", "ctry", "cal_day", "cal_fisc", "uom", "lang", "tz", "hol", "sts_code_lst", "pmt_term", "incoterm", "addr_typ", "ind_code", "unit_conv",
            "fx_mth", "src_sys", "err_code", "flag_def", "num_rng", "chg_rsn"],
    "log": ["car_ref", "car_svc", "rte", "rte_stop", "frt_rt", "frt_inv", "frt_inv_ln", "trk_evt", "dlv_exc", "pod_doc", "zn_ref", "lane", "fuel_srch",
            "cust_brkr", "dock_appt", "trlr", "drv_ref", "cnt_ref", "ship_pt", "lgs_kpi"],
    "bi": ["ord_dly_agg", "sku_mth_agg", "rgn_qtr_agg", "chn_mth_agg", "tkt_wk_agg", "emp_hc_mth", "pmt_dly_agg", "cmp_roi_agg", "stk_wk_agg", "ar_aging_snap",
           "cst_churn_scr", "kpi_board", "sku_abc", "rgn_tgt", "fx_avg_mth", "dso_mth"],
    "stg": ["crm_cst", "ops_ord_ln", "fin_inv", "fin_pmt", "inv_sku", "hr_emp", "sup_tkt", "mkt_lead", "web_evt_raw", "edi_raw"],
    "arc": ["ops_ord_2023", "ops_ord_ln_2023", "fin_pmt_2024", "sup_tkt_2023", "hr_emp_2023", "mkt_cmp_2023", "inv_sku_2023", "log_frt_2023"],
}
WORDS = {"ctc": "contact", "opp": "opportunity", "qte": "quote", "terr": "territory", "acct": "account", "hier": "hierarchy", "cst": "customer", "addr": "address",
         "attr": "attribute", "ptnr": "partner", "prog": "programme", "shp": "shipment", "ln": "line", "hdr": "header", "rtn": "return", "rsn": "reason", "bo": "back order",
         "edi": "EDI", "msg": "message", "prm": "promotion", "chn": "channel", "stk": "stock", "lvl": "level", "mvmt": "movement", "whs": "warehouse", "bin": "bin",
         "loc": "location", "cyc": "cycle", "cnt": "count", "img": "image", "bom": "bill of materials", "sup": "supplier", "po": "purchase order", "grn": "goods received",
         "prc": "price", "hist": "history", "lifecyc": "lifecycle", "kit": "kit", "lot": "lot", "trk": "tracking", "srl": "serial", "uom": "unit of measure",
         "cr": "credit", "gl": "general ledger", "ext": "extract", "cc": "cost centre", "bud": "budget", "tax": "tax", "dun": "dunning", "wr": "write", "off": "off",
         "pmt": "payment", "plan": "plan", "bank": "bank", "stmt": "statement", "ap": "accounts payable", "inv": "invoice", "exp": "expense", "clm": "claim",
         "fx": "FX", "reval": "revaluation", "rev": "revenue", "sched": "schedule", "intco": "intercompany", "txn": "transaction", "pay": "payroll", "cmp": "campaign",
         "bnf": "benefit", "enrl": "enrolment", "lv": "leave", "req": "request", "bal": "balance", "perf": "performance", "goal": "goal", "trng": "training",
         "rec": "record", "pos": "position", "job": "job", "comp": "compensation", "emp": "employee", "rcrt": "recruiting", "cand": "candidate", "intv": "interview",
         "offr": "offer", "onbd": "onboarding", "tsk": "task", "tkt": "ticket", "cmt": "comment", "evt": "event", "tag": "tag", "sla": "SLA", "brch": "breach",
         "kb": "knowledge base", "art": "article", "view": "view", "agt": "agent", "shift": "shift", "csat": "satisfaction", "srv": "survey", "ans": "answer",
         "esc": "escalation", "log": "log", "macro": "macro", "chat": "chat", "sess": "session", "call": "call", "q": "queue", "link": "link", "bug": "bug",
         "mbr": "member", "rsp": "response", "lead": "lead", "scr": "score", "src": "source", "web": "web", "pv": "page view", "eml": "email", "send": "send",
         "tpl": "template", "seg": "segment", "def": "definition", "utm": "UTM", "reg": "registration", "ad": "ad", "spnd": "spend", "grp": "group", "ab": "A/B",
         "tst": "test", "cur": "currency", "ctry": "country", "cal": "calendar", "day": "day", "fisc": "fiscal", "lang": "language", "tz": "time zone",
         "hol": "holiday", "sts": "status", "code": "code", "lst": "list", "term": "term", "incoterm": "incoterm", "typ": "type", "ind": "industry",
         "unit": "unit", "conv": "conversion", "mth": "monthly", "sys": "system", "err": "error", "flag": "flag", "num": "number", "rng": "range", "chg": "change",
         "car": "carrier", "svc": "service", "rte": "route", "stop": "stop", "frt": "freight", "rt": "rate", "dlv": "delivery", "exc": "exception", "pod": "proof of delivery",
         "doc": "document", "zn": "zone", "lane": "lane", "fuel": "fuel", "srch": "surcharge", "brkr": "broker", "dock": "dock", "appt": "appointment", "trlr": "trailer",
         "drv": "driver", "ship": "shipping", "pt": "point", "lgs": "logistics", "kpi": "KPI", "ord": "order", "dly": "daily", "agg": "aggregate", "sku": "SKU",
         "rgn": "region", "qtr": "quarterly", "wk": "weekly", "hc": "headcount", "roi": "ROI", "ar": "receivables", "aging": "aging", "snap": "snapshot",
         "churn": "churn", "board": "board", "abc": "ABC class", "tgt": "target", "avg": "average", "dso": "days sales outstanding", "raw": "raw", "crm": "CRM",
         "ops": "orders", "fin": "finance", "hr": "HR", "mkt": "marketing", "note": "note", "merge": "merge", "tier": "tier", "nps": "NPS", "role": "role",
         "asgn": "assignment", "stg": "stage", "pick": "pick", "pack": "pack", "hold": "hold", "cart": "cart", "drop": "drop", "err_code": "error code",
         "ref": "reference", "2023": "2023", "2024": "2024"}
COLPOOL = [("id", "INTEGER", "Row id"), ("ext_ref", "TEXT", "External reference from the source system"), ("crt_ts", "TEXT", "Created timestamp"),
           ("upd_ts", "TEXT", "Last updated timestamp"), ("src_sys_cd", "TEXT", "Source system code"), ("sts_cd", "TEXT", "Status code (see ref_sts_code_lst)"),
           ("amt_c", "INTEGER", "Amount in cents"), ("cur_cd", "TEXT", "Currency code"), ("qty", "INTEGER", "Quantity"), ("cmt_txt", "TEXT", "Free-text comment"),
           ("usr_id", "INTEGER", "User who made the change"), ("eff_dt", "TEXT", "Effective from date"), ("exp_dt", "TEXT", "Effective to date"),
           ("seq_no", "INTEGER", "Sequence number"), ("cd", "TEXT", "Code"), ("dsc", "TEXT", "Description"), ("flg_1", "INTEGER", "Flag 1 (legacy)"),
           ("flg_2", "INTEGER", "Flag 2 (legacy)"), ("val_num", "REAL", "Numeric value"), ("val_txt", "TEXT", "Text value"), ("pct", "REAL", "Percentage"),
           ("rnk", "INTEGER", "Rank"), ("wgt_kg", "REAL", "Weight in kg"), ("dur_min", "INTEGER", "Duration in minutes"), ("url", "TEXT", "Link"),
           ("lang_cd", "TEXT", "Language code"), ("ctry_iso", "TEXT", "Country ISO code"), ("bat_id", "INTEGER", "ETL batch id"), ("hash_key", "TEXT", "Row hash"),
           ("del_flg", "INTEGER", "Soft-delete flag (1 = deleted)")]
FK_LIKE = {"crm": ("cst_id", "crm_cst_mstr"), "ops": ("ord_id", "ops_ord_hdr_v3"), "inv": ("sku_id", "inv_sku_mstr"), "fin": ("inv_id", "fin_inv_hdr"),
           "hr": ("emp_id", "hr_emp_mstr"), "sup": ("tkt_id", "sup_tkt"), "log": ("ord_id", "ops_ord_hdr_v3"), "mkt": ("cst_id", "crm_cst_mstr")}


def describe(token_name):
    parts = [p for p in token_name.split("_") if p]
    return " ".join(WORDS.get(p, p) for p in parts)


def filler_tables(rng):
    out = []
    for sch, names in FILL.items():
        for n in names:
            name = f"{sch}_{n}"
            what = describe(n)
            if sch == "stg":
                comment = f"Raw staging copy of {describe(n)} as loaded by the nightly ETL. Uncleaned, may contain duplicates."
            elif sch == "arc":
                comment = f"Archived {describe(n)} records (retired table, read-only)."
            elif sch == "bi":
                comment = f"Reporting aggregate: {what}. Built by a legacy batch job."
            else:
                comment = f"{SCHEMAS[sch].split(',')[0]}: {what}."
            ncol = rng.randint(9, 26)
            cols = [(f"{n.split('_')[0]}_id", "INTEGER", f"{what.capitalize()} id (primary key)")]
            fks = []
            if sch in FK_LIKE and rng.random() < 0.6:
                c, t = FK_LIKE[sch]
                if c not in [x[0] for x in cols]:
                    cols.append((c, "INTEGER", f"{describe(c.replace('_id', ''))} id, see {t}".capitalize()))
                else:
                    cols[0] = (c, "INTEGER", f"{describe(c.replace('_id', ''))} id, see {t}".capitalize())
                fks.append((c, t, c))
            pool = rng.sample(COLPOOL, k=min(len(COLPOOL), ncol - len(cols)))
            for c, ty, cm in pool:
                if c not in [x[0] for x in cols]:
                    cols.append((c, ty, cm))
            out.append((name, comment, cols, fks))
    return out


# ---------------------------------------------------------------- data generation
FIRST = ["Ava", "Ben", "Chloe", "Dev", "Elena", "Femi", "Grace", "Hugo", "Isla", "Jonas", "Kira", "Liam", "Maya", "Nikhil", "Olga", "Pablo", "Quinn",
         "Rosa", "Sami", "Tara", "Uma", "Viktor", "Wen", "Yusuf", "Zara"]
LAST = ["Abbott", "Brandt", "Costa", "Dimitrov", "Eze", "Fischer", "Garcia", "Hughes", "Iyer", "Jensen", "Kowalski", "Larsen", "Moreau", "Novak", "Okafor",
        "Patel", "Quist", "Rossi", "Silva", "Tanaka", "Ueda", "Varga", "Walsh", "Young", "Zhou"]
CO1 = ["Apex", "Birch", "Copper", "Delta", "Ember", "Falcon", "Granite", "Harbor", "Iron", "Juniper", "Keystone", "Lumen", "Meridian", "Northgate", "Oakridge",
       "Pioneer", "Quarry", "Redwood", "Summit", "Timber", "Union", "Vantage", "Westfield", "Yardley", "Zenith"]
CO2 = ["Builders", "Construction", "Fabrication", "Facilities", "Joinery", "Maintenance", "Contractors", "Engineering", "Plumbing", "Electrical"]
CO3 = ["Ltd", "GmbH", "Inc", "LLC", "SA", "BV", "Pty", "AB"]
REGIONS = [("UK", "United Kingdom", "GB", "EMEA", "GBP"), ("DE", "Germany", "DE", "EMEA", "EUR"), ("FR", "France", "FR", "EMEA", "EUR"),
           ("NL", "Benelux", "NL", "EMEA", "EUR"), ("NO", "Nordics", "SE", "EMEA", "EUR"), ("USE", "US East", "US", "AMER", "USD"),
           ("USW", "US West", "US", "AMER", "USD"), ("CA", "Canada", "CA", "AMER", "CAD"), ("BR", "Brazil", "BR", "AMER", "USD"),
           ("AU", "Australia", "AU", "APAC", "AUD"), ("JP", "Japan", "JP", "APAC", "JPY"), ("IN", "India", "IN", "APAC", "USD")]
CATS = [("HT", "Hand Tools"), ("PT", "Power Tools"), ("FX", "Fasteners"), ("SF", "Safety Gear"), ("MS", "Measuring"), ("AB", "Abrasives"),
        ("ST", "Storage"), ("EL", "Electrical Supplies")]
BRANDS = [(1, "Forgeline"), (2, "Torqwell"), (3, "Ridgeback"), (4, "Brightline Pro"), (5, "Kestrel"), (6, "Northvolt Tools"), (7, "Cobalt & Co")]
DEPTS = [("SLS", "Sales"), ("SUP", "Customer Support"), ("FIN", "Finance"), ("OPS", "Operations"), ("ENG", "Engineering"), ("HRS", "People"), ("MKT", "Marketing")]
NOUNS = {"HT": ["Claw Hammer", "Combination Spanner Set", "Screwdriver Set", "Hacksaw", "Chisel Set", "Pliers"],
         "PT": ["Cordless Drill 18V", "Angle Grinder", "Circular Saw", "Impact Driver", "Jigsaw", "Rotary Hammer"],
         "FX": ["Wood Screws 500pk", "Wall Plugs 200pk", "Hex Bolts M8", "Rivets 1000pk", "Anchor Bolts"],
         "SF": ["Safety Glasses", "Hard Hat", "Cut-Resistant Gloves", "Ear Defenders", "Hi-Vis Vest"],
         "MS": ["Laser Level", "Tape Measure 8m", "Digital Caliper", "Spirit Level 120cm", "Moisture Meter"],
         "AB": ["Sanding Discs 50pk", "Flap Wheel", "Cutting Disc 115mm", "Wire Brush"],
         "ST": ["Tool Chest", "Parts Organiser", "Rolling Tool Bag", "Wall Rack"],
         "EL": ["Cable Ties 1000pk", "Extension Reel 25m", "Junction Box", "Crimp Kit"]}
FXBASE = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "CAD": 0.73, "AUD": 0.66, "JPY": 0.0068}


def days(start, end):
    import datetime as dt
    d = dt.date.fromisoformat(start)
    e = dt.date.fromisoformat(end)
    while d <= e:
        yield d
        d += dt.timedelta(days=1)


def gen_data(rng):
    import datetime as dt
    D = defaultdict(list)
    D["ref_rgn"] = [(r[0], r[1], r[2], r[3]) for r in REGIONS]
    rcur = {r[0]: r[4] for r in REGIONS}
    D["inv_cat_ref"] = CATS
    D["inv_brd_ref"] = BRANDS
    D["hr_dpt_ref"] = DEPTS
    # employees
    emps = []
    eid = 100
    for dcd, _ in DEPTS:
        n = {"SLS": 22, "SUP": 14}.get(dcd, 7)
        for i in range(n):
            eid += 1
            nm = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            while nm in [e[1] for e in emps]:
                nm = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            hire = dt.date(2019, 1, 1) + dt.timedelta(days=rng.randint(0, 2500))
            term = None
            if rng.random() < 0.22:
                term = (hire + dt.timedelta(days=rng.randint(60, 900)))
                term = term.isoformat() if term < dt.date(2026, 12, 1) else None
            emps.append([eid, nm, dcd, None, hire.isoformat(), term])
    for e in emps:
        same = [x[0] for x in emps if x[2] == e[2] and x[0] < e[0]]
        e[3] = same[0] if same else None
    D["hr_emp_mstr"] = [tuple(e) for e in emps]
    reps = [e[0] for e in emps if e[2] == "SLS"]
    # customers
    custs = []
    names = set()
    for cid in range(1001, 1001 + 420):
        while True:
            nm = f"{rng.choice(CO1)} {rng.choice(CO2)} {rng.choice(CO3)}"
            if nm not in names:
                names.add(nm); break
        rg = rng.choices([r[0] for r in REGIONS], weights=[14, 10, 7, 5, 4, 12, 10, 5, 3, 5, 3, 4])[0]
        seg = rng.choices("ESP", weights=[2, 6, 1])[0]
        sts = rng.choices("AXT", weights=[7, 2.2, 0.8])[0]
        crt = (dt.date(2021, 1, 1) + dt.timedelta(days=rng.randint(0, 1900))).isoformat()
        custs.append((cid, nm, rg, seg, sts, crt, rng.choices(reps, weights=[1 + (i % 5) for i in range(len(reps))])[0]))
    D["crm_cst_mstr"] = custs
    # trap copies of customers: stale statuses
    bkp = []
    for c in custs:
        c2 = list(c)
        if rng.random() < 0.25:
            c2[4] = rng.choice("AXT")
        bkp.append(tuple(c2))
    D["crm_cst_mstr_bkp"] = bkp
    D["arc_crm_cst_2024"] = [b for b in bkp if b[5] <= "2024-12-31"]
    # SKUs
    skus = []
    sid = 5000
    for cat, nouns in NOUNS.items():
        for noun in nouns:
            for b in rng.sample(BRANDS, k=rng.randint(1, 3)):
                sid += 1
                base = {"HT": 1800, "PT": 9500, "FX": 900, "SF": 1200, "MS": 3500, "AB": 1100, "ST": 6000, "EL": 1500}[cat]
                cost = int(base * rng.uniform(0.6, 1.6))
                skus.append((sid, f"{b[1]} {noun}", cat, b[0], cost))
    D["inv_sku_mstr"] = skus
    skumap = {s[0]: s for s in skus}
    # FX
    fx = []
    for cur, base in FXBASE.items():
        v = base
        for d in days("2024-01-01", "2026-12-16"):
            if cur != "USD":
                v *= math.exp(rng.gauss(0, 0.004))
                v = base + (v - base) * 0.995
            fx.append((cur, d.isoformat(), round(v, 6) if cur != "USD" else 1.0))
    D["ref_fx_dly"] = fx
    fxd = {(c, d): r for c, d, r in fx}
    # orders
    hdr, lines, invs, pmts = [], [], [], []
    oid, iid, pid = 70000, 90000, 300000
    for c in custs:
        cid, _, rg, seg, sts, crt, _ = c
        n = {"E": rng.randint(8, 30), "S": rng.randint(1, 12), "P": rng.randint(5, 22)}[seg]
        start = max(dt.date(2024, 1, 1), dt.date.fromisoformat(crt))
        end = dt.date(2026, 11, 30)
        if sts == "X":
            end = min(end, dt.date(2024, 6, 1) + dt.timedelta(days=rng.randint(0, 800)))
        if start >= end:
            continue
        for _ in range(n):
            od = start + dt.timedelta(days=rng.randint(0, (end - start).days))
            oid += 1
            ost = rng.choices("CRPN", weights=[86, 5, 4, 5])[0]
            if od < dt.date(2026, 11, 1) and ost == "P":
                ost = "C"
            cur = rcur[rg]
            chn = rng.choices("WRD", weights=[5, 4, 2 if seg == "P" else 0.3])[0]
            hdr.append((oid, cid, od.isoformat(), chn, ost, cur))
            total = 0.0
            for ln in range(1, rng.randint(1, 6) + 1):
                s = rng.choice(skus)
                qty = rng.randint(1, 40 if s[2] == "FX" else 12)
                usd_list = s[4] * rng.uniform(1.35, 1.9)
                prc = int(round(usd_list / fxd[(cur, od.isoformat())]))
                disc = rng.choice([0, 0, 0, 5, 10, 12.5, 15]) if seg != "S" else rng.choice([0, 0, 0, 0, 5])
                lines.append((oid, ln, s[0], qty, prc, disc))
                total += qty * prc * (1 - disc / 100)
            if ost in "CR":
                iid += 1
                idt = od + dt.timedelta(days=rng.randint(0, 3))
                due = idt + dt.timedelta(days=rng.choice([14, 30, 30, 45, 60]))
                paid = rng.random() < (0.93 if due < dt.date(2026, 11, 1) else 0.55)
                if ost == "R":
                    ist = "V"
                else:
                    ist = "P" if paid else "O"
                invs.append((iid, oid, idt.isoformat(), due.isoformat(), int(round(total)), cur, ist))
                if ist == "P":
                    pid += 1
                    pd = idt + dt.timedelta(days=max(1, int(rng.gauss((due - idt).days * 0.9, 9))))
                    if pd > dt.date(2026, 11, 30):
                        pd = dt.date(2026, 11, 30)
                    mth = rng.choices(["CC", "BT", "DD"], weights=[3, 5, 2])[0]
                    pmts.append((pid, iid, pd.isoformat(), int(round(total)), cur, mth))
    D["ops_ord_hdr_v3"] = hdr
    D["ops_ord_ln"] = lines
    D["fin_inv_hdr"] = invs
    D["fin_pmt_txn"] = pmts
    D["ops_ord_hdr_v2"] = [h for h in hdr if h[2] <= "2025-06-30"]
    D["arc_fin_inv_hdr_2024"] = [i for i in invs if i[2] <= "2024-12-31"]
    stg = []
    for h in rng.sample(hdr, k=len(hdr) // 3):
        stg.append(h + ("2026-11-30 02:10",))
        if rng.random() < 0.3:
            stg.append(h + ("2026-11-30 02:41",))
    D["stg_ops_ord_hdr"] = stg
    # stale aggregate (to 2025-09)
    agg = defaultdict(float)
    lt = defaultdict(float)
    for o, ln, s, q, p, dsc in lines:
        lt[o] += q * p * (1 - dsc / 100)
    for o, cid, od, chn, st, cur in hdr:
        if st == "C" and od <= "2025-09-30":
            agg[(cid, od[:7])] += lt[o] / 100 * fxd[(cur, od)]
    D["bi_cst_rev_mth"] = [(k[0], k[1], round(v, 2)) for k, v in sorted(agg.items())]
    # tickets
    tk = []
    tid = 400000
    for c in custs:
        for _ in range(rng.randint(0, {"E": 14, "S": 5, "P": 8}[c[3]])):
            tid += 1
            o = dt.datetime(2024, 1, 1) + dt.timedelta(minutes=rng.randint(0, 1_540_000))
            pri = rng.choices([1, 2, 3, 4], weights=[1, 3, 5, 3])[0]
            closed = o + dt.timedelta(minutes=rng.randint(30, 60 * 24 * 9))
            cl = closed.strftime("%Y-%m-%d %H:%M") if closed < dt.datetime(2026, 12, 1) and rng.random() < 0.96 else None
            cs = None
            if cl and rng.random() < 0.6:
                cs = max(1, min(5, int(round(rng.gauss(4.1 - 0.35 * (pri == 1) + 0.0 * pri, 1.0)))))
            tk.append((tid, c[0], o.strftime("%Y-%m-%d %H:%M"), cl, pri, cs))
    D["sup_tkt"] = tk
    return D


def filler_rows(rng, cols, n=12):
    rows = []
    for i in range(n):
        r = []
        for c, ty, _ in cols:
            if ty == "INTEGER":
                r.append(rng.randint(1, 99999))
            elif ty == "REAL":
                r.append(round(rng.uniform(0, 1000), 2))
            else:
                r.append(rng.choice(["A", "B", "X", "legacy", "n/a", "2025-03-14", "EUR", "SAP", "WMS", ""]))
        rows.append(tuple(r))
    return rows


# ---------------------------------------------------------------- questions
# "today" for every question is 2026-12-01
LINE_USD = "l.qty * l.unit_prc_c * (1 - l.disc_pct/100.0) / 100.0 * fx.usd_rt"
QUESTIONS = [
    ("q01", "How many active enterprise customers do we have in the EMEA sales zone?",
     """SELECT COUNT(*) FROM crm_cst_mstr c JOIN ref_rgn r ON r.rgn_cd=c.rgn_cd WHERE c.sts_cd='A' AND c.seg_cd='E' AND r.zn='EMEA'"""),
    ("q02", "What was our net revenue in US dollars from completed orders placed in November 2026? Convert each order at the FX rate of its order date.",
     f"""SELECT ROUND(SUM({LINE_USD}),2) FROM ops_ord_hdr_v3 h JOIN ops_ord_ln l ON l.ord_id=h.ord_id
         JOIN ref_fx_dly fx ON fx.cur_cd=h.cur_cd AND fx.fx_dt=h.ord_dt WHERE h.sts_cd='C' AND h.ord_dt BETWEEN '2026-11-01' AND '2026-11-30'"""),
    ("q03", "Which 3 product categories sold the most units in 2026 (completed orders only)? Give the category names and units.",
     """SELECT k.cat_nm, SUM(l.qty) u FROM ops_ord_hdr_v3 h JOIN ops_ord_ln l ON l.ord_id=h.ord_id JOIN inv_sku_mstr s ON s.sku_id=l.sku_id
         JOIN inv_cat_ref k ON k.cat_cd=s.cat_cd WHERE h.sts_cd='C' AND h.ord_dt LIKE '2026-%' GROUP BY k.cat_nm ORDER BY u DESC LIMIT 3"""),
    ("q04", "Which account manager (give the employee's name) owns the most churned customers, and how many?",
     """SELECT e.emp_nm, COUNT(*) n FROM crm_cst_mstr c JOIN hr_emp_mstr e ON e.emp_id=c.am_emp_id WHERE c.sts_cd='X' GROUP BY e.emp_id ORDER BY n DESC LIMIT 1"""),
    ("q05", "What is the average satisfaction score of priority-1 support tickets closed in Q3 2026 (July to September)?",
     """SELECT ROUND(AVG(csat),2) FROM sup_tkt WHERE pri_cd=1 AND cls_ts >= '2026-07-01' AND cls_ts < '2026-10-01' AND csat IS NOT NULL"""),
    ("q06", "As of 1 December 2026, how many open invoices are past their due date, and what is their total in US dollars at the FX rate of each invoice date?",
     """SELECT COUNT(*), ROUND(SUM(i.amt_c/100.0*fx.usd_rt),2) FROM fin_inv_hdr i JOIN ref_fx_dly fx ON fx.cur_cd=i.cur_cd AND fx.fx_dt=i.inv_dt
         WHERE i.sts_cd='O' AND i.due_dt < '2026-12-01'"""),
    ("q07", "How many customers placed at least one order in 2024 but have placed no orders at all in 2026?",
     """SELECT COUNT(*) FROM (SELECT DISTINCT cst_id FROM ops_ord_hdr_v3 WHERE ord_dt LIKE '2024-%'
         EXCEPT SELECT DISTINCT cst_id FROM ops_ord_hdr_v3 WHERE ord_dt LIKE '2026-%')"""),
    ("q08", "Which sales region (give its name) had the most returned orders in 2026, and how many?",
     """SELECT r.rgn_nm, COUNT(*) n FROM ops_ord_hdr_v3 h JOIN crm_cst_mstr c ON c.cst_id=h.cst_id JOIN ref_rgn r ON r.rgn_cd=c.rgn_cd
         WHERE h.sts_cd='R' AND h.ord_dt LIKE '2026-%' GROUP BY r.rgn_nm ORDER BY n DESC LIMIT 1"""),
    ("q09", "For invoices paid by card in 2026 (payment date in 2026), what is the average number of days between the invoice date and the payment date?",
     """SELECT ROUND(AVG(julianday(p.pmt_dt)-julianday(i.inv_dt)),2) FROM fin_pmt_txn p JOIN fin_inv_hdr i ON i.inv_id=p.inv_id
         WHERE p.mth_cd='CC' AND p.pmt_dt LIKE '2026-%'"""),
    ("q10", "What was the gross margin in US dollars on Forgeline-brand products in completed 2026 orders? Gross margin = net revenue (at the order-date FX rate) minus standard cost.",
     f"""SELECT ROUND(SUM({LINE_USD} - l.qty*s.std_cost_c/100.0),2) FROM ops_ord_hdr_v3 h JOIN ops_ord_ln l ON l.ord_id=h.ord_id
         JOIN ref_fx_dly fx ON fx.cur_cd=h.cur_cd AND fx.fx_dt=h.ord_dt JOIN inv_sku_mstr s ON s.sku_id=l.sku_id JOIN inv_brd_ref b ON b.brd_id=s.brd_id
         WHERE h.sts_cd='C' AND h.ord_dt LIKE '2026-%' AND b.brd_nm='Forgeline'"""),
    ("q11", "How many people in the Sales department were hired in 2022 and still work here?",
     """SELECT COUNT(*) FROM hr_emp_mstr e JOIN hr_dpt_ref d ON d.dpt_cd=e.dpt_cd WHERE d.dpt_nm='Sales' AND e.hire_dt LIKE '2022-%' AND e.term_dt IS NULL"""),
    ("q12", "Which customer paid us the most money in 2026 (payments received in 2026, converted to US dollars at the payment-date FX rate)? Give the name and the amount.",
     """SELECT c.cst_nm, ROUND(SUM(p.amt_c/100.0*fx.usd_rt),2) t FROM fin_pmt_txn p JOIN fin_inv_hdr i ON i.inv_id=p.inv_id JOIN ops_ord_hdr_v3 h ON h.ord_id=i.ord_id
         JOIN crm_cst_mstr c ON c.cst_id=h.cst_id JOIN ref_fx_dly fx ON fx.cur_cd=p.cur_cd AND fx.fx_dt=p.pmt_dt
         WHERE p.pmt_dt LIKE '2026-%' GROUP BY c.cst_id ORDER BY t DESC LIMIT 1"""),
]


def build(seed=69):
    rng = random.Random(seed)
    tables = [(n, c, cols, fks) for n, c, cols, fks in CORE] + filler_tables(rng)
    data = gen_data(rng)
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    for n, c, cols, fks in tables:
        con.execute(f"CREATE TABLE {n} (" + ", ".join(f"{cn} {ty}" for cn, ty, _ in cols) + ")")
        rows = data.get(n) or filler_rows(rng, cols)
        con.executemany(f"INSERT INTO {n} VALUES ({','.join('?' * len(cols))})", rows)
    con.commit()
    answers = {}
    for qid, q, sql in QUESTIONS:
        answers[qid] = [list(r) for r in con.execute(sql).fetchall()]
    con.close()
    cat = {"schemas": SCHEMAS, "tables": [{"name": n, "comment": c, "schema": n.split("_")[0], "deprecated": n in DEPRECATED,
                                           "columns": [{"name": a, "type": b, "comment": d} for a, b, d in cols],
                                           "fks": [{"col": a, "ref": b, "ref_col": d} for a, b, d in fks]} for n, c, cols, fks in tables],
           "answers": answers}
    json.dump(cat, open(CAT, "w"), indent=1)
    return cat


if __name__ == "__main__":
    cat = build()
    print(len(cat["tables"]), "tables", sum(len(t["columns"]) for t in cat["tables"]), "columns")
    for qid, q, _ in QUESTIONS:
        print(qid, cat["answers"][qid])
