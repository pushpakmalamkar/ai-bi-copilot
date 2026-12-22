import pandas as pd
import streamlit as st
from copilot import sql_with_repair
from agent import answer

EXAMPLES = [
    "Why did revenue decline in September 2026?",
    "What was total revenue by region in September 2026?",
    "Which channel lost the most revenue from August to September 2026?",
    "How many stockout days were there in September 2026, by region and category?",
]


def is_why(q: str) -> bool:
    return any(w in q.lower() for w in ("why", "reason", "cause", "explain"))


def show_why(question: str) -> None:
    with st.spinner("Investigating with several queries..."):
        r = answer(question)
    if any(s["ok"] for s in r["steps"]):
        st.subheader("Answer")
        st.markdown(r["answer"].replace("$", "\\$"))
    else:
        st.error("None of the queries ran, so there is no reliable answer. Try rephrasing.")
    st.subheader("Evidence queries")
    for s in r["steps"]:
        label = s["purpose"] if s["ok"] else f"{s['purpose']} (failed)"
        with st.expander(str(label)):
            st.code(s["sql"], language="sql")
            if not s["ok"]:
                st.error(s.get("error", ""))


def show_data(question: str) -> None:
    with st.spinner("Writing and running SQL..."):
        sql, df = sql_with_repair(question)   # SQL chukli tar ekda sudharto
    st.subheader("Result")
    if df.empty:
        st.info("No data found for this question.")
    else:
        st.dataframe(df, hide_index=True)
        if (df.shape[1] == 2 and len(df) > 1 and df.iloc[:, 0].is_unique
                and pd.api.types.is_numeric_dtype(df.iloc[:, 1])):
            st.bar_chart(df, x=df.columns[0], y=df.columns[1])
    with st.expander("SQL used"):
        st.code(sql, language="sql")


st.set_page_config(page_title="AI BI Copilot", layout="wide")
st.title("AI BI Copilot")
st.caption("Ask business questions in plain English. Data is synthetic (sample database).")

with st.sidebar:
    st.header("Examples")
    for ex in EXAMPLES:
        if st.button(ex):
            st.session_state["q"] = ex
    st.markdown("---")
    st.caption("Safety: queries are validated and run on a read-only database.")

question = st.text_input("Your question", key="q")

if st.button("Ask", type="primary"):
    if not question.strip():
        st.warning("Type a question or pick an example.")
    else:
        try:
            (show_why if is_why(question) else show_data)(question.strip())
        except Exception as e:
            msg = str(e)
            if any(c in msg for c in ("429", "RESOURCE_EXHAUSTED", "503")):
                st.warning("Gemini is busy or the free limit was reached. Wait a minute and try again.")
            else:
                st.error(f"Could not answer: {msg}")
