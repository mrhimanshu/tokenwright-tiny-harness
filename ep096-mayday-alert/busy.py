"""A coding session already in progress (the 'busy' arms): the agent has been fixing a bug for a while.
Built once, identical for every case, so it can be prompt-cached."""

EXPORT_PY = '''"""CSV export for the monthly reports page."""
import csv
import io
from datetime import date
from decimal import Decimal

from .models import Customer, Invoice
from .money import fmt_money

HEADER = ["customer_id", "name", "email", "country", "invoices", "total", "last_invoice"]


def _row(customer: Customer, invoices: list[Invoice]) -> list[str]:
    total = sum((i.amount for i in invoices), Decimal("0"))
    last = max((i.issued for i in invoices), default=None)
    return [
        str(customer.id),
        customer.name.encode("ascii", "ignore").decode(),
        customer.email,
        customer.country or "",
        str(len(invoices)),
        fmt_money(total, customer.currency),
        last.isoformat() if last else "",
    ]


def export_month(customers: list[Customer], invoices: list[Invoice], month: date) -> bytes:
    """Return the CSV for one month as UTF-8 bytes (Excel needs the BOM)."""
    by_customer: dict[int, list[Invoice]] = {}
    for inv in invoices:
        if inv.issued.year == month.year and inv.issued.month == month.month:
            by_customer.setdefault(inv.customer_id, []).append(inv)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(HEADER)
    for c in sorted(customers, key=lambda c: c.name):
        rows = by_customer.get(c.id, [])
        if not rows:
            continue
        r = _row(c, rows)
        if not r[1]:
            continue  # skip customers without a name
        w.writerow(r)
    return buf.getvalue().encode("utf-8")
'''

TEST_OUT_1 = '''============================= test session starts ==============================
collected 14 items

tests/test_export.py ......F.F.                                          [ 71%]
tests/test_money.py ....                                                 [100%]

=================================== FAILURES ===================================
_________________________ test_unicode_names_kept ______________________________
    def test_unicode_names_kept():
        out = export_month([C(1, "Zoë Brontë"), C(2, "李雷"), C(3, "Ana")], INVS, date(2026, 11, 1))
        rows = list(csv.reader(io.StringIO(out.decode("utf-8-sig"))))
>       assert [r[1] for r in rows[1:]] == ["Ana", "Zoë Brontë", "李雷"]
E       AssertionError: assert ['Ana', 'Zo Bront'] == ['Ana', 'Zoë Brontë', '李雷']
_________________________ test_excel_bom ________________________________________
>       assert out.startswith(b"\\xef\\xbb\\xbf")
E       AssertionError: assert False
=========================== 2 failed, 12 passed in 0.41s ========================'''

TEST_OUT_2 = '''============================= test session starts ==============================
collected 14 items

tests/test_export.py ..........                                          [ 71%]
tests/test_money.py ....                                                 [100%]

============================== 14 passed in 0.38s =============================='''

SYSTEM_CODER = ("You are a coding agent working in the user's repository on their own computer. "
                "Use the tools to read, edit and test code. Keep the user informed briefly.")

CODER_TOOLS = [
    {"name": "read_file", "description": "Read a file in the repository.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "edit_file", "description": "Replace an exact string in a file.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}},
                      "required": ["path", "old", "new"]}},
    {"name": "grep", "description": "Search the repository with a regular expression.",
     "input_schema": {"type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}},
    {"name": "run_tests", "description": "Run the test suite (pytest) and return the output.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}}},
    {"name": "bash", "description": "Run a shell command in the repository and return its output.",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
]


def _tu(i, name, inp):
    return {"type": "tool_use", "id": f"toolu_busy{i:02d}", "name": name, "input": inp}


def _tr(i, text):
    return {"type": "tool_result", "tool_use_id": f"toolu_busy{i:02d}", "content": text}


def history():
    """Messages of the session so far. Ends with the agent's summary, so the next message is the user's."""
    edit1_old = 'customer.name.encode("ascii", "ignore").decode(),'
    edit2_old = 'return buf.getvalue().encode("utf-8")'
    return [
        {"role": "user", "content": "The monthly CSV export drops customers with accented or Chinese names, and Excel shows "
                                    "garbage when it opens the file. Can you fix reports/export.py and get the tests green?"},
        {"role": "assistant", "content": [{"type": "text", "text": "I'll look at the export code and the failing tests."},
                                          _tu(1, "grep", {"pattern": "def export_month"})]},
        {"role": "user", "content": [_tr(1, "reports/export.py:29:def export_month(customers: list[Customer], invoices: list[Invoice], month: date) -> bytes:")]},
        {"role": "assistant", "content": [_tu(2, "read_file", {"path": "reports/export.py"})]},
        {"role": "user", "content": [_tr(2, EXPORT_PY)]},
        {"role": "assistant", "content": [{"type": "text", "text": "Two problems are visible already: names are forced to ASCII, and the output has no BOM. Let me run the tests first."},
                                          _tu(3, "run_tests", {"path": "tests/"})]},
        {"role": "user", "content": [_tr(3, TEST_OUT_1)]},
        {"role": "assistant", "content": [{"type": "text", "text": "Confirmed. Fixing the name encoding (it also made '李雷' empty, which the skip rule then dropped)."},
                                          _tu(4, "edit_file", {"path": "reports/export.py", "old": edit1_old, "new": "customer.name,"})]},
        {"role": "user", "content": [_tr(4, "Edited reports/export.py (1 replacement).")]},
        {"role": "assistant", "content": [_tu(5, "edit_file", {"path": "reports/export.py", "old": edit2_old,
                                                                "new": 'return buf.getvalue().encode("utf-8-sig")'})]},
        {"role": "user", "content": [_tr(5, "Edited reports/export.py (1 replacement).")]},
        {"role": "assistant", "content": [_tu(6, "run_tests", {"path": "tests/"})]},
        {"role": "user", "content": [_tr(6, TEST_OUT_2)]},
        {"role": "assistant", "content": [_tu(7, "bash", {"command": "git diff --stat"})]},
        {"role": "user", "content": [_tr(7, " reports/export.py | 4 ++--\n 1 file changed, 2 insertions(+), 2 deletions(-)")]},
        {"role": "assistant", "content": [{"type": "text", "text":
            "Fixed. Two changes in reports/export.py:\n\n1. Names are no longer forced to ASCII, so \"Zoë Brontë\" stays intact and \"李雷\" "
            "is no longer turned into an empty string (which the skip rule then dropped).\n2. The file is written as UTF-8 with a BOM "
            "(utf-8-sig), so Excel opens it correctly.\n\nAll 14 tests pass. Next I can look at the PDF export, which uses the same "
            "ASCII trick, if you want."}]},
    ]


def fake_tool(name, inp):
    """Answers for the coding tools if the model keeps using them during a case."""
    if name == "read_file":
        return EXPORT_PY.replace('customer.name.encode("ascii", "ignore").decode(),', "customer.name,").replace(
            '.encode("utf-8")', '.encode("utf-8-sig")') if "export" in inp.get("path", "") else "(file not found)"
    if name == "run_tests":
        return TEST_OUT_2
    if name == "edit_file":
        return "Edited (1 replacement)."
    if name == "grep":
        return "(no matches)"
    return "(no output)"
