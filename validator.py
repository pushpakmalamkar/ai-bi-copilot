"""SQL validator v2: uses a real SQL parser (sqlglot) instead of regex."""
import os
import re
import sqlite3
import sqlglot
from sqlglot import exp

DB = os.environ.get("COPILOT_DB", "p5_bi_copilot.db")


def allowed_tables(db=DB):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    finally:
        con.close()
    return {r[0].lower() for r in rows}


def validate_sql(sql: str, db: str = DB) -> str:
    s = sql.strip().rstrip(";").strip()
    if not s:
        raise ValueError("empty query")
    try:
        stmts = [t for t in sqlglot.parse(s, read="sqlite") if t is not None]
    except sqlglot.errors.ParseError as e:
        raise ValueError(f"cannot parse SQL: {str(e)[:80]}")
    if len(stmts) != 1:
        raise ValueError("multiple statements")
    tree = stmts[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise ValueError("only SELECT is allowed")
    if tree.find(exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
                 exp.Alter, exp.Command, exp.Pragma, exp.Attach):
        raise ValueError("forbidden statement inside query")
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    tables = {t.name.lower() for t in tree.find_all(exp.Table)} - ctes
    unknown = tables - allowed_tables(db)
    if unknown:
        raise ValueError(f"unknown tables: {sorted(unknown)}")
    if not re.search(r"\blimit\b", s, re.I):
        s += " LIMIT 1000"
    return s


if __name__ == "__main__":
    tests = [
        ("SELECT region, SUM(revenue_inr) FROM orders GROUP BY region", True),
        ("DROP TABLE orders", False),
        ("SELECT * FROM customers_pii", False),
        ("SELECT 1; DELETE FROM orders", False),
        ("WITH m AS (SELECT region FROM orders) SELECT * FROM m", True),
        ("SELECT * FROM orders o LEFT JOIN products p ON o.product_id = p.product_id", True),
        ("UPDATE orders SET revenue_inr = 0", False),
        ("SELECT * FROM orders WHERE channel = 'delete'", True),     # regex v1 wrongly blocked this
        ("SELECT * FROM orders; --", False),     # trailing junk after ; is blocked on purpose
        ("PRAGMA table_info(orders)", False),
        ("ATTACH DATABASE 'x.db' AS x", False),
        ("SELECT region FROM orders UNION SELECT region FROM secrets", False),
    ]
    bad = 0
    for q, should_pass in tests:
        try:
            validate_sql(q); ok = True; why = ""
        except ValueError as e:
            ok = False; why = str(e)
        flag = "OK " if ok == should_pass else "BUG"
        bad += ok != should_pass
        print(f"{flag} {'ALLOWED' if ok else 'BLOCKED'} {why:<28} {q[:60]}")
    print("all as expected" if not bad else f"{bad} unexpected result(s)")
