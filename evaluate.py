import time
import pandas as pd
from copilot import sql_with_repair

PAUSE = 5          # seconds between questions (free tier = 15 requests/min)
RETRIES = 4


def is_api_error(msg: str) -> bool:
    keys = ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "disconnected",
            "ConnectError", "getaddrinfo", "timed out", "Timeout", "Connection")
    return any(k in msg for k in keys)


def first_row_text(df):
    if df is None or df.empty:
        return ""
    return " ".join(str(v) for v in df.iloc[0].tolist())


def first_number(df):
    if df is None or df.empty:
        return None
    for v in df.iloc[0].tolist():
        if isinstance(v, (int, float)):
            return float(v)
    return None


def check(expected, df, kind):
    if kind == "number":
        n = first_number(df)
        return n is not None and abs(n - float(expected)) < 0.06
    return str(expected).lower() in first_row_text(df).lower()


def ask(question):
    """Returns (sql, dataframe, error, is_api_error). Retries on API/network errors."""
    for attempt in range(RETRIES):
        try:
            sql, out = sql_with_repair(question)
            return sql, out, "", False
        except Exception as e:
            msg = str(e)
            if "401" in msg or "UNAUTHENTICATED" in msg:
                raise SystemExit("API key problem. Set a valid GEMINI_API_KEY and run again.")
            if is_api_error(msg):
                if attempt < RETRIES - 1:
                    wait = 20 * (attempt + 1)
                    print(f"      API/network busy, waiting {wait}s and retrying...")
                    time.sleep(wait)
                    continue
                return "", None, msg, True
            return "", None, msg, False          # SQL still wrong after repair = real FAIL
    return "", None, "retries exhausted", True


df = pd.read_csv("eval_set.csv")
rows = []
for _, r in df.iterrows():
    sql, out, err, api_err = ask(r.question)
    if api_err:
        status = "API_ERROR"
    else:
        status = "PASS" if (out is not None and check(r.expected_answer, out, r.type)) else "FAIL"
    got = first_row_text(out) if out is not None else err[:100]
    rows.append({"id": r.id, "question": r.question, "expected": r.expected_answer,
                 "got": got, "status": status, "sql": sql})
    print(f"{status:<9} {r.id:>2}  {r.question}")
    if status == "FAIL":
        print(f"          expected: {r.expected_answer} | got: {got}")
    time.sleep(PAUSE)

res = pd.DataFrame(rows)
res.to_csv("eval_results.csv", index=False)

n_pass = (res.status == "PASS").sum()
n_fail = (res.status == "FAIL").sum()
n_api = (res.status == "API_ERROR").sum()
answered = n_pass + n_fail
print(f"\nPASS {n_pass} | FAIL {n_fail} | API_ERROR {n_api}  (total {len(res)})")
if answered:
    print(f"Accuracy on answered questions: {n_pass / answered:.0%} ({n_pass}/{answered})")
if n_api:
    print("Some questions hit API errors. Wait 1-2 minutes and run again.")
