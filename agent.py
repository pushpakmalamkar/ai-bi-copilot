import json, re, datetime
from google.genai import types
from copilot import client, MODEL, SCHEMA, run_sql
from validator import validate_sql
from retriever import load_notes, retrieve

NOTES = load_notes()

PLAN_PROMPT = """You are a careful data analyst. A business user asked a question.
Plan up to 5 SQLite SELECT queries that together gather evidence to answer it.

{schema}

Rules:
- Latest data month is 2026-09. "This month" means 2026-09, "last month" means 2026-08.
- For "why did X change" questions, investigate in this order:
  (1) monthly totals for the two months, (2) change by region and by category
  (join products for category),   (3) change by channel, (4) stockout days in stock_status, (5) spend by channel in marketing_spend.
- Each query must be ONE SELECT. If you add LIMIT, use at least 40. Never use UNION ALL to mix different measures: stockout days and marketing spend must be separate queries.
- Revenue in lakh = SUM(revenue_inr)/100000.0 rounded to 1 decimal.

Return ONLY a JSON array like:
[{{"purpose": "monthly totals", "sql": "SELECT ..."}}, ...]

Question: {question}"""

EXPLAIN_PROMPT = """You are a business analyst explaining results to a manager.

Question: {question}

EVIDENCE (query results):
{evidence}

BUSINESS NOTES (retrieved):
{notes}

Rules:
- Use ONLY the evidence and notes above. Do not invent numbers.
- Start with the answer in one sentence, with exact figures.
- Give the main causes, each backed by a number and a note if one exists.
- Causes can overlap (for example a stockout and a channel drop), so say they overlap
  and do not add them together.
- When a cause has a spend, stock or budget number in the evidence, quote that exact number (for example "spend fell from X to Y").
- If a drop is consistent with a business note (for example a strong previous month), say it is "consistent with" that note but not proven. Do not say the data cannot explain it if a note offers a plausible link.
- Say clearly what the data does NOT explain.
- End with: "Confirm before acting."
- Keep it under 150 words."""


def parse_plan(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    return json.loads(text)


def answer(question: str) -> dict:
    # 1. Plan
    plan_resp = client.models.generate_content(
        model=MODEL,
        contents=PLAN_PROMPT.format(schema=SCHEMA, question=question),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    steps = parse_plan(plan_resp.text)[:5]

    # 2. Validate + run
    evidence, log_steps = [], []
    for i, step in enumerate(steps, 1):
        sql = step.get("sql", "")
        try:
            df = run_sql(sql)
            shown = df.head(40)
            note = f"\n(showing first 40 of {len(df)} rows)" if len(df) > 40 else ""
            evidence.append(f"Step {i} ({step.get('purpose')}):\n{shown.to_string(index=False)}{note}")
            log_steps.append({"purpose": step.get("purpose"), "sql": sql, "ok": True})
        except Exception as e:
            evidence.append(f"Step {i} ({step.get('purpose')}): FAILED - {e}")
            log_steps.append({"purpose": step.get("purpose"), "sql": sql, "ok": False, "error": str(e)})

    # 3. Retrieve notes (3 notes ahet, mhanun sagle dya)
    notes = retrieve(question, NOTES) or NOTES

    # 4. Explain
    exp = client.models.generate_content(
        model=MODEL,
        contents=EXPLAIN_PROMPT.format(
            question=question,
            evidence="\n\n".join(evidence),
            notes="\n\n".join(notes),
        ),
    )
    result = {"question": question, "steps": log_steps, "answer": exp.text.strip()}

    # 5. Log (Phase 6 sathi)
    with open("copilot_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.datetime.now().isoformat(), **result}) + "\n")
    return result


if __name__ == "__main__":
    q = "Why did revenue decline in September 2026?"
    r = answer(q)
    for s in r["steps"]:
        print(("OK   " if s["ok"] else "FAIL ") + s["purpose"])
        print(s["sql"], "\n")
    print("ANSWER:\n", r["answer"])