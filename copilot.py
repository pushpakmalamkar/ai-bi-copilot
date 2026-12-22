import os, re, sqlite3
import pandas as pd
from google import genai
from google.genai import types
from dotenv import load_dotenv
from validator import validate_sql

load_dotenv(override=True)          # .env madhun API key vachte

MODEL = "gemini-3.5-flash-lite"      # model cha naav ithech badalaycha
DB = os.environ.get("COPILOT_DB", "p5_bi_copilot.db")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
SCHEMA = open(os.environ.get("COPILOT_SCHEMA", "schema.md"), encoding="utf-8").read()

SQL_PROMPT = """You are a careful data analyst writing SQL for a SQLite database.

{schema}

Rules:
- Return exactly ONE SQLite SELECT query. No explanation, no markdown.
- Use only the tables and columns in the schema above.
- Revenue in lakh = SUM(revenue_inr) / 100000.0, rounded to 1 decimal.
- For months use substr(order_date,1,7).
- orders has no category column: join products when category is needed.
- Column aliases must be ONE word with underscores (for example revenue_lakh). Never put a space in an alias.
- Always add ORDER BY when the result is a list, and LIMIT 100 at most.

Question: {question}
SQL:"""


def clean_sql(text: str) -> str:
    """Gemini kadhi kadhi ```sql ... ``` madhe dete. Te kadhun taka."""
    text = re.sub(r"^```(?:sql)?\s*", "", text.strip(), flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def generate_sql(question: str, error: str = None, previous_sql: str = None) -> str:
    prompt = SQL_PROMPT.format(schema=SCHEMA, question=question)
    if error:
        prompt += (f"\n\nYour previous SQL failed.\nPrevious SQL:\n{previous_sql}\n"
                   f"Error: {error}\nReturn ONE corrected SQLite SELECT query only.")
    resp = client.models.generate_content(
        model=MODEL, contents=prompt,
        config=types.GenerateContentConfig(temperature=0),   # same question -> same SQL
    )
    return clean_sql(resp.text)


def run_sql(sql: str) -> pd.DataFrame:
    sql = validate_sql(sql)          # chukicha asel tar ValueError yeil
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return pd.read_sql(sql, con)
    finally:
        con.close()


def sql_with_repair(question: str, max_repairs: int = 1):
    """SQL chukli tar error Gemini la parat dya ani ekda sudharayla sanga."""
    sql = generate_sql(question)
    for attempt in range(max_repairs + 1):
        try:
            return sql, run_sql(sql)
        except Exception as e:
            if attempt == max_repairs:
                raise
            sql = generate_sql(question, error=str(e), previous_sql=sql)


if __name__ == "__main__":
    questions = [
        "What was total revenue by region in September 2026?",
        "Which channel lost the most revenue from August to September 2026?",
        "How many stockout days were there in September 2026, by region and category?",
        "Which product category had the highest revenue in 2026?",
    ]
    for q in questions:
        print("=" * 70)
        print("Q:", q)
        try:
            sql, df = sql_with_repair(q)
            print("\nSQL:\n", sql)
            print("\nResult:\n", df.to_string(index=False))
        except Exception as e:
            print("\nERROR:", e)
