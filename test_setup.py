import os, sqlite3
from google import genai

# 1. Database check
con = sqlite3.connect("file:p5_bi_copilot.db?mode=ro", uri=True)
print("Orders:", con.execute("SELECT COUNT(*) FROM orders").fetchone()[0])

# 2. Gemini check
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
resp = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Say hello in one short line.",
)
print("Gemini:", resp.text)