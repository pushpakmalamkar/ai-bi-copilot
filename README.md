# AI BI Copilot

Ask business questions in plain English and get answers from a SQL database.

**Data is synthetic (sample database), not real company data.**

## Features
- Text-to-SQL with Gemini, with one automatic retry if the query fails
- Multi-step analysis for "why" questions, grounded in query results and business notes
- Keyword-based retrieval (RAG) of business notes
- SQL validation (sqlglot) and a read-only database connection
- Streamlit UI with table, bar chart and the SQL used

## How it works
- Data question: question -> Gemini writes SQL -> validator -> SQLite -> result
- Why question: Gemini plans queries -> validator -> SQLite -> notes retrieval -> Gemini explains

## Run locally (Windows)
```
pip install -r requirements.txt
streamlit run app.py
```
Create a `.env` file with `GEMINI_API_KEY=your_key`. Do not commit it.

## Evaluation
On a 30-question test set, 29 answered questions were correct (97% of answered).

## Limitations
- Keyword retrieval misses synonyms.
- The "why" analysis assumes the latest data month is September 2026.
- AI answers can be wrong. Confirm before acting.
